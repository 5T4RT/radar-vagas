"""A vaga: formato único, datas, região, avaliação, chave de repetida e mensagem do WhatsApp."""
import datetime as dt, re, unicodedata

import filtro
from config import APELIDOS, ESTADO, HOMONIMOS, IDADE_MAX_DIAS, MUNICIPIOS

HOJE = dt.datetime.now(dt.timezone.utc)

def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    return re.sub(r"\s+", " ", "".join(c for c in s if not unicodedata.combining(c)).lower()).strip()

CIDADES = {norm(m) for m in MUNICIPIOS}
POOL = re.compile(r"banco de (talentos|curriculos)|talent pool|talent community|cadastro reserva")
AFIRMATIVA = re.compile(r"\b(pcd|afirmativa|exclusiva)\b")
MODELO = {"remote": "remoto", "remoto": "remoto", "hybrid": "híbrido", "hibrido": "híbrido", "presencial": "presencial",
          "on-site": "presencial", "onsite": "presencial"}
modelo = lambda s: MODELO.get(norm(s), "?")

def nova(fonte, id_, titulo, empresa, link, **k):
    """Toda fonte devolve isto. Em k: modelo, cidade, estado, tipo, publicada, prazo, descricao, pcd."""
    return {"id": f"{fonte}:{id_}", "fonte": fonte, "titulo": (titulo or "").strip(),
            "empresa": (empresa or "").strip(), "link": link, "modelo": "?", "cidade": "", **k}

def data(s):
    if not s: return None
    if isinstance(s, (int, float)): return dt.datetime.fromtimestamp(s / 1000, dt.timezone.utc)
    try:
        d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)
    except ValueError: return None

def cidades_rmr(cidade, estado=""):
    """Municípios da RMR citados. Aceita 'Olinda' + 'Pernambuco' ou texto livre: 'Recife, PE, Brasil', 'São Paulo / Recife'."""
    if estado and norm(estado) not in (norm(ESTADO[0]), ESTADO[1]): return set()
    partes = {p.strip() for p in re.split(r"[,/|;()\[\]–—-]|\be\b(?! lima)|\bou\b", norm(f"{cidade}, {estado}")) if p.strip()}
    em_pe = bool(partes & {norm(ESTADO[0]), ESTADO[1]})
    return {p for p in partes if p in CIDADES | APELIDOS and (em_pe or p not in HOMONIMOS)}

def na_regiao(cidade, estado=""): return bool(cidades_rmr(cidade, estado))

def avaliar(v):
    """(decisão, motivo, área). Regras de validade e local aqui; TI e nível em filtro.py."""
    if v.get("tipo") == "vacancy_type_talent_pool" or POOL.search(norm(v["titulo"])): return "descartar", "banco de talentos", ""
    prazo, pub = data(v.get("prazo")), data(v.get("publicada"))
    if prazo and prazo.date() < HOJE.date(): return "descartar", "prazo encerrado", ""
    if pub and (HOJE - pub).days > IDADE_MAX_DIAS: return "descartar", "antiga", ""
    so_pais = v["modelo"] == "?" and norm(v.get("cidade")) in ("brasil", "brazil")     # pode ser remoto: vai para revisar
    if v["modelo"] != "remoto" and not so_pais and not na_regiao(v.get("cidade"), v.get("estado") or ""): return "descartar", "local", ""
    d, motivo, area = filtro.classificar(v["titulo"], v.get("descricao"), v.get("tipo"))
    if d == "publicar" and not pub: return "revisar", "sem data de publicação", area
    if d == "publicar" and v["modelo"] == "?": return "revisar", "modelo de trabalho indefinido", area
    return d, motivo, area

def chave(v):
    """Mesma vaga em duas plataformas. A Gupy escreve 'Recife'; o InHire, 'Recife, PE'."""
    local = "+".join(sorted(cidades_rmr(v.get("cidade"), v.get("estado") or ""))) or norm(v.get("cidade"))
    t = re.sub(r"[^a-z0-9 ]", " ", norm(v["titulo"]))
    return "|".join([" ".join(sorted(set(t.split()))), norm(v["empresa"]),
                     "remoto" if v["modelo"] == "remoto" else local])

def mensagem(v):
    onde = "Remoto" if v["modelo"] == "remoto" else f"{v['cidade'] or 'Local'} (conferir se é remoto)" if v["modelo"] == "?" else f"{v['modelo'].capitalize()} em {v['cidade'] or '(conferir)'}"
    entrada, _, acima = filtro.nivel(v["titulo"])
    n = entrada | {filtro.TIPOS.get(v.get("tipo"))}
    nivel = next((r for k, r in (("estagio", "Estágio"), ("aprendiz", "Jovem aprendiz"), ("trainee", "Trainee"),
                                 ("junior", "Júnior")) if k in n), "Entrada (conferir)")
    if entrada and acima: nivel += " (a vaga cita mais de um nível)"
    linhas = [f"*{v['titulo']}*", f"🏢 {v['empresa'] or 'Empresa não informada'}", f"📍 {onde}", f"🎯 {nivel}"]
    if v.get("pcd") or AFIRMATIVA.search(norm(v["titulo"])): linhas.append("♿ Vaga afirmativa: confira os critérios")
    p = data(v.get("prazo"))
    if p: linhas.append(f"⏳ Inscrições até {p:%d/%m/%Y}")
    return "\n".join(linhas + [f"🔗 {v['link']}"])

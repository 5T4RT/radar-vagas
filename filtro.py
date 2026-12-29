"""Decide se uma vaga é de TI e de entrada. O vocabulário fica em dados/termos_ti.json."""
import html, json, re, unicodedata

from config import DADOS

VOC = json.loads((DADOS / "termos_ti.json").read_text(encoding="utf-8"))

# grafias diferentes da mesma coisa, aplicadas ao título e ao vocabulário
TROCAS = [(re.compile(a), b) for a, b in [
    (r"c\s?#|c sharp", " csharp "), (r"c\+\+", " cpp "), (r"asp\.net|(?<!\w)\.net\b|\bdot net\b|(?<=[/ ])net\b(?= core)", " dotnet "),
    (r"\b(node|react|vue|next|nest|angular)\.?\s?js\b", r"\1js"), (r"\bt\.\s?i\b\.?|\bt\.i\.?(?!\w)", " ti "),
    (r"\bp&d\b", " pesquisa e desenvolvimento "),
    (r"\(\s*(a|o|as|os|e|x|ra|a/o|o/a)\s*\)", ""), (r"(?<=\w)[/](a|o|as|os|ra)\b", ""),
    (r"\bfront\W{0,2}end\b", "frontend"), (r"\bback\W{0,2}end\b", "backend"), (r"\bfull\W{0,2}st?ack\b", "fullstack"),
    (r"\bhelp\W?desk\b", "helpdesk"), (r"\bservice\W?desk\b", "servicedesk"), (r"\bdata\W?center\b", "datacenter"),
    (r"\blow\W?code\b", "lowcode"), (r"\bno\W?code\b", "nocode"), (r"\bentry\W?level\b", "entrylevel"),
    (r"\be\W?commerce\b", "ecommerce"), (r"\bpl\s?/\s?sql\b", "plsql"), (r"\btech\W?lead\b", "techlead"),
    (r"\b(scrum|agile)\W?master\b", r"\1master"),                    # cargo, não nível "master"
    (r"\bdes[a-z]{2,8}l?vedor(a|as|es)?\b", "desenvolvedor"),       # inclui erros como "desenvovolvedor"
    (r"\bdesenv\b\.?", "desenvolvimento"), (r"\banl\b\.?|\banalis\b\.?", "analista"), (r"\btec\b\.?(?= (de|em|suporte|ti)\b)", "tecnico"),
    (r"\bprogramador(a|as|es)\b", "programador"), (r"\bengenheir(a|as|os)\b|\bengenhr\w*", "engenheiro"),
    (r"\bestagiari(a|as|os)\b", "estagiario"), (r"\bestagi?ario\b", "estagiario"),
    (r"\btecnic(a|as|os)\b", "tecnico"), (r"\barquitet(a|as|os)\b", "arquiteto"), (r"\banalistas\b", "analista"),
    (r"\b(administrador|operador|testador|coordenador|supervisor|consultor|implantador|instrutor|professor|vendedor|recrutador|curador)(a|as|es)\b", r"\1"),
    (r"\bcientistas\b", "cientista"), (r"\badvogad(a|os|as)\b", "advogado"), (r"\bjuridic(a|os|as)\b", "juridico"),
]]
# tipo informado pela Gupy: vale como nível mesmo quando o título não diz
TIPOS = {"vacancy_type_internship": "estagio", "vacancy_type_apprentice": "aprendiz", "vacancy_type_trainee": "trainee"}
VAZIAS = {"de", "da", "do", "das", "dos", "em", "e", "a", "o", "as", "os", "para", "com", "na", "no", "pessoa"}

def sem_acento(s):
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower()

def _trocar(s):
    for r, b in TROCAS: s = r.sub(b, s)
    return s

def palavras(s):
    return [p for p in re.findall(r"[a-z0-9]+", _trocar(sem_acento(s))) if p not in VAZIAS]

def _indice(termos):
    return {tuple(palavras(t)) for t in termos if palavras(t)}

FORTES = {t: area for area, ts in VOC["fortes"].items() if area not in VOC["areas_desligadas"] for t in _indice(ts)}
AMBIGUOS, OUTRA, DESC = (_indice(VOC[k]) for k in ("ambiguos", "outra_area", "descricao"))
IGNORAR = _indice(VOC["ignorar"])
NIVEIS = {t: n for n, ts in VOC["niveis"].items() for t in _indice(ts)}
MAX = max(len(t) for grupo in (FORTES, AMBIGUOS, OUTRA, IGNORAR, NIVEIS, DESC) for t in grupo)

def achar(ps, termos):
    """Termos presentes como palavras inteiras em sequência."""
    return {ps[i:i + n] for n in range(1, MAX + 1) for i in range(len(ps) - n + 1) if ps[i:i + n] in termos}

def _apagar(ps):
    i, out = 0, []
    while i < len(ps):
        n = next((n for n in range(min(MAX, len(ps) - i), 0, -1) if ps[i:i + n] in IGNORAR), 0)
        if n: out.append("§"); i += n
        else: out.append(ps[i]); i += 1
    return tuple(out)

CARGO = (r"(?:analista|desenvolvedor|programador|engenheiro|cientista|tecnico|tecn|administrador|consultor|operador|"
         r"assistente|auxiliar|developer|engineer|analyst|scientist|technician|administrator|tester|designer)")
CARGO_1 = re.compile(rf"\b{CARGO}\s+(?:i|1)\b(?!\s*(?:/|ou|or|e|a)\s*(?:ii|2)\b)")          # "analista I de suporte"
FIM_1 = re.compile(rf"\b{CARGO}\b[^|()\[\]–—]*\si(?=\s*(?:$|[|()\[\]–—,/:;]|-\s))")           # "analista de sistemas I - X"
MISTO_1 = re.compile(rf"\b{CARGO}\b.*\bi\s*(?:/|ou|or|e|a)\s*ii\b")

def nivel(titulo):
    """(níveis de entrada, provável?, há nível acima?)"""
    s = _trocar(sem_acento(titulo))
    achados = {NIVEIS[t] for t in achar(tuple(palavras(titulo)), NIVEIS)}
    acima, entrada = "acima" in achados, achados & {"estagio", "trainee", "aprendiz", "junior"}
    if MISTO_1.search(s): entrada.add("junior"); acima = True
    elif not acima and not entrada and (CARGO_1.search(s) or FIM_1.search(s)): entrada.add("junior")
    return entrada, "provavel" in achados, acima

def classificar(titulo, descricao=None, tipo=None):
    """Devolve (decisão, motivo, área). decisão: publicar | revisar | descartar."""
    entrada, provavel, acima = nivel(titulo)
    if tipo in TIPOS: entrada.add(TIPOS[tipo])
    ps = _apagar(tuple(palavras(titulo)))
    fortes, outra, amb = achar(ps, FORTES), achar(ps, OUTRA), achar(ps, AMBIGUOS)
    texto = re.sub(r"<[^>]+>", " ", html.unescape(descricao or ""))
    pd = tuple(palavras(texto)) if texto.strip() else ()
    pistas = len(achar(pd, DESC))
    posicao = lambda t: next(i for i in range(len(ps)) if ps[i:i + len(t)] == t)
    area = FORTES[max(fortes, key=lambda t: (len(t), -posicao(t)))] if fortes else "a conferir"   # o termo maior; no empate, o primeiro
    # 1. é de TI?
    if fortes: ti = "revisar" if outra else "sim"
    elif amb and not outra: ti = "revisar" if not pd or 1 <= pistas < 4 else ("sim" if pistas >= 4 else "nao")
    elif pistas >= 6 and (entrada or provavel) and not outra: ti = "revisar"
    else: ti = "nao"
    if ti == "nao": return "descartar", "fora de TI", area
    # 2. é de entrada?
    misto = bool(entrada and acima)
    if misto and "junior" not in entrada: return "revisar", "nível misto", area     # ex.: "Supervisor de Estágio em TI"
    if acima and not misto: return "descartar", "nível acima", area
    if not entrada and not provavel:
        if re.search(r"\b(nivel junior|junior|jr|primeiro emprego|sem experiencia|nao e necessario experiencia)\b", " ".join(pd)):
            return "revisar", "nível só na descrição", area
        return "descartar", "sem nível de entrada", area
    if not entrada: return "revisar", "nível provável (assistente, auxiliar, N1)", area
    if ti == "revisar": return "revisar", "outra área junto" if outra else "título ambíguo", area
    return "publicar", "/".join(sorted(entrada)) + (" e outros níveis" if misto else ""), area

if __name__ == "__main__":
    import sys
    for t in sys.argv[1:] or map(str.strip, sys.stdin): print(*classificar(t), "|", t, sep="  ")

"""InHire: não há busca global; é uma chamada por empresa de dados/inhire_empresas.json."""
import json, re, time, urllib.parse

from config import DADOS, PAUSA_INHIRE
from rede import get
from vaga import HOJE, avaliar, modelo, norm, nova

EMPRESAS = DADOS / "inhire_empresas.json"

def coletar(vistos):
    """Uma chamada por empresa. A lista não traz data nem descrição, então o detalhe só é aberto
    para vaga nova que passa em local e título (ou é de TI sem nível no título). Anota em vistos o que não precisa ser consultado amanhã."""
    api = "https://api.inhire.app/job-posts/public/pages"
    empresas = json.loads(EMPRESAS.read_text(encoding="utf-8"))
    sumiram, consultadas, erros, bloqueios = [], 0, 0, 0
    for n, emp in enumerate(empresas, 1):
        if n % 100 == 0: print(f"  inhire: {n} de {len(empresas)} empresas", flush=True)
        if f"404:{emp}" in vistos: continue                               # não existia; tenta de novo em 120 dias
        cab, consultadas = {"X-Tenant": emp}, consultadas + 1
        try: r = get(api, cab); bloqueios = 0
        except Exception as e:
            cod = getattr(e, "code", 0)
            if cod == 404: sumiram.append(emp)
            else: erros += 1
            bloqueios = bloqueios + 1 if cod == 403 else 0
            if bloqueios == 3: raise RuntimeError("403 em 3 empresas seguidas: bloqueio. Tire a fonte da automação")
            continue
        finally: time.sleep(PAUSA_INHIRE)
        for j in r.get("jobsPage") or []:
            loc, m = str(j.get("location") or ""), modelo(j.get("workplaceType"))
            pais = re.search(r"\b([A-Z]{2})$", loc.strip())
            if m == "remoto" and pais and pais[1] != "BR": m = "?"      # remoto em outro país
            slug = re.sub(r"[^a-z0-9]+", "-", norm(j["displayName"])).strip("-") or "vaga"   # sem ele, o link dá erro
            v = nova("inhire", j["jobId"], j["displayName"], r.get("tenantName") or empresas[emp],
                     f"https://{emp}.inhire.app/vagas/{j['jobId']}/{slug}", modelo=m, cidade=re.sub(r",\s*BR$", "", loc))
            if v["id"] not in vistos:
                d, motivo, area = avaliar(v)
                if d != "descartar" or (motivo == "sem nível de entrada" and area != "a conferir"):
                    try:
                        x = get(f"{api}/{urllib.parse.quote(str(j['jobId']))}", cab)
                        v.update(publicada=x.get("lastPublishedAt") or x.get("publishedAt") or x.get("createdAt"), descricao=x.get("description"))
                    except Exception: pass                               # sem detalhe, a vaga cai em "revisar"
                    time.sleep(PAUSA_INHIRE)
                    yield v
                    vistos.setdefault(v["id"], HOJE.date().isoformat())   # não reabre o detalhe amanhã
                    continue
            yield v
    if len(sumiram) > consultadas / 2: raise RuntimeError(f"404 em {len(sumiram)} de {consultadas} empresas; endpoint mudou?")
    vistos.update({f"404:{emp}": HOJE.date().isoformat() for emp in sumiram})
    if sumiram: print(f"  inhire: {len(sumiram)} empresas não estão mais na plataforma; serão puladas nas próximas coletas")
    if erros > consultadas / 5: raise RuntimeError(f"{erros} de {consultadas} empresas não responderam")

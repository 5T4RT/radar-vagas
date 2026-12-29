"""Confere os formatos REAIS das fontes com poucas requisições (~30 s). Não grava nada e não cria card.
A simulação só prova o que supomos; esta prova que a suposição ainda vale. Rode: python sonda.py"""
import json, os, re, sys, time, urllib.parse, urllib.request

import fontes, notion as tabela
from config import ESTADO, GREENHOUSE, MUNICIPIOS, PAUSA, PAUSA_INHIRE, UA
from rede import get
from vaga import data, modelo, na_regiao

ruins = 0
def confere(certo, nome, detalhe=""):
    global ruins
    ruins += not certo
    print(("ok     " if certo else "FALHOU ") + nome + (f": {detalhe}" if detalhe and not certo else ""))

def faltam(o, campos): return [k for k in campos if k not in o]

def pagina(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=40) as r: return r.read().decode("utf-8", "replace")

def gupy():
    for filtro in ({"workplaceType": "remote"}, {"state": ESTADO[0]}):
        nome = "gupy " + "=".join(*filtro.items())
        itens = get("https://portal.gupy.io/api/job-search/jobs?" + urllib.parse.urlencode({**filtro, "limit": 100, "offset": 0})).get("data", [])
        confere(len(itens) == 100, f"{nome}: 100 itens por página", len(itens))
        if not itens: continue
        falta = {k for j in itens for k in faltam(j, ("id", "name", "careerPageName", "jobUrl", "workplaceType", "city", "state", "type", "publishedDate", "applicationDeadline", "description"))}
        confere(not falta, f"{nome}: campos", falta)
        campo, valor = next(iter(filtro.items()))
        confere(all(j.get(campo) == valor for j in itens), f"{nome}: o filtro é respeitado")
        datas = [data(j.get("publishedDate")) for j in itens]
        confere(None not in datas and datas == sorted(datas, reverse=True), f"{nome}: da mais nova para a mais antiga")
        time.sleep(PAUSA)

def solides():
    for nome, filtro in (("remoto", {"jobsType": "remoto"}), ("RMR", {"locations": ",".join(f"{x} - PE" for x in MUNICIPIOS)})):
        itens = get("https://vagas.solides.com.br/api/vacancies?" + urllib.parse.urlencode({**filtro, "page": 1, "take": 20})).get("data", [])
        if isinstance(itens, dict): itens = itens.get("data", [])
        confere(len(itens) == 20, f"solides {nome}: 20 itens por página", len(itens))
        falta = {k for j in itens for k in faltam(j, ("id", "title", "companyName", "jobType", "city", "state", "seniority", "recruitmentContractType", "createdAt", "date", "description", "redirectLink"))}
        confere(not falta, f"solides {nome}: campos", falta)
        certo = (lambda j: j["jobType"] == "remoto") if nome == "remoto" else (lambda j: na_regiao((j["city"] or {}).get("name"), (j["state"] or {}).get("code")))
        confere(all(map(certo, itens)), f"solides {nome}: o filtro é respeitado")
        datas = [j["createdAt"] for j in itens]
        confere(datas == sorted(datas, reverse=True), f"solides {nome}: da mais nova para a mais antiga")
        time.sleep(PAUSA)

def inhire():
    api = "https://api.inhire.app/job-posts/public/pages"
    empresas = list(json.loads(fontes.inhire.EMPRESAS.read_text(encoding="utf-8")))
    for emp in ["cora", *empresas[::120]]:
        try: r = get(api, {"X-Tenant": emp})
        except Exception as e: print(f"       inhire {emp}: {e}"); continue
        finally: time.sleep(PAUSA_INHIRE)
        if r.get("jobsPage"): break
    else: return confere(False, "inhire: alguma empresa com vaga")
    j = r["jobsPage"][0]
    confere(not faltam(j, ("jobId", "displayName", "workplaceType", "location")), "inhire: campos da lista", list(j))
    confere(modelo(j.get("workplaceType")) != "?", "inhire: modelo de trabalho conhecido", j.get("workplaceType"))
    x = get(f"{api}/{j['jobId']}", {"X-Tenant": emp})
    confere(not faltam(x, ("publishedAt", "lastPublishedAt", "description")), "inhire: campos do detalhe", list(x))
    confere(data(x.get("lastPublishedAt")) is not None, "inhire: data legível", x.get("lastPublishedAt"))
    site = f"https://{emp}.inhire.app"
    js = re.findall(r'src="([^"]+\.js)"', pagina(f"{site}/vagas"))
    confere(any('"/vagas/:jobId/:jobSlug"' in pagina(urllib.parse.urljoin(site, u)) for u in js), "inhire: rota do link da vaga")

def greenhouse():
    for s in GREENHOUSE:
        vagas = get(f"https://boards-api.greenhouse.io/v1/boards/{s}/jobs").get("jobs", [])
        falta = {k for j in vagas for k in faltam(j, ("id", "title", "company_name", "absolute_url", "location", "first_published"))}
        confere(bool(vagas) and not falta, f"greenhouse {s}: vagas e campos", falta or "nenhuma vaga")
        time.sleep(PAUSA)

def notion():
    if not (os.getenv("NOTION_TOKEN") and os.getenv("NOTION_DATABASE_ID")): print("       notion: não configurado, pulado"); return
    destino = tabela.fonte_de_dados({"id": os.environ["NOTION_DATABASE_ID"]})
    tem = {k: p["type"] for k, p in tabela.api(f"data_sources/{destino}")["properties"].items()}
    quer = {"Vaga": "title", "Status": "select", "Área": "select", "Empresa": "rich_text", "Local": "rich_text", "Prazo": "date",
            "Link": "url", "Mensagem": "rich_text", "Motivo": "rich_text", "Fonte": "select"}
    confere(all(tem.get(k) == t for k, t in quer.items()), "notion: colunas e tipos", tem)

if __name__ == "__main__":
    tabela.ler_env()
    for fonte in (gupy, solides, inhire, greenhouse, notion):
        try: fonte()
        except Exception as e: confere(False, fonte.__name__, e)
    sys.exit(1 if ruins else 0)

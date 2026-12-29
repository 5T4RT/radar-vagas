"""Gupy: busca geral do portal, sem termo. Quem decide é o filtro."""
import re, time, urllib.parse

from config import ESTADO, IDADE_MAX_DIAS, PAUSA
from rede import get
from vaga import HOJE, data, modelo, nova

def empresa(j):
    """Algumas empresas preenchem o nome com o link do LinkedIn; aí vale o começo do endereço da vaga."""
    nome = (j.get("careerPageName") or "").strip()
    return urllib.parse.urlsplit(j["jobUrl"]).netloc.split(".")[0].replace("-", " ").title() if re.match(r"https?://|www\.", nome) else nome

def coletar(vistos):
    """Baixa tudo que é remoto e tudo do estado, sem termo de busca: quem decide é o filtro."""
    base = "https://portal.gupy.io/api/job-search/jobs?"
    for b in ({"workplaceType": "remote"}, {"state": ESTADO[0]}):
        offset = 0
        while offset < 9900:                        # a API recusa offset a partir de 10.000
            itens = get(base + urllib.parse.urlencode({**b, "limit": 100, "offset": offset})).get("data", [])
            if not itens: break
            for j in itens:
                yield nova("gupy", j["id"], j["name"], empresa(j), j["jobUrl"],
                           modelo=modelo(j.get("workplaceType")), cidade=j.get("city") or "", estado=j.get("state") or "", tipo=j.get("type"),
                           publicada=j.get("publishedDate"), prazo=j.get("applicationDeadline"),
                           descricao=j.get("description"))
            offset += len(itens)
            time.sleep(PAUSA)
            datas = [d for d in (data(j.get("publishedDate")) for j in itens) if d]
            if datas and all((HOJE - d).days > IDADE_MAX_DIAS + 3 for d in datas): break   # lista vem da mais nova

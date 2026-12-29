"""Greenhouse: API pública por empresa."""
import re, time

from config import GREENHOUSE, PAUSA
from rede import get
from vaga import norm, nova

def coletar(vistos):
    for s in GREENHOUSE:
        for j in get(f"https://boards-api.greenhouse.io/v1/boards/{s}/jobs?content=true").get("jobs", []):
            loc = (j.get("location") or {}).get("name", "")
            # "Remote" sozinho costuma ser de outro país; "Remoto", em português, é daqui
            remoto_br = norm(loc) == "remoto" or re.search(r"remot", norm(loc)) and re.search(r"brasil|brazil|latam", norm(loc))
            yield nova("greenhouse", j["id"], j["title"], j.get("company_name") or s, j["absolute_url"], cidade=loc,
                       modelo="remoto" if remoto_br else "?", publicada=j.get("first_published"), prazo=j.get("application_deadline"),
                       descricao=j.get("content"))
        time.sleep(PAUSA)

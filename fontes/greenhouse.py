"""Greenhouse: API pública por empresa."""
import re, time

from config import GREENHOUSE, PAUSA
from rede import get
from vaga import norm, nova

def coletar(vistos):
    for s in GREENHOUSE:
        for j in get(f"https://boards-api.greenhouse.io/v1/boards/{s}/jobs?content=true").get("jobs", []):
            loc = (j.get("location") or {}).get("name", "")
            remoto_br = re.search(r"remot", norm(loc)) and re.search(r"brasil|brazil|latam", norm(loc))
            yield nova("greenhouse", j["id"], j["title"], s, j["absolute_url"], cidade=loc,
                       modelo="remoto" if remoto_br else "?", publicada=j.get("first_published"), descricao=j.get("content"))
        time.sleep(PAUSA)

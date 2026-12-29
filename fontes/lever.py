"""Lever: API pública por empresa."""
import re, time

from config import LEVER, PAUSA
from rede import get
from vaga import modelo, norm, nova

def coletar(vistos):
    for s in LEVER:
        for j in get(f"https://api.lever.co/v0/postings/{s}?mode=json"):
            loc = (j.get("categories") or {}).get("location") or ""
            m = modelo(j.get("workplaceType"))
            if m == "remoto" and not re.search(r"brasil|brazil|latam|recife", norm(loc)): m = "?"
            yield nova("lever", j["id"], j["text"], s, j["hostedUrl"], cidade=loc, modelo=m,
                       publicada=j.get("createdAt"), descricao=j.get("descriptionPlain"))
        time.sleep(PAUSA)

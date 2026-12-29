"""Sólides: busca geral do portal, por modelo e por cidade."""
import re, time, urllib.parse

from config import IDADE_MAX_DIAS, MUNICIPIOS, PAUSA
from rede import get
from vaga import HOJE, data, modelo, norm, nova

def coletar(vistos):
    """Busca geral do portal: tudo que é remoto e tudo da RMR, da vaga mais nova para a mais antiga."""
    nomes = lambda xs: [norm(x.get("name")) for x in xs or []]
    for b in ({"jobsType": "remoto"}, {"locations": ",".join(f"{c} - PE" for c in MUNICIPIOS)}):
        for pagina in range(1, 200):
            itens = get("https://vagas.solides.com.br/api/vacancies?" + urllib.parse.urlencode({**b, "page": pagina, "take": 20})).get("data", [])
            if isinstance(itens, dict): itens = itens.get("data", [])
            if not itens: break
            for j in itens:
                if j.get("isHiddenJob"): continue
                m, pais = modelo(j.get("jobType")), ((j.get("address") or {}).get("country") or {}).get("code") or "BR"
                contrato, nivel, prazo = nomes(j.get("recruitmentContractType")), nomes(j.get("seniority")), j.get("date") or {}
                unico = contrato[0] if len(contrato) == 1 else ""
                tipo = next((t for ini, t in (("estagi", "internship"), ("jovem aprendiz", "apprentice"), ("aprendiz", "apprentice"),
                                              ("trainee", "trainee")) if unico.startswith(ini)), None)
                # o nível do cadastro entra como descrição: sozinho, leva a vaga para "revisar", não para "publicar"
                descricao = (j.get("description") or "") + (" Nível júnior." if "junior" in nivel else "")
                yield nova("solides", j["id"], j["title"], re.sub(r"[\s,.-]+(ltda|eireli|epp|me|s\.?/?a)\.?$", "", (j.get("companyName") or "").strip(), flags=re.I),
                           j.get("redirectLink") or f"https://vagas.solides.com.br/vaga/{j['id']}",
                           modelo="?" if m == "remoto" and pais != "BR" else m, cidade=(j.get("city") or {}).get("name") or "",
                           estado=(j.get("state") or {}).get("code") or "", tipo=tipo and f"vacancy_type_{tipo}", pcd=bool(j.get("pcdOnly")),
                           publicada=j.get("createdAt"), prazo=prazo.get("due") if prazo.get("show") else None, descricao=descricao)
            time.sleep(PAUSA)
            datas = [d for d in (data(j.get("createdAt")) for j in itens) if d]
            if datas and all((HOJE - d).days > IDADE_MAX_DIAS + 3 for d in datas): break

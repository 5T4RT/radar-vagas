"""Fluxo completo sem rede: fontes e Notion falsos, em pasta temporária. Rode: python simulacao.py"""
import datetime as dt, io, json, os, subprocess, tempfile, time, urllib.error, urllib.request
from pathlib import Path

for k in ("NOTION_TOKEN", "NOTION_DATABASE_ID"): os.environ.pop(k, None)
import coletor_vagas, fontes, memoria, notion
from vaga import HOJE

ha = lambda dias: (HOJE - dt.timedelta(days=dias)).isoformat()
paginas, esquema, detalhes = [], {}, []
notion_fora, cair_no_card, inhire_todo, chamadas, gupy_lenta = False, 0, 0, [], False

def g(i, nome, dias, **k):
    return {"id": i, "name": nome, "careerPageName": "Acme", "jobUrl": f"https://acme.gupy.io/{i}", "workplaceType": "remote",
            "city": "", "state": "", "type": "vacancy_type_effective", "publishedDate": ha(dias), "applicationDeadline": None,
            "description": "x", **k}
PE = {"workplaceType": "hybrid", "state": "Pernambuco"}
GUPY = {"workplaceType": [g(1, "Analista de Suporte Jr.", 1), g(2, "Dev Júnior", 40), g(3, "Estágio de SEO", 1), g(4, "Dev Sênior", 1)],
        "state": [g(5, "Desenvolvedor Jr/Pl", 14, city="Olinda", **PE), g(6, "Dev Júnior", 1, city="Caruaru", **PE),
                  g(7, "Assistente de TI", 1, city="Recife", **PE)]}
INHIRE = [{"jobId": "a", "displayName": "QA Júnior", "workplaceType": "Remote", "location": "BR"},
          {"jobId": "b", "displayName": "Dev Júnior PHP", "workplaceType": "Remote", "location": "MX"},
          {"jobId": "c", "displayName": "Estágio em TI", "workplaceType": "On-site", "location": "Recife, PE, BR"},
          {"jobId": "d", "displayName": "Dev Python Júnior", "workplaceType": "Remote", "location": "BR"}]   # antiga, republicada ontem
def s(i, titulo, tipo, cidade="", nivel=(), contrato=(), dias=1, **k):
    return {"id": i, "title": titulo, "companyName": "Beta Ltda", "jobType": tipo, "city": {"name": cidade}, "state": {"code": "PE" if cidade else "SP"},
            "seniority": [{"name": n} for n in nivel], "recruitmentContractType": [{"name": n} for n in contrato], "createdAt": ha(dias)[:10],
            "redirectLink": f"https://beta.vagas.solides.com.br/vaga/{i}", "description": "x", "date": {"due": ha(-9)[:10], "show": False}, **k}
SOLIDES = {"jobsType": [s(1, "Desenvolvedor PHP", "remoto", nivel=["Junior"]), s(2, "Dev Júnior", "remoto", isHiddenJob=True),
                        s(3, "Dev Júnior Go", "remoto", address={"country": {"code": "PT"}})],
           "locations": [s(4, "Suporte de TI", "hibrido", "Paulista", contrato=["Estágio"]), s(5, "Dev Júnior", "presencial", "Recife", dias=40)]}

def responder(req, timeout=0):
    u, corpo = req.full_url, json.loads(req.data) if req.data else None
    def erro(cod): raise urllib.error.HTTPError(u, cod, "", {}, io.BytesIO(b"{}"))
    global gupy_lenta
    if "gupy.io/api" in u:
        if gupy_lenta: gupy_lenta = False; raise TimeoutError("leitura demorou")
        chave = next(k for k in GUPY if k + "=" in u)
        r = {"data": GUPY[chave] if "offset=0" in u else []}
    elif "solides.com.br" in u:
        r = {"data": next(v for k, v in SOLIDES.items() if k + "=" in u) if "page=1&" in u else []}
    elif "greenhouse.io" in u:
        r = {"jobs": [{"id": i, "title": t, "company_name": "Gama", "location": {"name": l}, "first_published": ha(1), "content": "x",
                       "absolute_url": f"https://job-boards.greenhouse.io/gama/jobs/{i}"}
                      for i, t, l in ((1, "Dev Júnior Rust", "Remoto"), (2, "Dev Júnior Elixir", "Brasil"), (3, "Dev Júnior Lua", "Remote"))]}
    elif "api.inhire.app" in u:
        chamadas.append(u)
        if inhire_todo: erro(inhire_todo)
        if req.headers["X-tenant"] != "cora": erro(404)
        fim = u.split("/pages")[1]
        if fim: detalhes.append(fim); r = {"publishedAt": ha(30 if fim == "/c" else 90 if fim == "/d" else 2), "description": "x", **({"lastPublishedAt": ha(1)} if fim == "/d" else {})}
        else: r = {"tenantName": "Cora", "jobsPage": INHIRE}
    elif "api.notion.com" in u:
        if notion_fora: erro(404)
        if u.endswith("/databases"): esquema.update(corpo["initial_data_source"]["properties"]); r = {"id": "db"}
        elif "/databases/" in u: r = {"id": "db", "data_sources": [{"id": "ds"}]}
        else:
            assert corpo["parent"]["data_source_id"] == "ds"
            for k, v in corpo["properties"].items():
                tipo = next(iter(v)); assert tipo in esquema[k], f"coluna {k} com tipo errado"
                if tipo == "select": assert v["select"]["name"] in [o["name"] for o in esquema[k]["select"]["options"]], (k, v)
            if len(paginas) + 1 == cair_no_card: raise KeyboardInterrupt
            paginas.append(corpo["properties"]); r = {}
    else: raise AssertionError(f"chamada inesperada: {u}")
    return io.BytesIO(json.dumps(r).encode())

def rodar():
    paginas.clear(); detalhes.clear(); chamadas.clear()
    try: coletor_vagas.main()
    except SystemExit as e: codigo = e.code
    except KeyboardInterrupt: codigo = "caiu"
    return codigo, sorted((p["Vaga"]["title"][0]["text"]["content"], p["Status"]["select"]["name"]) for p in paginas)

def testar_memoria(pasta):
    """Branch "estado" num repositório local, sem rede."""
    def g(*a, onde="."): subprocess.run(["git", "-C", onde, *a], check=True, capture_output=True)
    hoje, velha = HOJE.date().isoformat(), ha(200)[:10]
    g("init", "--bare", "origem.git"); g("init", "copia"); os.chdir("copia"); g("remote", "add", "origin", "../origem.git")
    memoria.baixar(); assert memoria.ler() == {}, "branch que não existe começa vazia"
    memoria.salvar({"a": hoje, "velha": velha}); memoria.enviar()
    memoria.salvar({"b": hoje}); memoria.enviar()               # outra máquina, sem ter baixado: não apaga "a"
    memoria.VISTOS.unlink(); memoria.baixar()
    assert memoria.ler() == {"a": hoje, "b": hoje}, memoria.ler()
    g("remote", "set-url", "origin", "../nao-existe.git")
    try: memoria.baixar()
    except RuntimeError: pass
    else: raise AssertionError("origem fora do ar não pode passar por memória vazia")

urllib.request.urlopen, time.sleep = responder, lambda s: None
aqui = Path.cwd()
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as pasta:
    try:
        os.chdir(pasta)
        fontes.inhire.EMPRESAS = Path(pasta) / "empresas.json"
        fontes.inhire.EMPRESAS.write_text(json.dumps({"cora": "Cora", "outra": "Outra", **{f"e{i}": "E" for i in range(8)}}))
        ativas = fontes.inhire.EMPRESAS.read_text()
        fontes.inhire.EMPRESAS.write_text(json.dumps({"cora": "Cora", "sumiu": "Sumiu"}))
        notion.ENV = Path(pasta) / ".env"; notion.ENV.write_text("NOTION_TOKEN=x\n"); notion.ler_env()
        notion.criar("https://www.notion.so/Comunidade-1a2b3c4d5e6f1a2b3c4d5e6f1a2b3c4d?pvs=4"); notion.ler_env()
        notion_fora = True
        assert rodar()[0] == 1, "Notion fora do ar deve terminar com erro"
        notion_fora = False
        esperado = [("Analista de Suporte Jr.", "A publicar"), ("Assistente de TI", "Revisar"), ("Desenvolvedor Jr/Pl", "A publicar"),
                    ("Dev Python Júnior", "A publicar"),
                    ("Desenvolvedor PHP", "Revisar"), ("Dev Júnior Rust", "A publicar"), ("Dev Júnior Elixir", "Revisar"), ("QA Júnior", "A publicar"), ("Suporte de TI", "A publicar")]
        esperado.sort()
        cair_no_card, gupy_lenta = 3, True
        antes = rodar(); links = [p["Link"]["url"] for p in paginas]; textos = [p["Mensagem"]["rich_text"][0]["text"]["content"] for p in paginas]
        assert antes[0] == "caiu" and len(antes[1]) == 2, f"queda no terceiro card: {antes}"
        cair_no_card = 0
        r = rodar(); links += [p["Link"]["url"] for p in paginas]
        assert r[0] == 0 and sorted(antes[1] + r[1]) == esperado, f"retomada sem repetir nem perder: {antes} {r}"
        assert "https://cora.inhire.app/vagas/a/qa-junior" in links, f"o InHire só abre a vaga com o título no fim do link: {links}"
        assert "🏢 Beta\n📍 Híbrido em Paulista\n🎯 Estágio\n🔗" in Path("fila.md").read_text(encoding="utf-8") + "".join(textos), "mensagem da Sólides"
        r = rodar(); assert r == (0, []) and not detalhes, f"a coleta seguinte deveria vir vazia: {r} {detalhes}"
        assert "404:sumiu" in memoria.ler(), "empresa que saiu é pulada"
        assert "Estágio de SEO" not in Path("fila.md").read_text(encoding="utf-8")

        fontes.inhire.EMPRESAS.write_text(ativas); inhire_todo = 404
        assert rodar()[0] == 1 and "404:cora" not in memoria.ler(), "404 geral é falha da fonte, não sumiço das empresas"
        inhire_todo = 403
        assert rodar()[0] == 1 and len(chamadas) == 3, f"403 seguido deve parar a fonte: {len(chamadas)} chamadas"
        testar_memoria(pasta)
    finally: os.chdir(aqui)
print("simulação ok: tabela, queda e retomada do Notion, filtro, datas e links do InHire, repetidas, 403 e 404 gerais, memória")

"""Notion: cria a tabela e grava os cards."""
import json, os, re, sys, time, urllib.error
from pathlib import Path

import filtro, fontes, memoria
from rede import get
from vaga import data, mensagem, nova

ENV = Path(__file__).parent / ".env"
AREAS = [*filtro.VOC["fortes"], "a conferir"]
CORES = ["blue", "purple", "green", "pink", "yellow", "orange", "red", "brown", "gray"]
sem_virgula = lambda s: s.replace(",", "")              # o Notion não aceita vírgula em opção de seleção
texto = lambda s: [{"type": "text", "text": {"content": (s or "")[:1900]}}]

def ler_env():
    if ENV.exists():
        for linha in ENV.read_text(encoding="utf-8-sig").splitlines():
            k, sep, val = linha.partition("=")
            if sep and not k.strip().startswith("#"): os.environ.setdefault(k.strip(), val.strip().strip("\"'"))

def api(caminho, corpo=None):
    try:
        return get("https://api.notion.com/v1/" + caminho,
                   {"Authorization": f"Bearer {os.environ['NOTION_TOKEN']}", "Notion-Version": "2026-03-11",
                    "Content-Type": "application/json"}, json.dumps(corpo).encode() if corpo else None)
    except urllib.error.HTTPError as e:
        dica = {401: "token inválido: copie de novo em Configuration", 403: "a conexão precisa da permissão Insert content",
                404: "a conexão não enxerga essa página: no Notion, ••• > Connections > Add connection"}.get(e.code, "")
        try: detalhe = json.loads(e.read()).get("message", "")
        except Exception: detalhe = ""
        raise RuntimeError(f"Notion HTTP {e.code}. {dica or detalhe}") from None

def fonte_de_dados(banco):
    """As páginas entram na fonte de dados do banco, não no banco em si (API 2025-09-03 em diante)."""
    return (banco.get("data_sources") or api(f"databases/{banco['id']}")["data_sources"])[0]["id"]

def gravar(v, status, destino):
    prazo = data(v.get("prazo"))
    local = "Remoto" if v["modelo"] == "remoto" else f"Conferir: {v['cidade']}" if v["modelo"] == "?" else f"{v['modelo'].capitalize()}: {v['cidade'] or 'conferir'}"
    props = {"Vaga": {"title": texto(v["titulo"])}, "Empresa": {"rich_text": texto(v["empresa"])},
             "Status": {"select": {"name": status}}, "Área": {"select": {"name": sem_virgula(v["area"] or "a conferir")}},
             "Local": {"rich_text": texto(local)}, "Motivo": {"rich_text": texto(v["motivo"])},
             "Fonte": {"select": {"name": v["fonte"]}}, "Link": {"url": v["link"]},
             "Mensagem": {"rich_text": texto(mensagem(v))}}
    if prazo: props["Prazo"] = {"date": {"start": prazo.date().isoformat()}}
    bloco = {"object": "block", "type": "code", "code": {"language": "plain text", "rich_text": texto(mensagem(v))}}
    api("pages", {"parent": {"type": "data_source_id", "data_source_id": destino}, "properties": props, "children": [bloco]})
    time.sleep(0.4)

def criar(link):
    if not os.getenv("NOTION_TOKEN"): sys.exit(f"Falta a linha NOTION_TOKEN=... em {ENV}")
    achado = re.search(r"[0-9a-f]{32}(?=/?$)", link.split("?")[0].split("#")[0].replace("-", "").lower())
    if not achado: sys.exit("Não achei o id da página nesse link. Use Copy link na página do Notion.")
    opcoes = lambda nomes: {"select": {"options": [{"name": sem_virgula(n), "color": CORES[i % 9]} for i, n in enumerate(nomes)]}}
    status = [{"name": "A publicar", "color": "green"}, {"name": "Revisar", "color": "yellow"},
              {"name": "Publicada", "color": "blue"}, {"name": "Descartada", "color": "gray"}]
    banco = api("databases", {
        "parent": {"type": "page_id", "page_id": achado[0]}, "title": texto("Vagas da comunidade"),
        "initial_data_source": {"properties": {
            "Vaga": {"title": {}}, "Status": {"select": {"options": status}}, "Área": opcoes(AREAS),
            "Empresa": {"rich_text": {}}, "Local": {"rich_text": {}}, "Prazo": {"date": {}}, "Link": {"url": {}},
            "Mensagem": {"rich_text": {}}, "Motivo": {"rich_text": {}},
            "Fonte": opcoes(fontes.ATIVAS), "Coletada em": {"created_time": {}}}}})
    linhas = [l for l in ENV.read_text(encoding="utf-8-sig").splitlines() if not l.startswith("NOTION_DATABASE_ID")] if ENV.exists() else []
    ENV.write_text("\n".join(linhas + [f"NOTION_DATABASE_ID={banco['id']}"]) + "\n", encoding="utf-8")
    ignora = ENV.with_name(".gitignore")
    atual = ignora.read_text(encoding="utf-8") if ignora.exists() else ""
    if ".env" not in atual.split(): ignora.write_text(atual + ("" if not atual or atual.endswith("\n") else "\n") + ".env\n", encoding="utf-8")
    exemplo = nova("gupy", 0, "Exemplo: pode apagar esta linha", "Empresa Teste", "https://portal.gupy.io", modelo="híbrido",
                   cidade="Recife", motivo="teste de conexão", area="Desenvolvimento")
    gravar(exemplo, "Revisar", fonte_de_dados(banco))
    print(f"Tabela criada: {banco.get('url', 'veja na página do Notion')}\nNOTION_DATABASE_ID={banco['id']} (já salvo no .env)")
    if memoria.VISTOS.exists(): print("Já existe vistos.json: apague-o para a próxima coleta mandar ao Notion as vagas que já apareceram.")

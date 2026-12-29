#!/usr/bin/env python3
"""Coleta vagas de TI para estágio/júnior (remotas ou na Região Metropolitana do Recife) e gera a fila
de mensagens para copiar e colar no WhatsApp. Só biblioteca padrão. Python 3.10+.

  python coletor_vagas.py            coleta e grava fila.md
  python coletor_vagas.py --fonte solides   coleta só uma fonte
  python coletor_vagas.py --teste    testa os filtros, sem rede

  python coletor_vagas.py --criar-notion LINK_DA_PAGINA   cria a tabela no Notion (uma vez só)

Notion: guarde NOTION_TOKEN=... no arquivo .env, ao lado deste script. O NOTION_DATABASE_ID
é preenchido por --criar-notion. No GitHub, os dois viram segredos do repositório.
"""
import csv, os, sys
from pathlib import Path

import filtro, fontes, memoria, notion
from vaga import HOJE, avaliar, chave, mensagem

FILA = Path("fila.md")

def main(nomes=tuple(fontes.ATIVAS)):
    vistos, pendentes = memoria.ler(), set()         # pendentes: na fila, mas ainda sem card; não vão para o disco
    salvar = lambda: memoria.salvar({k: d for k, d in vistos.items() if k not in pendentes})
    fila, falhas, fora = {"publicar": [], "revisar": []}, 0, []
    for fonte in nomes:
        n = 0
        try:
            for v in fontes.ATIVAS[fonte].coletar(vistos):
                n += 1
                if v["id"] in vistos or chave(v) in vistos: continue
                d, v["motivo"], v["area"] = avaliar(v)
                if v["motivo"] == "fora de TI" and (filtro.nivel(v["titulo"])[0] or v.get("tipo") in filtro.TIPOS):
                    fora.append([v["titulo"], v["empresa"], v["link"]])
                if d in fila:
                    fila[d].append(v)
                    vistos[v["id"]] = vistos[chave(v)] = HOJE.date().isoformat()
                    pendentes |= {v["id"], chave(v)}
        except Exception as e:                       # uma fonte fora do ar não derruba as outras
            falhas += 1; print(f"FALHA {fonte}: {e}", file=sys.stderr)
        print(f"{fonte}: {n} lidas")
        if fonte in fontes.NUNCA_VAZIAS and n == 0:
            falhas += 1; print(f"ALERTA: {fonte} devolveu zero; endpoint mudou?", file=sys.stderr)
        salvar()
    blocos = [f"# Fila de {HOJE:%d/%m/%Y}"]
    for nome, vs in fila.items():
        blocos.append(f"## {nome.capitalize()} ({len(vs)})")
        blocos += [(f"_{v['motivo']}_\n\n" if nome == "revisar" else "") + f"```\n{mensagem(v)}\n```" for v in vs]
    FILA.write_text("\n\n".join(blocos) + "\n", encoding="utf-8")
    with open("descartadas.csv", "w", newline="", encoding="utf-8-sig") as f:   # leia de vez em quando: é daqui que saem termos novos
        csv.writer(f).writerows([["titulo", "empresa", "link"], *fora])
    if not (os.getenv("NOTION_TOKEN") and os.getenv("NOTION_DATABASE_ID")): pendentes.clear(); salvar()
    elif any(fila.values()):
        try: destino = notion.fonte_de_dados({"id": os.environ["NOTION_DATABASE_ID"]})
        except Exception as e: destino = None; print(f"FALHA notion: {e}", file=sys.stderr)
        for nome, vs in fila.items():
            for v in vs:
                try:
                    if not destino: raise RuntimeError("tabela inacessível")
                    notion.gravar(v, "A publicar" if nome == "publicar" else "Revisar", destino)
                except Exception as e:
                    falhas += 1; print(f"FALHA notion {v['id']}: {e}", file=sys.stderr)   # continua pendente: tenta na próxima
                    continue
                pendentes -= {v["id"], chave(v)}; salvar()   # a cada card: se cair no meio, não repete os criados
    print(f"publicar={len(fila['publicar'])} revisar={len(fila['revisar'])} -> {FILA}")
    sys.exit(1 if falhas else 0)

if __name__ == "__main__":
    notion.ler_env()
    if "--teste" in sys.argv: import testes; testes.rodar()
    elif "--criar-notion" in sys.argv: notion.criar(sys.argv[-1])
    elif "--fonte" in sys.argv:
        nome = sys.argv[sys.argv.index("--fonte") + 1:][:1]
        if not nome or nome[0] not in fontes.ATIVAS: sys.exit("Fontes: " + ", ".join(fontes.ATIVAS))
        main(nome)
    else: main()

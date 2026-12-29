# Coletor de vagas de TI: estágio e júnior

Reúne vagas de estágio, trainee, aprendiz e júnior em TI, remotas no Brasil ou na Região Metropolitana do Recife. Um filtro separa as vagas, e cada uma vira um card no Notion com a mensagem pronta. A publicação no grupo de WhatsApp é manual.

As fontes são Gupy, Sólides e InHire. Greenhouse e Lever já têm leitura pronta, mas nenhuma empresa cadastrada.

## Aviso

As vagas vêm de páginas públicas de carreira. Este projeto não tem vínculo com as empresas nem com as plataformas citadas. A candidatura é feita sempre no site oficial de cada empresa.

`dados/inhire_empresas.json` lista apenas o endereço público da página de carreiras de cada empresa. Estar na lista não indica parceria nem que haja vaga aberta.

**Representa uma empresa e quer sair da lista?** Abra uma issue com o nome dela e a linha será removida.

## Como usar

Requer Python 3.10 ou mais novo e Git, sem bibliotecas externas.

```
python coletor_vagas.py --teste    # testa os filtros, sem rede
python simulacao.py                # fluxo completo com serviços falsos, sem rede
python sonda.py                    # confere os formatos reais das fontes, só leitura
python coletor_vagas.py            # coleta tudo e grava fila.md (~20 min)
python coletor_vagas.py --fonte solides   # só uma fonte
```

Para enviar ao Notion, crie um arquivo `.env` com `NOTION_TOKEN=...` e rode uma vez:

```
python coletor_vagas.py --criar-notion "LINK_DA_PAGINA"
```

Se a coleta também roda no GitHub, sincronize a memória para não repetir vagas:

```
python memoria.py baixar           # antes de coletar
python memoria.py enviar           # depois; exige permissão de escrita no repositório
```

### No GitHub Actions

| Workflow | Quando roda | O que faz |
| --- | --- | --- |
| `coletar.yml` | 07:17 e 14:17 (Recife), de segunda a sexta, ou à mão | Testa, coleta, cria os cards e atualiza a branch `estado` |
| `testes.yml` | Push na `main` e pull requests | Roda os testes e a simulação, sem segredos |

`NOTION_TOKEN` e `NOTION_DATABASE_ID` são segredos do repositório. O `.env` nunca deve ser versionado.

## Arquivos

| Arquivo | Função |
| --- | --- |
| `coletor_vagas.py` | Comandos e o fluxo da coleta |
| `config.py` | Região, idade máxima da vaga e pausas |
| `fontes/` | Um módulo por fonte de vagas |
| `vaga.py` | Formato da vaga, região, repetidas e mensagem |
| `filtro.py` | Decide se a vaga é de TI e de entrada |
| `notion.py` | Cria a tabela e os cards |
| `rede.py` | Requisições e novas tentativas |
| `memoria.py` | Guarda as vagas já vistas e as sincroniza com a branch `estado` |
| `testes.py`, `simulacao.py`, `sonda.py` | Testes das regras, do fluxo e dos formatos reais |
| `dados/` | Vocabulário do filtro, títulos com o resultado esperado e empresas do InHire |
| `docs/` | Guia, decisões e pendências |
| `.github/workflows/` | Coleta agendada e testes |
| `CLAUDE.md`, `.claude/` | Instruções e permissões para agentes de IA |

A coleta também gera `fila.md`, `descartadas.csv` e `vistos.json`, que ficam fora do Git.

## Como contribuir

Uma vaga boa foi descartada? Acrescente o título em `dados/testes_filtro.tsv`, o termo que faltou em `dados/termos_ti.json` e rode `--teste` e `simulacao.py`. Antes de mudar a leitura de uma fonte, rode também `sonda.py`.

## Licença

O código está sob a [licença MIT](LICENSE). Ela não cobre os nomes de empresas nem os títulos de vagas usados nos testes, que pertencem às suas fontes.

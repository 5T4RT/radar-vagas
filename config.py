"""O que se ajusta no projeto. As empresas do InHire ficam em dados/inhire_empresas.json."""
from pathlib import Path

DADOS = Path(__file__).parent / "dados"
ESTADO = ("Pernambuco", "pe")
# Região Metropolitana do Recife (LC 382/2018; Goiana saiu com a LC 426/2020)
MUNICIPIOS = ["Abreu e Lima", "Araçoiaba", "Cabo de Santo Agostinho", "Camaragibe", "Igarassu", "Ilha de Itamaracá", "Ipojuca",
              "Itapissuma", "Jaboatão dos Guararapes", "Moreno", "Olinda", "Paulista", "Recife", "São Lourenço da Mata"]
# sem acento, em minúsculas
APELIDOS = {"jaboatao", "cabo", "itamaraca", "grande recife", "regiao metropolitana do recife", "rmr"}
HOMONIMOS = {"paulista", "moreno", "cabo", "rmr"}     # só valem se o texto também citar Pernambuco
IDADE_MAX_DIAS = 15             # pode ficar assim: vistos.json impede que a mesma vaga volte
PAUSA = 1.5                     # segundos entre requisições
PAUSA_INHIRE = 0.5              # são centenas de empresas, uma chamada curta para cada
GREENHOUSE = ["ifoodcarreiras"]   # job-boards.greenhouse.io/<slug>
LEVER = []                      # jobs.lever.co/<slug>
UA = "coletor-vagas-comunidade/1.0 (uso comunitario, baixo volume)"

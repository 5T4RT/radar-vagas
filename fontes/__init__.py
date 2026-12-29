"""Fontes de vagas. Para criar uma: um módulo com coletar(vistos), que devolve vaga.nova(...), e o nome dele aqui.
`vistos` é a memória das coletas; só o InHire precisa dela."""
from . import greenhouse, gupy, inhire, lever, solides

ATIVAS = {"gupy": gupy, "solides": solides, "inhire": inhire, "greenhouse": greenhouse, "lever": lever}
NUNCA_VAZIAS = {"gupy", "solides", "inhire"}      # zero vagas nelas é sinal de que o endereço mudou

"""Memória das vagas já vistas (vistos.json) e a cópia dela na branch "estado", fora do histórico do código.

  python memoria.py baixar    traz a memória da branch (antes de coletar)
  python memoria.py enviar    junta com a da branch e publica (depois de coletar)
"""
import datetime as dt, json, os, subprocess, sys, time
from pathlib import Path

VISTOS, DIAS, BRANCH = Path("vistos.json"), 120, "estado"
ROBO = ("-c", "user.name=github-actions[bot]", "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com")

def validas(d):
    corte = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=DIAS)).date().isoformat()
    return {k: dia for k, dia in d.items() if dia >= corte}

def ler():
    return validas(json.loads(VISTOS.read_text(encoding="utf-8"))) if VISTOS.exists() else {}

def salvar(d):
    """Troca o arquivo de uma vez: uma queda no meio não deixa JSON pela metade."""
    tmp = VISTOS.with_suffix(".tmp")
    tmp.write_text(json.dumps(validas(d), indent=0, sort_keys=True), encoding="utf-8")
    for tentativa in range(5):
        try: return os.replace(tmp, VISTOS)
        except PermissionError:                     # antivírus ou sincronizador com o arquivo aberto
            if tentativa == 4: raise
            time.sleep(0.3)

def git(*args, entrada=None, aceita=(0,)):
    r = subprocess.run(["git", *args], input=entrada, capture_output=True)
    if r.returncode not in aceita: raise RuntimeError(f"git {args[0]}: {r.stderr.decode(errors='replace').strip()}")
    return r.returncode, r.stdout.decode()

def remota():
    """(commit, memória) da branch. Só 'não existe' vale como vazia; falha de rede é erro, para não repetir vagas."""
    if git("ls-remote", "--exit-code", "--heads", "origin", BRANCH, aceita=(0, 2))[0] == 2: return None, {}
    git("fetch", "--depth=1", "origin", BRANCH)
    commit = git("rev-parse", "FETCH_HEAD")[1].strip()
    return commit, json.loads(git("show", f"{commit}:vistos.json")[1])

def juntar(a, b):
    return {k: max(a.get(k, ""), b.get(k, "")) for k in a.keys() | b.keys()}

def baixar():
    salvar(juntar(remota()[1], ler()))
    print(f"memória: {len(ler())} registros")

def enviar():
    if not VISTOS.exists(): print("memória: nada para enviar"); return
    pai, antiga = remota()
    salvar(juntar(antiga, ler()))
    if pai and ler() == antiga: print("memória: sem mudança"); return
    blob = git("hash-object", "-w", "--stdin", entrada=VISTOS.read_bytes())[1].strip()
    arvore = git("mktree", entrada=f"100644 blob {blob}\tvistos.json\n".encode())[1].strip()
    commit = git(*ROBO, "commit-tree", arvore, *(["-p", pai] if pai else []), "-m", "chore: atualiza a memória de vagas vistas")[1].strip()
    git("push", "origin", f"{commit}:refs/heads/{BRANCH}")
    print(f"memória: {len(ler())} registros enviados")

if __name__ == "__main__":
    acao = {"baixar": baixar, "enviar": enviar}.get(sys.argv[-1])
    if not acao: sys.exit(__doc__)
    acao()

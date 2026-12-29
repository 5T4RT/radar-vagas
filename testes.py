"""Regras de filtro, região, datas e repetidas, sem rede. Rode: python coletor_vagas.py --teste"""
import datetime as dt, sys

import filtro
from config import DADOS
from fontes import gupy
from vaga import HOJE, avaliar, chave, mensagem, na_regiao, nova

def rodar():
    ha = lambda n: (HOJE - dt.timedelta(days=n)).isoformat()
    ok = ruins = 0
    def confere(obtido, esperado, nome):
        nonlocal ok, ruins
        if obtido == esperado: ok += 1
        else: ruins += 1; print(f"ERRO {nome}: esperado {esperado}, veio {obtido}")
    for linha in (DADOS / "testes_filtro.tsv").read_text(encoding="utf-8").splitlines():
        if linha and not linha.startswith("#"):
            esperado, titulo = linha.split("\t", 1)
            confere(filtro.classificar(titulo)[0], esperado, titulo)
    E, desc = "vacancy_type_internship", "Curso de Sistemas de Informação. Python, SQL, Git, APIs, Linux e React."
    for titulo, k, esperado in [
        ("Estágio em TI", dict(modelo="híbrido", cidade="Recife", tipo=E, publicada=ha(1)), "publicar"),
        ("Estágio em Desenvolvimento", dict(modelo="remoto", tipo=E, publicada=ha(1), descricao=desc), "publicar"),
        ("Estágio em Desenvolvimento", dict(modelo="remoto", tipo=E, publicada=ha(1), descricao="Apoio à criação de coleções de roupas."), "descartar"),
        ("Estágio Superior", dict(modelo="remoto", tipo=E, publicada=ha(1), descricao=desc), "revisar"),
        ("Analista de Sistemas", dict(modelo="remoto", publicada=ha(1), descricao="Vaga de nível júnior. " + desc), "revisar"),
        ("Dev Júnior", dict(modelo="remoto", publicada="2022-03-10T19:12:22.000Z"), "descartar"),
        ("Dev Júnior", dict(modelo="presencial", cidade="São Paulo", publicada=ha(1)), "descartar"),
        ("Dev Júnior", dict(modelo="híbrido", cidade="Jaboatão dos Guararapes", estado="Pernambuco", publicada=ha(1)), "publicar"),
        ("Dev Júnior", dict(modelo="híbrido", cidade="Caruaru", estado="Pernambuco", publicada=ha(1)), "descartar"),
        ("Dev Júnior", dict(modelo="remoto", publicada=ha(1), prazo=ha(3)), "descartar"),
        ("Banco de Talentos | Dev Júnior", dict(modelo="remoto", publicada=ha(1)), "descartar"),
        ("Dev Júnior", dict(modelo="remoto"), "revisar"),
        ("Dev Júnior", dict(modelo="?", cidade="Brasil", publicada=ha(1)), "revisar"),
        ("Dev Júnior", dict(modelo="?", cidade="São Paulo, Brazil", publicada=ha(1)), "descartar"),
        ("Dev Júnior", dict(modelo="remoto", tipo="vacancy_type_talent_pool", publicada=ha(1)), "descartar"),
        ("Suporte Técnico de TI", dict(modelo="remoto", tipo="vacancy_type_trainee", publicada=ha(1)), "publicar"),
    ]: confere(avaliar(nova("teste", 1, titulo, "X", "http://x", **k))[0], esperado, titulo)
    for cidade, estado, esperado in [
        ("Recife", "Pernambuco", True), ("Paulista", "Pernambuco", True), ("Abreu e Lima", "Pernambuco", True),
        ("Cabo de Santo Agostinho", "PE", True), ("São Lourenço da Mata", "Pernambuco", True), ("Recife, PE, Brasil", "", True),
        ("Recife", "", True), ("Olinda - PE", "", True), ("São Paulo / Recife", "", True), ("Paulista, PE", "", True),
        ("Recife e Olinda", "", True), ("Paulista", "Paraíba", False), ("Paulista", "", False), ("Av. Paulista, São Paulo, SP", "", False),
        ("Goiana", "Pernambuco", False), ("Goiânia", "Goiás", False), ("Petrolina", "Pernambuco", False), ("", "", False),
    ]: confere(na_regiao(cidade, estado), esperado, f"região: {cidade}/{estado}")
    confere([filtro.classificar(t)[2] for t in ("Android Cloud Jr", "Cloud Android Jr")], [filtro.classificar(t)[2] for t in ("Android Jr", "Cloud Jr")],
            "área: no empate, vale o primeiro termo")
    a = nova("gupy", 1, "Desenvolvedor Júnior (Python)", "Acme", "", modelo="remoto")
    b = nova("inhire", 9, "Desenvolvedor  Python - Junior", "ACME", "", modelo="remoto")
    confere(chave(a), chave(b), "duplicata entre plataformas")
    confere("mais de um nível" in mensagem({**a, "titulo": "Scrum Master Jr"}), False, "Scrum Master não é nível")
    confere([gupy.empresa({"careerPageName": n, "jobUrl": "https://grupo-x.gupy.io/job/1"}) for n in ("https://www.linkedin.com/company/x", "Acme")],
            ["Grupo X", "Acme"], "nome de empresa da Gupy")
    a = nova("gupy", 1, "Dev Júnior", "Acme", "", modelo="híbrido", cidade="Recife", estado="Pernambuco")
    b, outra = ({**a, "cidade": c, "estado": ""} for c in ("Recife, PE", "Olinda, PE"))
    confere(chave(a), chave(b), "duplicata híbrida entre plataformas")
    confere(chave(a) == chave(outra), False, "cidades diferentes não são duplicata")
    confere("🎯 Trainee" in mensagem({**a, "titulo": "Programa TI", "tipo": "vacancy_type_trainee"}), True, "nível pelo tipo da Gupy")
    print(f"{ok} testes passaram, {ruins} falharam")
    sys.exit(1 if ruins else 0)

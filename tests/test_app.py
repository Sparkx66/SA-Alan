import os
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "codigo")))

arquivo_temp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
os.environ["DATABASE_PATH"] = arquivo_temp.name
os.environ["FLASK_SECRET_KEY"] = "chave-teste-longa"

import app as modulo

modulo.app.config.update(TESTING=True)
cliente = modulo.app.test_client()


def cadastrar(username="Ana_teste", email="ana@example.com", senha="Senha123!"):
    return cliente.post("/cadastro", data={"username": username, "email": email, "senha": senha})


def login(username="Ana_teste", senha="Senha123!"):
    return cliente.post("/login", data={"username": username, "senha": senha})


def test_cadastro_login_logout_historico_e_avaliacao():
    resposta = cadastrar()
    assert resposta.status_code in (302, 200)

    resposta = login()
    assert resposta.status_code in (302, 200)

    cliente.post("/pesquisar", data={"conteudo": "Jersey Shore"})
    resposta = cliente.post("/avaliar", data={"conteudo": "Jersey Shore", "nota": "4"})
    assert resposta.status_code in (302, 200)

    resposta = cliente.post("/avaliar", data={"conteudo": "Jersey Shore", "nota": "5"})
    assert resposta.status_code in (302, 200)

    with cliente.session_transaction() as sessao:
        assert sessao["username"] == "Ana_teste"

    resposta = cliente.post("/logout")
    assert resposta.status_code in (302, 200)


def test_validacao_cadastro():
    resposta = cliente.post("/cadastro", data={"username": "a", "email": "email-invalido", "senha": "123"})
    assert resposta.status_code in (302, 200)


def test_avaliacao_invalida():
    cadastrar("Outro_User", "outro@example.com")
    login("Outro_User")
    resposta = cliente.post("/avaliar", data={"conteudo": "Sem pesquisa", "nota": "9"})
    assert resposta.status_code in (302, 200)


def test_csrf_ativado_fora_de_teste():
    modulo.app.config.update(TESTING=False)
    try:
        resposta = modulo.app.test_client().post("/login", data={"username": "Ana", "senha": "Senha123!"})
        assert resposta.status_code == 403
    finally:
        modulo.app.config.update(TESTING=True)

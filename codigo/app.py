from flask import (
    Flask,
    request,
    session,
    redirect,
    render_template,
    url_for,
    flash
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from datetime import datetime

import sqlite3
import os
import requests
import uuid
import unicodedata
import re
import secrets
import hmac
import time

from dotenv import load_dotenv


# ==========================================
# CONFIGURACAO DO BANCO DE DADOS
# ==========================================

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

load_dotenv(os.path.join(BASE_DIR, ".env"))

caminho_banco = os.getenv(
    "DATABASE_PATH",
    os.path.join(BASE_DIR, "banco_de_dados", "streaming.db")
)


_catalogo_cache = {
    "dados": None,
    "expira_em": 0
}


def conectar_banco():
    try:
        conexao = sqlite3.connect(caminho_banco)
        conexao.execute("PRAGMA foreign_keys = ON")
        return conexao
    except sqlite3.OperationalError as erro:
        raise RuntimeError("Nao foi possivel abrir o banco de dados.") from erro


def criar_tabelas():
    conexao = conectar_banco()

    try:
        cursor = conexao.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome_usuario VARCHAR(50) NOT NULL UNIQUE,
                email VARCHAR(100) NOT NULL UNIQUE,
                senha_hash TEXT NOT NULL,
                plano TEXT NOT NULL DEFAULT 'Básico'
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS historico (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario_id INTEGER NOT NULL,
                conteudo TEXT NOT NULL,
                data TEXT NOT NULL,

                FOREIGN KEY (usuario_id)
                    REFERENCES usuarios(id)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS avaliacoes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario_id INTEGER NOT NULL,
                conteudo TEXT NOT NULL,
                nota INTEGER NOT NULL CHECK (nota BETWEEN 1 AND 5),

                FOREIGN KEY (usuario_id)
                    REFERENCES usuarios(id),

                UNIQUE (usuario_id, conteudo)
            )
        """)

        conexao.commit()

    finally:
        conexao.close()


# ==========================================
# CONFIGURACAO DO FLASK
# ==========================================

app = Flask(
    __name__,
    template_folder="../interface",
    static_folder="../static"
)

SECRET_KEY = os.getenv("FLASK_SECRET_KEY")
if not SECRET_KEY or SECRET_KEY == "COLOQUE_A_CHAVE_GERADA_AQUI":
    SECRET_KEY = os.getenv("DEV_SECRET_KEY") or secrets.token_hex(32)

app.config.update(
    SECRET_KEY=SECRET_KEY,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true",
    PERMANENT_SESSION_LIFETIME=7200,
)


@app.before_request
def proteger_csrf():
    if request.method != "POST" or app.config.get("TESTING"):
        return None

    token_sessao = session.get("csrf_token")
    token_formulario = request.form.get("csrf_token")
    if not token_sessao or not token_formulario:
        return render_template("resultado_erro.html", mensagem="Requisicao invalida. Atualize a pagina e tente novamente."), 403
    if not hmac.compare_digest(token_sessao, token_formulario):
        return render_template("resultado_erro.html", mensagem="Requisicao invalida. Atualize a pagina e tente novamente."), 403
    return None


@app.context_processor
def adicionar_variaveis_globais():
    if not session.get("csrf_token"):
        session["csrf_token"] = secrets.token_hex(32)
    return {"csrf_token": session["csrf_token"]}


# Carrega as variaveis do arquivo .env na raiz do projeto
load_dotenv(os.path.join(BASE_DIR, ".env"))


# ==========================================
# FUNCOES AUXILIARES
# ==========================================

def usuario_logado():
    return "username" in session


def normalizar(texto):
    texto = unicodedata.normalize("NFD", str(texto))

    texto = "".join(
        caractere
        for caractere in texto
        if unicodedata.category(caractere) != "Mn"
    )

    return texto.casefold().strip()


# ==========================================
# INTEGRACAO COM O PLUTO TV
# ==========================================

def encontrar_conteudos(dados, resultados=None):
    # Identifica filmes e series dentro da resposta do catalogo

    if resultados is None:
        resultados = {}

    if isinstance(dados, dict):

        identificador = dados.get("_id")
        nome = dados.get("name")
        tipo = str(dados.get("type", "")).lower()

        if (
            identificador
            and nome
            and tipo in ("movie", "series")
        ):
            resultados[identificador] = {
                "id": identificador,
                "nome": nome,
                "tipo": tipo
            }

        for valor in dados.values():
            encontrar_conteudos(valor, resultados)

    elif isinstance(dados, list):

        for item in dados:
            encontrar_conteudos(item, resultados)

    return list(resultados.values())


def montar_url_pluto(conteudo, temporada=None):
    # Monta o endereco conforme o tipo de conteudo

    identificador = conteudo["id"]
    tipo = conteudo["tipo"]

    if tipo == "movie":
        return (
            "https://pluto.tv/br/on-demand/movies/"
            f"{identificador}/details"
        )

    if tipo == "series":
        temporada = temporada or 1
        return (
            "https://pluto.tv/br/on-demand/series/"
            f"{identificador}/season/{temporada}"
        )

    return None


def obter_temporada_disponivel(conteudo, token, headers):
    if conteudo["tipo"] != "series":
        return None

    try:
        resposta = requests.get(
            f"https://api.pluto.tv/v3/vod/series/{conteudo['id']}/seasons",
            params={"includeItems": "true", "deviceType": "web"},
            headers={**headers, "Authorization": f"Bearer {token}", "Accept": "application/json"},
            timeout=15
        )
        resposta.raise_for_status()
        dados = resposta.json()

        numeros = []
        if isinstance(dados, dict):
            dados = dados.get("seasons", dados.get("items", []))
        if isinstance(dados, list):
            for item in dados:
                if isinstance(item, dict):
                    valor = item.get("number", item.get("seasonNumber", item.get("season")))
                    if isinstance(valor, int):
                        numeros.append(valor)
        return min(numeros) if numeros else 1
    except (requests.RequestException, ValueError, KeyError, TypeError):
        return 1


def buscar_conteudos_pluto(pesquisa):
    if _catalogo_cache["dados"] is not None and time.time() < _catalogo_cache["expira_em"]:
        catalogo = _catalogo_cache["dados"]
        conteudos = encontrar_conteudos(catalogo)
        termo = normalizar(pesquisa)
        resultados = [c for c in conteudos if termo in normalizar(c["nome"])]
        if not resultados:
            return None, "Titulo nao encontrado no catalogo consultado do Pluto TV."
        resultados.sort(key=lambda c: (normalizar(c["nome"]) != termo, not normalizar(c["nome"]).startswith(termo), len(c["nome"])))
        exatos = [c for c in resultados if normalizar(c["nome"]) == termo]
        if len(exatos) == 1:
            resultados = exatos
        opcoes = []
        for c in resultados[:20]:
            opcoes.append({"id": c["id"], "nome": c["nome"], "tipo": c["tipo"], "url": montar_url_pluto(c)})
        if len(opcoes) == 1:
            return opcoes, None
        return opcoes, ("Mais de 20 correspondencias foram encontradas. Refine a pesquisa." if len(resultados) > 20 else None)
    # Inicia uma sessao no Pluto TV

    url_boot = "https://boot.pluto.tv/v4/start"

    parametros = {
        "appName": "web",
        "appVersion": "8.0.0",
        "deviceVersion": "1.0.0",
        "deviceModel": "web",
        "deviceMake": "chrome",
        "deviceType": "web",
        "clientID": str(uuid.uuid4()),
        "clientModelNumber": "1.0.0",
        "serverSideAds": "false",
        "drmCapabilities": "widevine:L3",
        "blockingMode": ""
    }

    headers = {
        "Origin": "https://pluto.tv",
        "Referer": "https://pluto.tv/",
        "User-Agent": "Mozilla/5.0"
    }

    try:
        resposta = requests.get(
            url_boot,
            params=parametros,
            headers=headers,
            timeout=20
        )

        resposta.raise_for_status()

        dados_boot = resposta.json()
        token = dados_boot.get("sessionToken")

        if not token:
            return None, "Nao foi possivel iniciar uma sessao no Pluto TV."

        # Consulta o catalogo de filmes e series

        url_catalogo = "https://api.pluto.tv/v3/vod/categories"

        parametros_catalogo = {
            "includeItems": "true",
            "deviceType": "web"
        }

        headers_catalogo = {
            **headers,
            "Authorization": f"Bearer {token}",
            "Accept": "application/json"
        }

        resposta_catalogo = requests.get(
            url_catalogo,
            params=parametros_catalogo,
            headers=headers_catalogo,
            timeout=60
        )

        resposta_catalogo.raise_for_status()

        catalogo = resposta_catalogo.json()
        _catalogo_cache["dados"] = catalogo
        _catalogo_cache["expira_em"] = time.time() + 3600

        # Extrai filmes e series

        conteudos = encontrar_conteudos(catalogo)

        termo = normalizar(pesquisa)

        # Procura titulos que contenham o termo pesquisado

        resultados = [
            conteudo
            for conteudo in conteudos
            if termo in normalizar(conteudo["nome"])
        ]

        if not resultados:
            return None, "Titulo nao encontrado no catalogo consultado do Pluto TV."

        # Organiza os resultados por relevancia

        resultados.sort(
            key=lambda conteudo: (
                normalizar(conteudo["nome"]) != termo,
                not normalizar(conteudo["nome"]).startswith(termo),
                len(conteudo["nome"])
            )
        )

        # Se houver apenas uma correspondencia exata,
        # abre diretamente esse conteudo

        exatos = [
            conteudo
            for conteudo in resultados
            if normalizar(conteudo["nome"]) == termo
        ]

        if len(exatos) == 1:
            resultados = exatos

        # Se houver somente um resultado, nao precisa
        # apresentar uma pagina de selecao

        if len(resultados) == 1:
            conteudo = resultados[0]
            temporada = obter_temporada_disponivel(conteudo, token, headers) if conteudo["tipo"] == "series" else None
            return [{
                "id": conteudo["id"],
                "nome": conteudo["nome"],
                "tipo": conteudo["tipo"],
                "url": montar_url_pluto(conteudo, temporada)
            }], None

        # Prepara os resultados para a pagina de escolha

        opcoes = []

        for conteudo in resultados[:20]:
            temporada = obter_temporada_disponivel(conteudo, token, headers) if conteudo["tipo"] == "series" else None
            opcoes.append({
                "id": conteudo["id"],
                "nome": conteudo["nome"],
                "tipo": conteudo["tipo"],
                "url": montar_url_pluto(conteudo, temporada)
            })

        aviso = "Mais de 20 correspondencias foram encontradas. Refine a pesquisa." if len(resultados) > 20 else None
        return opcoes, aviso

    except requests.RequestException:
        return None, "Nao foi possivel conectar ao Pluto TV. Tente novamente mais tarde."

    except (ValueError, KeyError, TypeError):
        return None, "O Pluto TV retornou uma resposta inesperada."


# ==========================================
# PAGINA INICIAL
# ==========================================

@app.route("/")
def home():
    return render_template("index.html")


# ==========================================
# CADASTRO DE USUARIOS
# ==========================================

@app.route("/cadastro", methods=["GET", "POST"])
def cadastro():

    if request.method == "POST":

        dados, erro = validar_cadastro(
            request.form.get("username", ""),
            request.form.get("email", ""),
            request.form.get("senha", "")
        )

        if erro:
            flash(erro)
            return redirect(url_for("cadastro"))

        username, email = dados

        try:
            conexao = conectar_banco()
            cursor = conexao.cursor()

            cursor.execute("""
                SELECT id
                FROM usuarios
                WHERE nome_usuario = ? COLLATE NOCASE OR email = ? COLLATE NOCASE
            """, (username, email))

            usuario_existente = cursor.fetchone()

            if usuario_existente is not None:
                flash("Esse nome de usuario ou email ja esta cadastrado.")
                return redirect(url_for("cadastro"))

            hash_senha = generate_password_hash(request.form.get("senha", ""))

            cursor.execute("""
                INSERT INTO usuarios (nome_usuario, email, senha_hash)
                VALUES (?, ?, ?)
            """, (username, email, hash_senha))

            conexao.commit()
            flash("Cadastro realizado com sucesso!")
            return redirect(url_for("login"))

        except sqlite3.OperationalError:
            flash("O banco de dados esta indisponivel ou sem permissao.")
            return redirect(url_for("cadastro"))
        except sqlite3.DatabaseError:
            flash("Nao foi possivel acessar o banco de dados. Verifique a instalacao.")
            return redirect(url_for("cadastro"))
        except sqlite3.IntegrityError:
            if 'conexao' in locals():
                conexao.rollback()
            flash("Nao foi possivel realizar o cadastro. Verifique os dados.")
            return redirect(url_for("cadastro"))
        finally:
            if 'conexao' in locals():
                conexao.close()

    return render_template("cadastro.html")


# ==========================================
# LOGIN DE USUARIOS
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        senha = request.form.get("senha", "")

        if not username or not senha:
            flash("Informe usuario e senha.")
            return redirect(url_for("login"))

        try:
            conexao = conectar_banco()
            cursor = conexao.cursor()
            cursor.execute("""
                SELECT id, nome_usuario, senha_hash
                FROM usuarios
                WHERE nome_usuario = ? COLLATE NOCASE
            """, (username,))
            usuario = cursor.fetchone()

            if usuario is None or not check_password_hash(usuario[2], senha):
                flash("Usuario ou senha invalidos.")
                return redirect(url_for("login"))

            session.clear()
            session["username"] = usuario[1]
            session["usuario_id"] = usuario[0]
            session["csrf_token"] = secrets.token_hex(32)
            flash("Login realizado com sucesso!")
            return redirect(url_for("home"))
        except sqlite3.OperationalError:
            flash("O banco de dados esta indisponivel ou sem permissao.")
            return redirect(url_for("login"))
        except sqlite3.DatabaseError:
            flash("Nao foi possivel acessar o banco de dados.")
            return redirect(url_for("login"))
        finally:
            if 'conexao' in locals():
                conexao.close()

    return render_template("login.html")


# ==========================================
# LOGOUT
# ==========================================

@app.route("/logout", methods=["POST"])
def logout():

    session.pop("username", None)
    session.pop("usuario_id", None)
    session.pop("resultados_pluto", None)

    flash("Voce saiu da sua conta.")

    return redirect(url_for("home"))


# ==========================================
# PESQUISA DE FILMES E SERIES
# ==========================================

@app.route("/pesquisar", methods=["GET", "POST"])
def pesquisar():

    if not usuario_logado():
        flash("Voce precisa fazer login primeiro.")
        return redirect(url_for("login"))

    if request.method == "POST":

        conteudo, erro = validar_texto_pesquisa(request.form.get("conteudo", ""))
        if erro:
            flash(erro)
            return redirect(url_for("home"))

        usuario_id = session["usuario_id"]

        try:
            conexao = conectar_banco()
            cursor = conexao.cursor()

            cursor.execute("""
                SELECT conteudo
                FROM historico
                WHERE usuario_id = ?
                ORDER BY id DESC
                LIMIT 1
            """, (usuario_id,))
            ultimo = cursor.fetchone()

            if not ultimo or normalizar(ultimo[0]) != normalizar(conteudo):
                cursor.execute("""
                    INSERT INTO historico (usuario_id, conteudo, data)
                    VALUES (?, ?, ?)
                """, (usuario_id, conteudo, datetime.now().strftime("%d/%m/%Y %H:%M")))
                conexao.commit()
        except sqlite3.OperationalError:
            flash("Nao foi possivel registrar a pesquisa no banco de dados.")
            return redirect(url_for("home"))
        finally:
            if 'conexao' in locals():
                conexao.close()

        # Pesquisa filmes e series no catalogo

        resultados, erro = buscar_conteudos_pluto(conteudo)

        if erro:
            flash(erro)
            return redirect(url_for("home"))

        # Se houver apenas um resultado, abre diretamente

        if len(resultados) == 1:
            return redirect(resultados[0]["url"])

        # Guarda as opcoes na sessao para a escolha do usuario

        session["resultados_pluto"] = resultados

        return render_template(
            "resultados_pluto.html",
            pesquisa=conteudo,
            resultados=resultados
        )

    return redirect(url_for("home"))


# ==========================================
# SELECAO DO CONTEUDO ENCONTRADO
# ==========================================

@app.route("/selecionar_conteudo", methods=["POST"])
def selecionar_conteudo():

    if not usuario_logado():
        flash("Voce precisa fazer login primeiro.")
        return redirect(url_for("login"))

    resultados = session.get("resultados_pluto", [])

    indice = request.form.get("indice", "")

    try:
        indice = int(indice)

    except ValueError:
        flash("Selecao invalida.")
        return redirect(url_for("home"))

    if indice < 0 or indice >= len(resultados):
        flash("O conteudo selecionado nao esta disponivel.")
        return redirect(url_for("home"))

    url_conteudo = resultados[indice].get("url")

    if not url_conteudo:
        flash("Nao foi possivel abrir esse conteudo.")
        return redirect(url_for("home"))

    # Limpa as opcoes armazenadas

    session.pop("resultados_pluto", None)

    return redirect(url_conteudo)


# ==========================================
# HISTORICO DE PESQUISAS
# ==========================================

@app.route("/historico")
def historico():

    if not usuario_logado():
        flash("Voce precisa fazer login.")
        return redirect(url_for("login"))

    username = session["username"]
    usuario_id = session["usuario_id"]

    conexao = conectar_banco()
    cursor = conexao.cursor()

    try:
        cursor.execute("""
            SELECT conteudo, data
            FROM historico
            WHERE usuario_id = ?
            ORDER BY id DESC
        """, (usuario_id,))

        resultados = cursor.fetchall()

        registros = [
            {
                "conteudo": linha[0],
                "data": linha[1]
            }
            for linha in resultados
        ]

        cursor.execute("""
            SELECT conteudo, nota
            FROM avaliacoes
            WHERE usuario_id = ?
        """, (usuario_id,))

        resultados_avaliacoes = cursor.fetchall()

        avaliacoes = {
            linha[0]: linha[1]
            for linha in resultados_avaliacoes
        }

    finally:
        conexao.close()

    return render_template(
        "historico.html",
        username=username,
        registros=registros,
        avaliacoes=avaliacoes
    )


# ==========================================
# AVALIACAO DE FILMES E SERIES
# ==========================================

@app.route("/avaliar", methods=["POST"])
def avaliar():

    if not usuario_logado():
        flash("Voce precisa fazer login.")
        return redirect(url_for("login"))

    usuario_id = session["usuario_id"]

    conteudo = request.form.get("conteudo", "").strip()
    nota = request.form.get("nota", "").strip()

    if not conteudo or not nota:
        flash("Informe o conteudo e a nota.")
        return redirect(url_for("historico"))

    try:
        nota = int(nota)

    except ValueError:
        flash("A nota precisa ser um numero.")
        return redirect(url_for("historico"))

    if nota < 1 or nota > 5:
        flash("A nota deve ser entre 1 e 5.")
        return redirect(url_for("historico"))

    conexao = conectar_banco()
    cursor = conexao.cursor()

    try:
        cursor.execute("""
            SELECT id
            FROM historico
            WHERE usuario_id = ? AND conteudo = ?
            LIMIT 1
        """, (usuario_id, conteudo))

        registro = cursor.fetchone()

        if registro is None:
            flash("Voce precisa pesquisar esse conteudo antes de avalia-lo.")
            return redirect(url_for("historico"))

        cursor.execute("""
            INSERT INTO avaliacoes (
                usuario_id,
                conteudo,
                nota
            )
            VALUES (?, ?, ?)

            ON CONFLICT(usuario_id, conteudo)
            DO UPDATE SET nota = excluded.nota
        """, (usuario_id, conteudo, nota))

        conexao.commit()

        flash("Avaliacao registrada com sucesso!")
        return redirect(url_for("historico"))

    finally:
        conexao.close()


# ==========================================
# PAGINA DE PESQUISA DE USUARIOS
# ==========================================

@app.route("/buscar_usuarios")
def pagina_buscar_usuarios():

    if not usuario_logado():
        flash("Voce precisa fazer login primeiro.")
        return redirect(url_for("login"))

    return render_template("buscar_usuarios.html")


# ==========================================
# PROCESSAMENTO DA PESQUISA DE USUARIOS
# ==========================================

@app.route("/buscar_usuario", methods=["POST"])
def buscar_usuario():

    if not usuario_logado():
        flash("Voce precisa fazer login primeiro.")
        return redirect(url_for("login"))

    username = request.form.get("username", "").strip()
    if not 3 <= len(username) <= 50:
        flash("Digite um nome de usuario valido com ate 50 caracteres.")
        return redirect(url_for("pagina_buscar_usuarios"))

    conexao = conectar_banco()
    cursor = conexao.cursor()

    try:
        cursor.execute("""
            SELECT id
            FROM usuarios
            WHERE nome_usuario = ?
        """, (username,))

        usuario = cursor.fetchone()

    finally:
        conexao.close()

    if usuario is None:
        flash("Usuario nao encontrado.")
        return redirect(url_for("pagina_buscar_usuarios"))

    return redirect(url_for("perfil", username=username))


# ==========================================
# PERFIL PUBLICO
# ==========================================

@app.route("/perfil/<username>")
def perfil(username):

    conexao = conectar_banco()
    cursor = conexao.cursor()

    try:
        cursor.execute("""
            SELECT id
            FROM usuarios
            WHERE nome_usuario = ?
        """, (username,))

        usuario = cursor.fetchone()

        if usuario is None:
            return "Usuario nao encontrado.", 404

        usuario_id = usuario[0]

        cursor.execute("""
            SELECT conteudo, data
            FROM historico
            WHERE usuario_id = ?
            ORDER BY id DESC
        """, (usuario_id,))

        resultados = cursor.fetchall()

        registros = [
            {
                "conteudo": linha[0],
                "data": linha[1]
            }
            for linha in resultados
        ]

        cursor.execute("""
            SELECT conteudo, nota
            FROM avaliacoes
            WHERE usuario_id = ?
        """, (usuario_id,))

        resultados_avaliacoes = cursor.fetchall()

        avaliacoes = {
            linha[0]: linha[1]
            for linha in resultados_avaliacoes
        }

    finally:
        conexao.close()

    return render_template(
        "perfil.html",
        username=username,
        registros=registros,
        avaliacoes=avaliacoes
    )


# ==========================================
# INICIALIZACAO DO SISTEMA
# ==========================================

criar_tabelas()


def validar_cadastro(username, email, senha):
    username = username.strip()
    email = email.strip().lower()
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,50}", username):
        return None, "O nome de usuario deve ter 3 a 50 caracteres e usar apenas letras, numeros, ponto, underline ou hifen."
    if len(email) > 100 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        return None, "Informe um e-mail valido com no maximo 100 caracteres."
    if not 8 <= len(senha) <= 128:
        return None, "A senha deve ter entre 8 e 128 caracteres."
    return (username, email), None


def validar_texto_pesquisa(texto):
    texto = " ".join(texto.split()).strip()
    if not texto:
        return None, "Digite o nome de um filme ou serie."
    if len(texto) > 120:
        return None, "A pesquisa deve ter no maximo 120 caracteres."
    return texto, None


if __name__ == "__main__":

    criar_tabelas()

    print("\nROTAS REGISTRADAS:")
    print(app.url_map)

    app.run(
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true",
        use_reloader=False
    )
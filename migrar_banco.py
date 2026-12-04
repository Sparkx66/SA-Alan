import os
import shutil
import sqlite3
from datetime import datetime
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CAMINHO_BANCO = os.getenv("DATABASE_PATH", os.path.join(BASE_DIR, "banco_de_dados", "streaming.db"))


def migrar_banco():
    if not os.path.exists(CAMINHO_BANCO):
        raise FileNotFoundError("Banco inexistente. Execute a aplicação antes da migração.")

    pasta = os.path.dirname(CAMINHO_BANCO)
    os.makedirs(pasta, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = os.path.join(pasta, f"streaming_backup_{timestamp}.db")
    shutil.copy2(CAMINHO_BANCO, backup)

    conexao = sqlite3.connect(CAMINHO_BANCO)
    try:
        conexao.execute("PRAGMA foreign_keys = OFF")
        tabelas = {linha[0] for linha in conexao.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "usuarios" not in tabelas:
            raise RuntimeError("Tabela usuarios não existe no banco informado.")

        colunas = {linha[1] for linha in conexao.execute("PRAGMA table_info(usuarios)")}
        obrigatorias = {"id", "nome", "email", "senha", "plano"}
        faltantes = obrigatorias - colunas
        if faltantes:
            raise RuntimeError(f"Colunas antigas ausentes: {', '.join(sorted(faltantes))}")

        avaliacoes = conexao.execute("SELECT id, usuario_id, conteudo, nota FROM avaliacoes").fetchall() if "avaliacoes" in tabelas else []
        usuarios = conexao.execute("SELECT id, nome, email, senha, plano FROM usuarios ORDER BY id").fetchall()

        conexao.execute("BEGIN")
        conexao.execute("DROP TABLE IF EXISTS historico")
        conexao.execute("DROP TABLE IF EXISTS avaliacoes")
        conexao.execute("DROP TABLE IF EXISTS usuarios")

        conexao.executescript("""
        CREATE TABLE usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome_usuario VARCHAR(50) NOT NULL UNIQUE,
            email VARCHAR(100) NOT NULL UNIQUE,
            senha_hash TEXT NOT NULL,
            plano TEXT NOT NULL DEFAULT 'Básico'
        );
        CREATE TABLE historico (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER NOT NULL,
            conteudo TEXT NOT NOT NULL,
            data TEXT NOT NULL,
            FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
        );
        CREATE TABLE avaliacoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER NOT NULL,
            conteudo TEXT NOT NULL,
            nota INTEGER NOT NULL CHECK (nota BETWEEN 1 AND 5),
            FOREIGN KEY (usuario_id) REFERENCES usuarios(id),
            UNIQUE (usuario_id, conteudo)
        );
        """.replace("conteudo TEXT NOT NOT NULL", "conteudo TEXT NOT NULL"))

        nomes = set()
        for usuario_id, nome, email, senha, plano in usuarios:
            novo_nome = str(nome).strip()
            if novo_nome in nomes:
                novo_nome = f"{novo_nome}{usuario_id}"
            nomes.add(novo_nome)
            conexao.execute("""
                INSERT INTO usuarios (id, nome_usuario, email, senha_hash, plano)
                VALUES (?, ?, ?, ?, ?)
            """, (usuario_id, novo_nome[:50], str(email).strip().lower(), generate_password_hash(str(senha)), plano or "Básico"))

        conexao.executemany("INSERT INTO avaliacoes (id, usuario_id, conteudo, nota) VALUES (?, ?, ?, ?)", avaliacoes)
        conexao.commit()
        conexao.execute("PRAGMA foreign_keys = ON")

        usuarios_finais = conexao.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
        avaliacoes_finais = conexao.execute("SELECT COUNT(*) FROM avaliacoes").fetchone()[0]
        print(f"Migração concluída. Usuários preservados: {usuarios_finais}; avaliações preservadas: {avaliacoes_finais}. Backup: {backup}")
    except Exception:
        conexao.rollback()
        raise
    finally:
        conexao.close()


if __name__ == "__main__":
    migrar_banco()

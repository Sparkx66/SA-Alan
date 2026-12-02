
import os
import sqlite3
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CAMINHO_BANCO = os.path.join(
    BASE_DIR, "banco_de_dados", "streaming.db"
)


def migrar_banco():
    conexao = sqlite3.connect(CAMINHO_BANCO)

    try:
        cursor = conexao.cursor()
        cursor.execute("PRAGMA foreign_keys = OFF")

        # Ler os usuarios antigos
        usuarios = cursor.execute("""
            SELECT id, nome, email, senha, plano
            FROM usuarios
            ORDER BY id
        """).fetchall()

        # Guardar as avaliacoes existentes
        avaliacoes = cursor.execute("""
            SELECT id, usuario_id, conteudo, nota
            FROM avaliacoes
        """).fetchall()

        # Remover as tabelas antigas
        cursor.execute("DROP TABLE IF EXISTS historico")
        cursor.execute("DROP TABLE IF EXISTS avaliacoes")
        cursor.execute("DROP TABLE usuarios")

        # Criar a tabela de usuarios atualizada
        cursor.execute("""
            CREATE TABLE usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome_usuario VARCHAR(50) NOT NULL UNIQUE,
                email VARCHAR(100) NOT NULL UNIQUE,
                senha_hash TEXT NOT NULL,
                plano TEXT NOT NULL DEFAULT 'Básico'
            )
        """)

        nomes_utilizados = set()

        # Inserir usuarios com nomes unicos e senhas protegidas
        for usuario in usuarios:
            usuario_id, nome, email, senha, plano = usuario

            nome_usuario = nome

            if nome_usuario in nomes_utilizados:
                nome_usuario = f"{nome}{usuario_id}"

            nomes_utilizados.add(nome_usuario)

            cursor.execute("""
                INSERT INTO usuarios (
                    id, nome_usuario, email, senha_hash, plano
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                usuario_id,
                nome_usuario,
                email,
                generate_password_hash(senha),
                plano
            ))

        # Criar historico no formato atual
        cursor.execute("""
            CREATE TABLE historico (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario_id INTEGER NOT NULL,
                conteudo TEXT NOT NULL,
                data TEXT NOT NULL,
                FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
            )
        """)

        # Criar avaliacoes no formato atual
        cursor.execute("""
            CREATE TABLE avaliacoes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario_id INTEGER NOT NULL,
                conteudo TEXT NOT NULL,
                nota INTEGER NOT NULL CHECK (nota BETWEEN 1 AND 5),
                FOREIGN KEY (usuario_id) REFERENCES usuarios(id),
                UNIQUE (usuario_id, conteudo)
            )
        """)

        # Restaurar avaliacoes existentes
        cursor.executemany("""
            INSERT INTO avaliacoes (
                id, usuario_id, conteudo, nota
            )
            VALUES (?, ?, ?, ?)
        """, avaliacoes)

        conexao.commit()
        cursor.execute("PRAGMA foreign_keys = ON")

        print("Migracao concluida com sucesso!")

    except Exception:
        conexao.rollback()
        raise

    finally:
        conexao.close()


if __name__ == "__main__":
    migrar_banco()

# Nexity — Plataforma de Streaming

Aplicação web desenvolvida em Flask para cadastro, login, pesquisa no catálogo da Pluto TV, histórico e avaliações.

## Requisitos

- Python 3.10 ou superior
- Dependências: `pip install -r requirements.txt`

## Configuração

Crie um arquivo `.env` na raiz do projeto:

```env
FLASK_SECRET_KEY=uma_chave_aleatoria_longa
DATABASE_PATH=caminho/opcional/streaming.db
SESSION_COOKIE_SECURE=false
FLASK_DEBUG=false
```

Gere uma chave segura com:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Em HTTPS, configure `SESSION_COOKIE_SECURE=true`.

## Executar

```bash
cd codigo
python app.py
```

A aplicação estará disponível em `http://127.0.0.1:5000`.

Para execução WSGI:

```bash
gunicorn --chdir codigo app:app
```

As tabelas são criadas automaticamente em todos os modos de inicialização.

## Testes

```bash
pytest -q
```

Os testes permanentes usam banco SQLite temporário e respostas simuladas da API. Os testes externos `tests/teste_pluto.py` e `tests/teste_series_pluto.py` precisam de internet e são executados diretamente:

```bash
python tests/teste_pluto.py
python tests/teste_series_pluto.py
```

## Estrutura

- `codigo/app.py`: aplicação Flask, banco e integração
- `interface/`: templates HTML
- `static/`: folhas de estilo
- `banco_de_dados/`: SQL de estrutura e comandos CRUD
- `tests/`: testes permanentes e consultas externas
- `migrar_banco.py`: migração segura para o novo formato do banco
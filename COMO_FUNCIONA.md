# Nexity — Como o sistema funciona passo a passo

## 1. Visão geral

O Nexity é uma aplicação web de streaming criada em Python com Flask. O projeto permite:

- cadastrar usuários;
- fazer login e logout;
- pesquisar filmes e séries no catálogo da Pluto TV;
- escolher um conteúdo quando existem vários resultados;
- abrir o conteúdo no site da Pluto TV;
- registrar as pesquisas em um histórico;
- avaliar cada conteúdo pesquisado de 1 a 5 estrelas;
- buscar outros usuários;
- visualizar o perfil e as atividades públicas de cada usuário.

O projeto utiliza HTML e CSS para a interface, Flask para o servidor e as rotas, SQLite para armazenar os dados e a API da Pluto TV para consultar filmes e séries.

## 2. Estrutura das principais partes

- `codigo/app.py`: servidor Flask, banco de dados, rotas e integração com a Pluto TV.
- `interface/`: páginas HTML renderizadas pelo Flask.
- `static/`: arquivos CSS usados pelas páginas.
- `banco_de_dados/estrutura.sql`: exemplo da tabela SQL de usuários.
- `banco_de_dados/streaming.db`: banco SQLite criado automaticamente pelo sistema.
- `requirements.txt`: bibliotecas necessárias ao projeto.
- `tests/teste_pluto.py`: teste externo de consulta de filmes na API da Pluto TV (requer internet).
- `tests/teste_series_pluto.py`: teste externo de séries e temporadas da Pluto TV (requer internet).
- `tests/test_app.py`: suite permanente com banco SQLite temporário e API simulada.

Execute os testes permanentes com `pytest -q`. Execute os testes externos somente com conexão à internet.

## 3. Tecnologias utilizadas

### Python e Flask

Python executa a lógica da aplicação. Flask cria o servidor web, recebe requisições HTTP, processa dados e renderiza páginas HTML.

### SQLite

SQLite é o banco de dados local usado pelo sistema. As tabelas são criadas pelo arquivo `codigo/app.py` quando o programa é iniciado.

### HTML e Jinja

Os arquivos da pasta `interface/` são templates HTML. O Jinja permite que o Flask insira dados e informações da sessão dentro das páginas.

### CSS

Os arquivos da pasta `static/` definem a aparência das páginas.

### Requests

A biblioteca `requests` envia requisições à API da Pluto TV e recebe o catálogo em formato JSON.

### Werkzeug

A biblioteca Werkzeug gera hashes das senhas e verifica se uma senha digitada corresponde ao hash armazenado.

## 4. Como iniciar o sistema

### Passo 1 — Instalar o Python

É necessário ter o Python instalado no computador.

### Passo 2 — Instalar as dependências

Dentro da pasta do projeto, execute:

```bash
pip install -r requirements.txt
```

Isso instala Flask, requests e as demais bibliotecas listadas no projeto.

### Passo 3 — Executar a aplicação

Entre na pasta `codigo` e execute:

```bash
cd codigo
python app.py
```

### Passo 4 — Abrir no navegador

Quando o servidor iniciar, acesse:

```text
http://127.0.0.1:5000
```

A configuração `debug=True` permite visualizar erros diretamente durante o desenvolvimento. A variável `FLASK_DEBUG=true` pode habilitar detalhes adicionais apenas em desenvolvimento local. Em produção, mantenha o valor como `false`.

## 5. Inicialização da aplicação

Ao executar `app.py`, o programa realiza estes passos:

1. calcula o caminho da pasta principal do projeto;
2. define o arquivo `banco_de_dados/streaming.db`;
3. cria uma conexão com o SQLite;
4. cria as tabelas necessárias, caso ainda não existam;
5. configura as páginas HTML em `interface/`;
6. configura os arquivos CSS em `static/`;
7. registra todas as rotas;
8. inicia o servidor Flask.

## 6. Estrutura do banco de dados

O sistema trabalha com três tabelas principais.

### Tabela `usuarios`

Armazena os dados das contas:

- `id`: identificador automático;
- `nome_usuario`: nome único usado para entrar e ser encontrado;
- `email`: e-mail único do usuário;
- `senha_hash`: senha protegida por hash criptográfico.

A senha original não é armazenada no banco.

### Tabela `historico`

Armazena cada pesquisa realizada:

- `id`: identificador automático;
- `usuario_id`: usuário que fez a pesquisa;
- `conteudo`: nome do filme ou série pesquisado;
- `data`: data e hora da pesquisa.

O campo `usuario_id` é ligado ao usuário correspondente na tabela `usuarios`.

### Tabela `avaliacoes`

Armazena as avaliações dos usuários:

- `id`: identificador automático;
- `usuario_id`: usuário que fez a avaliação;
- `conteudo`: nome do filme ou série avaliado;
- `nota`: número entre 1 e 5.

Cada combinação de usuário e conteúdo pode possuir somente uma avaliação, que pode ser atualizada.

## 7. Funcionamento do cadastro

O cadastro começa quando o usuário acessa `/cadastro`.

1. A página envia o nome de usuário, o e-mail e a senha.
2. O Flask recebe os dados pelo método `POST`.
3. O sistema verifica se todos os campos foram preenchidos.
4. Consulta o banco para verificar se o nome de usuário ou e-mail já existe.
5. Se o usuário já estiver cadastrado, exibe uma mensagem de erro.
6. Caso contrário, a senha é transformada em hash.
7. O nome, o e-mail e o hash da senha são inseridos na tabela `usuarios`.
8. O usuário é redirecionado para a página de login.

## 8. Funcionamento do login

O login começa em `/login`.

1. O usuário informa o nome de usuário e a senha.
2. O Flask consulta o usuário no banco.
3. Se o usuário não existir, é exibida uma mensagem.
4. Se existir, o sistema compara a senha digitada com o hash armazenado.
5. Quando a senha está correta, são criados dados na sessão:
   - `username`: nome do usuário;
   - `usuario_id`: identificador usado nas consultas futuras.
6. O usuário é levado de volta à página inicial.

A sessão permite que o servidor saiba qual usuário está autenticado durante a navegação.

## 9. Funcionamento do logout

Quando o usuário acessa `/logout`:

1. seu nome é removido da sessão;
2. seu identificador é removido;
3. os resultados temporários da pesquisa são apagados;
4. uma mensagem informa que a sessão foi encerrada;
5. o usuário é redirecionado para a página inicial.

## 10. Como ocorre uma pesquisa de conteúdo

A pesquisa é iniciada pelo formulário da página inicial.

### Passo 1 — Solicitação

O usuário digita o nome de um filme ou série e envia o formulário para `/pesquisar`.

### Passo 2 — Verificação de login

A rota verifica se existe um usuário conectado na sessão. Sem login, o usuário é enviado para a página de acesso.

### Passo 3 — Registro no histórico

Antes da consulta externa, o sistema registra no banco:

- o identificador do usuário;
- o texto pesquisado;
- a data e hora.

### Passo 4 — Inicialização da sessão na Pluto TV

A função `buscar_conteudos_pluto()` envia uma requisição para:

```text
https://boot.pluto.tv/v4/start
```

O sistema cria parâmetros de dispositivo e recebe um `sessionToken`.

### Passo 5 — Consulta ao catálogo

Com o token, o sistema consulta:

```text
https://api.pluto.tv/v3/vod/categories
```

A resposta contém o catálogo da Pluto TV em formato JSON.

### Passo 6 — Extração dos conteúdos

A função `encontrar_conteudos()` percorre os dados retornados pela API e separa os itens que sejam filmes ou séries.

Os dados relevantes são convertidos para:

- `id`;
- `nome`;
- `tipo`;
- `url`.

### Passo 7 — Normalização da pesquisa

A função `normalizar()` remove acentos, espaços extras e diferenças entre letras maiúsculas e minúsculas. Isso permite encontrar, por exemplo, uma palavra com ou sem acento.

### Passo 8 — Escolha do resultado

O comportamento depende da quantidade de respostas:

- nenhuma correspondência: exibe mensagem de erro;
- um resultado: abre diretamente o conteúdo no Pluto TV;
- vários resultados: mostra uma página para o usuário escolher.

A página de resultados guarda temporariamente as opções na sessão.

### Passo 9 — Seleção do conteúdo

A página envia o índice da opção escolhida para `/selecionar_conteudo`. O sistema verifica se o índice é válido e redireciona o navegador para a URL da Pluto TV correspondente.

## 11. Histórico de pesquisas

A rota `/historico` é acessada pelo usuário conectado.

O sistema:

1. obtém o identificador da sessão;
2. consulta todas as pesquisas desse usuário;
3. consulta as avaliações dele;
4. organiza os dados em listas e dicionários;
5. envia as informações para `historico.html`.

As pesquisas são exibidas da mais recente para a mais antiga.

## 12. Avaliação de conteúdos

A avaliação é feita a partir do histórico.

1. O usuário escolhe uma nota de 1 a 5.
2. O formulário envia o nome do conteúdo e a nota para `/avaliar`.
3. O sistema verifica se o usuário está conectado.
4. Confirma se o conteúdo pesquisado existe no histórico desse usuário.
5. Verifica se a nota está entre 1 e 5.
6. Insere ou atualiza a avaliação na tabela `avaliacoes`.
7. Retorna à página de histórico.

Uma avaliação já registrada é exibida no histórico e não recebe um novo formulário, evitando avaliações duplicadas para o mesmo conteúdo.

## 13. Busca de usuários

A página `/buscar_usuarios` permite procurar outra conta pelo nome.

Ao enviar o nome:

1. `/buscar_usuario` verifica se o usuário está conectado;
2. consulta a tabela `usuarios`;
3. se não encontrar, exibe uma mensagem;
4. se encontrar, redireciona para `/perfil/<username>`.

## 14. Perfil público

A página `/perfil/<username>` consulta o usuário pelo nome e exibe:

- nome do perfil;
- histórico de pesquisas desse usuário;
- avaliações registradas;
- indicação de conteúdos sem avaliação.

Qualquer pessoa pode abrir o perfil por nome, mas as pesquisas dependem da tabela `historico` e não da sessão da pessoa que está visitando.

## 15. Fluxo completo do usuário

```text
Início
  ├── Usuário não conectado
  │     ├── Cadastro
  │     └── Login
  │
  └── Usuário conectado
        ├── Pesquisar conteúdo
        │     ├── Uma correspondência → Pluto TV
        │     └── Várias correspondências → Selecionar conteúdo → Pluto TV
        ├── Ver histórico
        │     └── Avaliar conteúdo
        ├── Buscar usuário
        │     └── Abrir perfil público
        └── Logout
```

## 16. Rotas principais

| Rota | Função |
|---|---|
| `/` | Página inicial |
| `/cadastro` | Cadastro de conta |
| `/login` | Entrada na conta |
| `/logout` | Encerramento da sessão |
| `/pesquisar` | Busca no catálogo da Pluto TV |
| `/selecionar_conteudo` | Seleção de um resultado |
| `/historico` | Histórico e avaliações do usuário |
| `/avaliar` | Registro ou atualização de nota |
| `/buscar_usuarios` | Página de busca de usuários |
| `/buscar_usuario` | Processamento da busca |
| `/perfil/<username>` | Perfil público |

## 17. Organização dos arquivos

```text
SA-Alan/
├── codigo/
│   ├── app.py
│   └── teste_series_pluto.py
├── interface/
│   ├── index.html
│   ├── cadastro.html
│   ├── login.html
│   ├── historico.html
│   ├── buscar_usuarios.html
│   ├── perfil.html
│   └── resultados_pluto.html
├── static/
│   └── arquivos CSS das páginas
├── banco_de_dados/
│   ├── estrutura.sql
│   ├── crud.sql
│   └── streaming.db
├── documentos/
│   └── SA_INTEGRAL.md
├── requirements.txt
├── teste_pluto.py
└── COMO_FUNCIONA.md
```

## 18. Tratamento de erros

O sistema possui verificações para:

- campos vazios;
- usuário ou e-mail já cadastrados;
- usuário não encontrado;
- senha incorreta;
- falta de login;
- nome não informado na pesquisa;
- falta de conexão com a Pluto TV;
- resposta inesperada da API;
- índice de conteúdo inválido;
- nota fora do intervalo de 1 a 5;
- avaliação sem uma pesquisa anterior;
- perfil inexistente.

## 19. Pontos importantes de segurança

- a senha é armazenada como hash e não como texto simples;
- consultas ao banco usam parâmetros `?`, reduzindo risco de SQL injection;
- rotas de usuário verificam se existe login;
- as chaves estrangeiras são ativadas ao conectar ao SQLite;
- dados sensíveis reais não devem ser usados durante o desenvolvimento;
- a chave secreta do Flask e as informações privadas devem ser configuradas de forma segura em um ambiente de produção.

## 20. Resumo final

O Nexity é um sistema completo de consulta e avaliação de filmes e séries. O usuário cria uma conta, entra no sistema, pesquisa títulos no catálogo da Pluto TV, seleciona o conteúdo desejado e mantém um histórico de pesquisas e avaliações.

O Flask coordena todas as requisições, o SQLite guarda contas, histórico e notas, os templates HTML mostram as páginas e a API da Pluto TV fornece os resultados disponíveis no streaming.

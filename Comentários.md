# Devolutiva formativa — B4 da SA

**Estudante:** Alan  
**Turma:** Rio Negrinho — Tarde  
**Unidade Curricular:** Programação de Aplicativos  
**Projeto:** Streaming de vídeo e busca de conteúdos  
**Atividade:** Banco de dados e operações CRUD  
**Referência da revisão:** 02/12/2026  
**Arquivo analisado:** `codigo/app.py`

## O que você já conseguiu desenvolver

Alan, o banco de dados do seu streaming não serve apenas para autenticar usuários. Ele também registra o histórico de conteúdos e as avaliações realizadas.

Essa implementação permite que o usuário continue utilizando suas informações mesmo depois de encerrar uma sessão.

Pontos positivos identificados:

- Criação de tabelas para usuários, histórico e avaliações.
- Integração do SQLite com as rotas Flask.
- Utilização de hash para armazenamento das senhas.
- Registro de pesquisas no histórico.
- Utilização de consultas parametrizadas.
- Tratamento de falhas de integridade durante o cadastro.
- Utilização de `ON CONFLICT ... DO UPDATE` para atualizar avaliações sem duplicar registros.

## Comparação com a devolutiva anterior

### 1. Persistência das informações — ATENDIDO

As informações dos usuários são armazenadas em um banco relacional integrado à aplicação.

### 2. Segurança das senhas — ATENDIDO NO CÓDIGO

A utilização de hash é uma prática adequada para proteger as credenciais.

### 3. Implementação completa do CRUD — PARCIALMENTE ATENDIDO

Existem operações de cadastro, consulta e atualização de avaliações.

Entretanto, não foi identificada uma operação de exclusão persistente no fluxo analisado.

## O que precisa ser corrigido

### 4. Permitir a exclusão de uma avaliação

Atualmente, o usuário pode alterar a avaliação atribuída a determinado conteúdo.

Seria interessante permitir que ele também pudesse retirar essa avaliação.

**Como melhorar:** criar uma rota que execute o DELETE utilizando o identificador do conteúdo e o identificador do usuário autenticado.

A operação não deve permitir que um usuário exclua a avaliação de outra pessoa.

### 5. Garantir a separação das informações dos usuários

Cada conta possui seu próprio histórico e suas próprias avaliações.

**Como melhorar:** revisar os filtros das consultas SQL e testar o sistema utilizando duas contas diferentes.

### 6. Tratar falhas na pesquisa externa

Caso o serviço responsável pela busca de conteúdos esteja indisponível, a aplicação não deve registrar informações incorretas no histórico.

Separe os erros de comunicação externa dos erros relacionados ao banco.

## Testes recomendados

| Teste | Resultado esperado |
|---|---|
| Cadastrar dois usuários fictícios | Cada usuário possui seu próprio registro |
| Pesquisar um conteúdo | A pesquisa aparece no histórico correto |
| Avaliar um conteúdo duas vezes | A avaliação anterior é atualizada |
| Excluir uma avaliação | Apenas a avaliação selecionada é removida |
| Reiniciar o servidor | Históricos e avaliações permanecem disponíveis |

## Prioridades para a próxima versão

- [ ] Completar o CRUD de avaliações.
- [ ] Conferir a separação dos dados entre usuários.
- [ ] Tratar falhas de comunicação externa.
- [ ] Documentar a criação do banco de dados.
- [ ] Demonstrar a persistência dos registros.

## Mensagem final

Alan, seu projeto utiliza o banco de dados para dar continuidade à experiência do usuário dentro da plataforma.

Na próxima etapa, concentre-se em compreender quais informações cada usuário pode consultar, modificar ou remover.

Esse controle será importante para transformar a aplicação em um sistema mais próximo de uma plataforma de streaming real.

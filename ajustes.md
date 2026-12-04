Ajustes e melhorias do Nexity

Resumo da avaliacao

A analise verificou o projeto descrito em COMO_FUNCIONA.md e os resultados estao animadores: cadastro, login, logout, pesquisa, historico, avaliacao, busca de usuarios e perfil publico estiveram presentes e funcionais.
Os testes locais completaram 25 de 25 casos. Tambem foram consultados com sucesso 2266 filmes, 795 series e as temporadas de Jersey Shore pela API real da Pluto TV. A busca pela aplicacao redirecionou corretamente para o titulo no Pluto TV.
Mesmo assim, existem pontos que merecem cuidado antes de publicar o sistema.

Seguranca e configuracao

1. Troque a chave secreta fixa por uma chave aleatoria carregada de uma variavel de ambiente. Hoje app.secret_key usa o valor fixo "chave_temporaria_123", conhecido por qualquer pessoa com acesso ao codigo.
2. Nao deixe debug=True ativado fora do ambiente local. Em producao, ele pode mostrar detalhes tecnicos e caminhos internos.
3. Configure SESSION_COOKIE_HTTPONLY, SESSION_COOKIE_SAMESITE e SESSION_COOKIE_SECURE conforme o tipo de conexao usada.
4. Proteja os formularios com token CSRF. As rotas de cadastro, login, pesquisa, avaliacao e selecao recebem dados sem essa verificacao.
5. Altere o logout de GET para POST, usando um botao ou formulario, para evitar encerramento involuntario da sessao.
6. Considere uma mensagem de login mais neutra. Hoje o sistema informa separadamente quando o usuario nao existe e quando a senha esta incorreta.

Banco de dados e inicializacao

7. Inicialize criar_tabelas() ao iniciar o aplicativo em qualquer forma de execucao, nao apenas ao rodar codigo/app.py diretamente. Isso evita falhas ao usar Gunicorn ou outro servidor WSGI.
8. Atualize banco_de_dados/estrutura.sql. O arquivo usa senha em vez de senha_hash e nao cria historico nem avaliacoes.
9. Complete banco_de_dados/crud.sql com os comandos de criar, consultar, atualizar e excluir dados das principais tabelas.
10. Revise migrar_banco.py em uma copia do banco. Antes da migracao, faca backup, valide as colunas antigas, use uma unica transacao e confira quantos usuarios e avaliacoes foram preservados.
11. Melhore as mensagens e o tratamento para banco bloqueado, banco inexistente, banco sem permissao ou banco corrompido.
12. Defina uma politica para pesquisas repetidas no historico. Hoje o mesmo titulo pode aparecer varias vezes.

Cadastro e validacoes

13. Valide no servidor tamanho de senha, tamanho do nome de usuario, caracteres permitidos, formato do e-mail e espacos extras. Os atributos HTML required nao protegem contra chamadas diretas.
14. Padronize nomes e e-mails antes de salvar. Isso evita cadastros como Ana e ana se comportando como contas diferentes.
15. Defina limites maximos para nome de usuario, e-mail, senha e texto pesquisado.

Avaliacoes e historico

16. Permita alterar uma avaliacao pela interface. O banco ja aceita atualizar a nota com ON CONFLICT, mas o formulario desaparece depois da primeira avaliacao.
17. Gere IDs HTML unicos no historico. Atualmente varios seletores usam id="nota" e varios rotulos usam for="nota".
18. Mostre a nota atualizada com mais destaque depois de avaliar um titulo.
19. Considere agrupar pesquisas iguais ou guardar uma identificacao clara de cada consulta para tornar o historico mais facil de ler.

Interface e acessibilidade

20. Preencha ou remova o h2 vazio encontrado em interface/index.html.
21. Troque a dependencia de placeholders por rotulos visuais, mensagens de ajuda e atributos autocomplete.
22. Adicione foco visivel, leitura adequada por teclado e textos associados aos campos.
23. Mova o CSS interno de interface/resultados_pluto.html para um arquivo separado em static/.
24. Padronize os links com url_for, em vez de escrever caminhos diretamente como /login e /historico.
25. Adicione uma mensagem de carregamento durante a pesquisa e bloqueie novos envios enquanto a API responde.
26. Inclua no resultado da busca o mesmo cabecalho usado nas outras paginas, com inicio, historico, perfil e sair.

API da Pluto TV

27. Teste timeout, resposta sem token, catalogo vazio, JSON inesperado, HTTP 500 e itens sem nome ou ID.
28. Adicione cache temporario do catalogo para reduzir o tempo e o numero de requisicoes.
29. Mostre uma mensagem clara quando o Pluto TV estiver indisponivel ou lento.
30. Informe se existem mais de 20 correspondencias e considere adicionar paginacao.
31. Confira a temporada disponivel antes de montar a URL de uma serie, pois nem todas devem abrir diretamente na temporada 1.

Organizacao e documentacao

32. Atualize README.md, pois ele ainda afirma que codigo, interface e banco foram entregues vazios.
33. Atualize COMO_FUNCIONA.md para apontar os testes em tests/teste_pluto.py e tests/teste_series_pluto.py.
34. Mova configuracoes importantes como chave secreta, debug e caminho do banco para um arquivo de configuracao ou variaveis de ambiente.
35. Mantenha __pycache__/ ignorado pelo Git e remova a pasta quando nao precisar dos arquivos gerados localmente.
36. Crie uma nova suite permanente com pytest ou unittest, usando banco temporario e respostas simuladas da API.
37. Documente os comandos para executar os testes e explique que os testes externos precisam de internet.

Testes realizados

A compilacao dos arquivos Python passou. Os 25 testes locais passaram em banco SQLite temporario, cobrindo cadastro, usuarios duplicados, senha incorreta, login, sessao, historico, perfis, notas validas e invalidas, indices e logout.
A API real retornou 2266 filmes e 795 series. A consulta de temporadas de Jersey Shore respondeu com HTTP 200. A pesquisa completa redirecionou para a URL oficial da serie no Pluto TV.

Ordem sugerida para as correcoes

1. Atualizar os arquivos SQL da estrutura e dos comandos.
2. Criar a chave secreta por variavel de ambiente.
3. Criar as tabelas em todos os modos de inicializacao.
4. Aplicar CSRF e logout por POST.
5. Configurar os cookies da sessao.
6. Desativar debug em producao.
7. Completar validacoes e limites dos dados.
8. Permitir atualizar avaliacoes pela interface.
9. Corrigir IDs, acessibilidade e cabecalho das paginas.
10. Criar testes permanentes e atualizar a documentacao.

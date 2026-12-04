-- Usuários
INSERT INTO usuarios (nome_usuario, email, senha_hash, plano)
VALUES ('usuario', 'usuario@example.com', 'hash_gerado_pelo_werkzeug', 'Básico');

SELECT id, nome_usuario, email, plano FROM usuarios;
SELECT id, nome_usuario, email, plano FROM usuarios WHERE nome_usuario = 'usuario';
UPDATE usuarios SET plano = 'Premium' WHERE nome_usuario = 'usuario';
DELETE FROM usuarios WHERE nome_usuario = 'usuario';

-- Histórico
INSERT INTO historico (usuario_id, conteudo, data)
VALUES (1, 'Exemplo de título', '04/12/2026 12:00');
SELECT id, usuario_id, conteudo, data FROM historico WHERE usuario_id = 1 ORDER BY id DESC;
UPDATE historico SET conteudo = 'Título atualizado' WHERE id = 1;
DELETE FROM historico WHERE id = 1;

-- Avaliações
INSERT INTO avaliacoes (usuario_id, conteudo, nota)
VALUES (1, 'Exemplo de título', 5)
ON CONFLICT(usuario_id, conteudo) DO UPDATE SET nota = excluded.nota;
SELECT usuario_id, conteudo, nota FROM avaliacoes WHERE usuario_id = 1;
UPDATE avaliacoes SET nota = 4 WHERE usuario_id = 1 AND conteudo = 'Exemplo de título';
DELETE FROM avaliacoes WHERE usuario_id = 1 AND conteudo = 'Exemplo de título';

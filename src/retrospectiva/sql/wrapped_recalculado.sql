-- O "Wrapped" recalculado: top 5 artistas (por tempo) e top 5 músicas (por escutas) da janela
-- do Wrapped de cada ano (1º/jan até o fim configurado, padrão 15/nov).
SELECT ano, tipo, posicao, nome, artista, escutas, minutos
FROM wrapped_ranking
WHERE posicao <= 5
ORDER BY ano, tipo, posicao;

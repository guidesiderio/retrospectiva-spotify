-- Os 50 artistas mais ouvidos (em tempo) de cada ano, com horas em duas casas.
-- Serve ao "Dois tempos" do site, que soma anos para comparar períodos: com 50 por ano, um
-- artista de fora da lista de algum ano perde no máximo o tempo do 51º daquele ano.
SELECT
    ano,
    row_number() OVER (PARTITION BY ano ORDER BY sum(ms_played) DESC, count(*) DESC, artista)
        AS posicao,
    artista,
    count(*) AS escutas,
    round(sum(ms_played) / 3600000.0, 2) AS horas
FROM escutas
GROUP BY ano, artista
QUALIFY posicao <= 50
ORDER BY ano, posicao;

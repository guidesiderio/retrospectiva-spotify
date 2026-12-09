-- Os 10 artistas mais ouvidos (em tempo) de cada ano.
SELECT
    ano,
    row_number() OVER (PARTITION BY ano ORDER BY sum(ms_played) DESC, count(*) DESC, artista)
        AS posicao,
    artista,
    count(*) AS escutas,
    round(sum(ms_played) / 3600000.0, 1) AS horas
FROM escutas
GROUP BY ano, artista
QUALIFY posicao <= 10
ORDER BY ano, posicao;

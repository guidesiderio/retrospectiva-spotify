-- Os 15 gêneros da vida inteira, com o artista que mais pesou em cada um.
WITH base AS (
    SELECT m.artista, m.ano, g.genero, m.ms_played
    FROM musicas m
    JOIN generos_artista g ON g.artista = m.artista
),
por_artista AS (
    SELECT
        genero,
        artista,
        sum(ms_played) AS ms,
        row_number() OVER (PARTITION BY genero ORDER BY sum(ms_played) DESC, artista) AS ordem
    FROM base
    GROUP BY genero, artista
)
SELECT
    row_number() OVER (ORDER BY sum(b.ms_played) DESC, b.genero) AS posicao,
    b.genero,
    round(sum(b.ms_played) / 3600000.0, 1) AS horas,
    round(sum(b.ms_played) / sum(sum(b.ms_played)) OVER (), 3) AS participacao,
    count(DISTINCT b.artista) AS artistas,
    any_value(p.artista) AS artista_principal,
    min(b.ano) AS primeiro_ano,
    max(b.ano) AS ultimo_ano
FROM base b
JOIN por_artista p ON p.genero = b.genero AND p.ordem = 1
GROUP BY b.genero
QUALIFY posicao <= 15
ORDER BY posicao;

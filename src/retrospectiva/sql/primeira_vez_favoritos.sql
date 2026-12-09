-- Quando cada um dos 15 artistas favoritos apareceu pela primeira vez.
WITH favoritos AS (
    SELECT artista, sum(ms_played) AS ms
    FROM escutas
    GROUP BY artista
    ORDER BY ms DESC, artista
    LIMIT 15
),
primeira AS (
    SELECT artista,
        min(inicio_local) AS primeira_escuta,
        arg_min(faixa, inicio_local) AS primeira_faixa
    FROM escutas
    WHERE artista IN (SELECT artista FROM favoritos)
    GROUP BY artista
),
pico AS (
    SELECT artista, ano AS ano_pico
    FROM escutas
    WHERE artista IN (SELECT artista FROM favoritos)
    GROUP BY artista, ano
    QUALIFY row_number() OVER (PARTITION BY artista ORDER BY sum(ms_played) DESC, ano) = 1
)
SELECT
    f.artista,
    p.primeira_escuta,
    p.primeira_faixa,
    k.ano_pico,
    round(f.ms / 3600000.0, 1) AS horas
FROM favoritos f
JOIN primeira p USING (artista)
JOIN pico k USING (artista)
ORDER BY p.primeira_escuta;

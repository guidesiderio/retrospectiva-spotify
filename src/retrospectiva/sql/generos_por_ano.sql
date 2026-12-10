-- Gêneros de cada ano: horas de música por gênero principal do artista (cache de gêneros).
-- participacao: parte das horas do ano cujo artista tem gênero conhecido.
-- cobertura: quanto das horas de música do ano tem gênero conhecido.
WITH base AS (
    SELECT m.ano, g.genero, m.ms_played
    FROM musicas m
    LEFT JOIN generos_artista g ON g.artista = m.artista
),
totais AS (
    SELECT
        ano,
        sum(ms_played) AS total_ms,
        sum(ms_played) FILTER (WHERE genero IS NOT NULL) AS conhecido_ms
    FROM base
    GROUP BY ano
)
SELECT
    b.ano,
    b.genero,
    round(sum(b.ms_played) / 3600000.0, 1) AS horas,
    round(sum(b.ms_played) / t.conhecido_ms, 3) AS participacao,
    round(t.conhecido_ms / t.total_ms, 3) AS cobertura
FROM base b
JOIN totais t USING (ano)
WHERE b.genero IS NOT NULL AND t.conhecido_ms > 0
GROUP BY b.ano, b.genero, t.conhecido_ms, t.total_ms
ORDER BY b.ano, horas DESC, b.genero;

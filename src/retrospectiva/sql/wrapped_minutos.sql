-- Minutos ouvidos na janela do Wrapped de cada ano (tudo o que tocou: música, podcast e o resto).
-- parcial = o histórico começa depois do início da janela ou termina antes do fim dela.
WITH limites AS (
    SELECT min(data) AS primeiro, max(data) AS ultimo FROM reproducoes
)
SELECT
    j.ano,
    j.inicio,
    j.fim,
    CAST(round(sum(r.ms_played) / 60000.0) AS BIGINT) AS minutos,
    CAST(coalesce(round(sum(r.ms_played) FILTER (WHERE r.tipo = 'musica') / 60000.0), 0) AS BIGINT)
        AS minutos_musica,
    CAST(coalesce(round(sum(r.ms_played) FILTER (WHERE r.tipo = 'podcast') / 60000.0), 0) AS BIGINT)
        AS minutos_podcast,
    (l.primeiro > j.inicio OR l.ultimo < j.fim) AS parcial
FROM reproducoes_wrapped r
JOIN janelas_wrapped j ON j.ano = r.ano
CROSS JOIN limites l
GROUP BY j.ano, j.inicio, j.fim, l.primeiro, l.ultimo
ORDER BY j.ano;

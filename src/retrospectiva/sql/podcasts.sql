-- Os podcasts mais ouvidos.
SELECT
    podcast,
    round(sum(ms_played) / 3600000.0, 1) AS horas,
    count(DISTINCT episodio_uri) AS episodios,
    min(data) AS primeira_vez,
    max(data) AS ultima_vez
FROM reproducoes
WHERE tipo = 'podcast' AND podcast IS NOT NULL
GROUP BY podcast
ORDER BY horas DESC, podcast
LIMIT 15;

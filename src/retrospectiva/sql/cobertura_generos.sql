-- Cobertura dos gêneros em cada ano, inclusive os anos sem nenhum gênero conhecido
-- (o comando `generos` consulta só os artistas mais ouvidos no total). Vazio sem cache.
SELECT
    m.ano,
    round(sum(m.ms_played) / 3600000.0, 1) AS horas_musica,
    round(coalesce(sum(m.ms_played) FILTER (WHERE g.genero IS NOT NULL), 0) / 3600000.0, 1)
        AS horas_com_genero,
    round(
        coalesce(
            sum(m.ms_played) FILTER (WHERE g.genero IS NOT NULL) / nullif(sum(m.ms_played), 0),
            0
        ),
        3
    ) AS cobertura
FROM musicas m
LEFT JOIN generos_artista g ON g.artista = m.artista
WHERE EXISTS (SELECT 1 FROM generos_artista)
GROUP BY m.ano
ORDER BY m.ano;

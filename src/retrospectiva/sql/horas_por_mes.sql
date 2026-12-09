-- Horas ouvidas em cada mês de cada ano.
SELECT
    ano,
    mes,
    round(sum(ms_played) / 3600000.0, 2) AS horas,
    coalesce(round(sum(ms_played) FILTER (WHERE tipo = 'musica') / 3600000.0, 2), 0) AS horas_musica,
    coalesce(round(sum(ms_played) FILTER (WHERE tipo = 'podcast') / 3600000.0, 2), 0) AS horas_podcast
FROM reproducoes
GROUP BY ano, mes
ORDER BY ano, mes;

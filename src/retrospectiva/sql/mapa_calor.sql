-- Minutos ouvidos por dia da semana (1 = segunda ... 7 = domingo) e hora de início.
-- Linhas com ano nulo somam a vida inteira.
SELECT
    ano,
    dia_semana,
    hora,
    round(sum(ms_played) / 60000.0, 1) AS minutos
FROM reproducoes
GROUP BY GROUPING SETS ((ano, dia_semana, hora), (dia_semana, hora))
ORDER BY ano NULLS FIRST, dia_semana, hora;

-- Onde se ouve: horas por família de plataforma em cada ano.
SELECT
    ano,
    plataforma_familia AS plataforma,
    round(sum(ms_played) / 3600000.0, 1) AS horas,
    round(sum(ms_played) / sum(sum(ms_played)) OVER (PARTITION BY ano), 3) AS participacao
FROM reproducoes
GROUP BY ano, plataforma_familia
ORDER BY ano, horas DESC;

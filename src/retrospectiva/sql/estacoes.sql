-- Os 5 artistas de cada estação do ano (hemisfério sul) somando todos os anos.
-- Convenção meteorológica: verão = dez–fev, outono = mar–mai, inverno = jun–ago,
-- primavera = set–nov. (Em Teresina a época mais quente é o "B-R-O-Bró", set–dez.)
WITH por_estacao AS (
    SELECT
        CASE
            WHEN mes IN (12, 1, 2) THEN 'verão'
            WHEN mes IN (3, 4, 5) THEN 'outono'
            WHEN mes IN (6, 7, 8) THEN 'inverno'
            ELSE 'primavera'
        END AS estacao,
        artista,
        sum(ms_played) AS ms
    FROM escutas
    GROUP BY ALL
)
SELECT
    estacao,
    row_number() OVER (PARTITION BY estacao ORDER BY ms DESC, artista) AS posicao,
    artista,
    round(ms / 3600000.0, 1) AS horas,
    round(ms / sum(ms) OVER (PARTITION BY estacao), 3) AS participacao
FROM por_estacao
QUALIFY posicao <= 5
ORDER BY CASE estacao WHEN 'verão' THEN 1 WHEN 'outono' THEN 2 WHEN 'inverno' THEN 3 ELSE 4 END,
    posicao;

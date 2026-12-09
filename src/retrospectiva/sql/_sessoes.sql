-- Sessões de escuta: uma nova sessão começa quando há mais de 30 minutos sem tocar nada.
CREATE OR REPLACE TEMP VIEW sessoes AS
WITH ordenado AS (
    SELECT *,
        lag(fim_local) OVER (ORDER BY inicio_local, fim_local) AS fim_anterior
    FROM reproducoes
),
marcado AS (
    SELECT *,
        sum(CASE
            WHEN fim_anterior IS NULL OR inicio_local - fim_anterior > INTERVAL 30 MINUTE
            THEN 1 ELSE 0
        END) OVER (ORDER BY inicio_local, fim_local ROWS UNBOUNDED PRECEDING) AS sessao_id
    FROM ordenado
)
SELECT
    sessao_id,
    min(inicio_local) AS inicio,
    max(fim_local) AS fim,
    count(*) AS reproducoes,
    sum(ms_played) AS ms_tocados,
    date_diff('second', min(inicio_local), max(fim_local)) / 60.0 AS duracao_min,
    mode(artista) AS artista_principal
FROM marcado
GROUP BY sessao_id;

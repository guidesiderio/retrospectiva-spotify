-- Sessões de escuta: uma nova sessão começa quando há mais de 30 minutos sem tocar nada.
-- fim_anterior é o maior fim entre as reproduções anteriores (não só a última): um podcast longo
-- com músicas curtas tocando por cima não abre uma sessão nova dentro dele.
CREATE OR REPLACE TEMP VIEW sessoes AS
WITH ordenado AS (
    SELECT *,
        max(fim_local) OVER (
            ORDER BY inicio_local, fim_local
            ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
        ) AS fim_anterior
    FROM reproducoes
),
marcado AS (
    SELECT *,
        sum(CASE
            WHEN fim_anterior IS NULL OR inicio_local - fim_anterior > INTERVAL 30 MINUTE
            THEN 1 ELSE 0
        END) OVER (ORDER BY inicio_local, fim_local ROWS UNBOUNDED PRECEDING) AS sessao_id
    FROM ordenado
),
principal AS (
    -- Artista que mais tocou na sessão; empate resolvido pelo nome (resultado reproduzível).
    SELECT sessao_id, artista
    FROM marcado
    WHERE artista IS NOT NULL
    GROUP BY sessao_id, artista
    QUALIFY row_number() OVER (PARTITION BY sessao_id ORDER BY count(*) DESC, artista) = 1
)
SELECT
    m.sessao_id,
    min(m.inicio_local) AS inicio,
    max(m.fim_local) AS fim,
    count(*) AS reproducoes,
    sum(m.ms_played) AS ms_tocados,
    date_diff('second', min(m.inicio_local), max(m.fim_local)) / 60.0 AS duracao_min,
    any_value(p.artista) AS artista_principal
FROM marcado m
LEFT JOIN principal p USING (sessao_id)
GROUP BY m.sessao_id;

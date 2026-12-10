-- Visões da janela do Wrapped: de 1º de janeiro até o fim configurado (padrão 15 de novembro).
-- A tabela janelas_wrapped(ano, inicio, fim) é criada em Python (analises.registrar_janela_wrapped)
-- antes deste arquivo rodar, porque o fim da janela é um parâmetro.
CREATE OR REPLACE TEMP VIEW reproducoes_wrapped AS
SELECT r.*
FROM reproducoes r
JOIN janelas_wrapped j ON j.ano = r.ano
WHERE r.data BETWEEN j.inicio AND j.fim;

CREATE OR REPLACE TEMP VIEW escutas_wrapped AS
SELECT * FROM reproducoes_wrapped
WHERE tipo = 'musica' AND artista IS NOT NULL AND ms_played >= 30000;

-- Ranking completo da janela de cada ano. Artistas por tempo (como top_artistas_ano);
-- músicas por número de escutas (como top_musicas_ano).
CREATE OR REPLACE TEMP VIEW wrapped_ranking AS
WITH por_artista AS (
    SELECT ano, artista, count(*) AS escutas, sum(ms_played) AS ms
    FROM escutas_wrapped
    GROUP BY ano, artista
),
por_faixa AS (
    SELECT ano, faixa_uri, min(faixa) AS faixa, min(artista) AS artista,
           count(*) AS escutas, sum(ms_played) AS ms
    FROM escutas_wrapped
    GROUP BY ano, faixa_uri
)
SELECT
    ano,
    'artista' AS tipo,
    row_number() OVER (PARTITION BY ano ORDER BY ms DESC, escutas DESC, artista) AS posicao,
    artista AS nome,
    NULL::VARCHAR AS artista,
    escutas,
    CAST(round(ms / 60000.0) AS BIGINT) AS minutos
FROM por_artista
UNION ALL
SELECT
    ano,
    'musica' AS tipo,
    row_number() OVER (
        PARTITION BY ano ORDER BY escutas DESC, ms DESC, faixa, artista, faixa_uri
    ) AS posicao,
    faixa AS nome,
    artista,
    escutas,
    CAST(round(ms / 60000.0) AS BIGINT) AS minutos
FROM por_faixa;

-- O artista de cada fase da vida: o mais ouvido de cada semestre, juntando semestres seguidos
-- com o mesmo artista numa fase só. Semestres sem nenhuma escuta são pulados (não quebram a fase).
WITH semestres AS (
    SELECT
        ano,
        CASE WHEN mes <= 6 THEN 1 ELSE 2 END AS semestre,
        artista,
        sum(ms_played) AS ms
    FROM escutas
    GROUP BY ALL
),
total AS (
    SELECT ano, semestre, sum(ms) AS ms_total FROM semestres GROUP BY ALL
),
lider AS (
    SELECT s.ano, s.semestre, s.artista, s.ms, t.ms_total,
        s.ano * 2 + s.semestre AS ordem_real
    FROM semestres s
    JOIN total t USING (ano, semestre)
    QUALIFY row_number() OVER (PARTITION BY s.ano, s.semestre ORDER BY s.ms DESC, s.artista) = 1
),
numerado AS (
    -- Numeração contínua só entre os semestres que têm escuta.
    SELECT *, row_number() OVER (ORDER BY ordem_real) AS ordem FROM lider
),
grupos AS (
    SELECT *,
        ordem - row_number() OVER (PARTITION BY artista ORDER BY ordem) AS grupo
    FROM numerado
)
SELECT
    artista,
    min(ano) AS ano_inicio,
    arg_min(semestre, ordem) AS semestre_inicio,
    max(ano) AS ano_fim,
    arg_max(semestre, ordem) AS semestre_fim,
    count(*) AS semestres,
    round(sum(ms) / 3600000.0, 1) AS horas,
    round(sum(ms) / sum(ms_total), 3) AS participacao
FROM grupos
GROUP BY artista, grupo
ORDER BY min(ordem);

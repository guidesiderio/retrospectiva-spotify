-- Músicas que sumiram por pelo menos um ano e voltaram a tocar.
-- Para cada faixa, pega o maior intervalo entre dois dias de escuta seguidos.
-- faixa_uri (spotify:track:...) alimenta `retrospectiva playlist`.
WITH dias AS (
    SELECT faixa_uri, any_value(faixa) AS faixa, any_value(artista) AS artista, data,
           count(*) AS escutas_no_dia
    FROM escutas
    GROUP BY faixa_uri, data
),
intervalos AS (
    SELECT *,
        lag(data) OVER (PARTITION BY faixa_uri ORDER BY data) AS dia_anterior
    FROM dias
),
maior_intervalo AS (
    SELECT faixa_uri, faixa, artista,
        dia_anterior AS sumiu_em,
        data AS voltou_em,
        date_diff('day', dia_anterior, data) AS dias_sumida
    FROM intervalos
    WHERE dia_anterior IS NOT NULL
    QUALIFY row_number() OVER (
        PARTITION BY faixa_uri ORDER BY date_diff('day', dia_anterior, data) DESC, data
    ) = 1
)
SELECT
    m.faixa,
    m.artista,
    m.faixa_uri,
    m.sumiu_em,
    m.voltou_em,
    m.dias_sumida,
    round(m.dias_sumida / 365.25, 1) AS anos_sumida,
    sum(d.escutas_no_dia) FILTER (WHERE d.data <= m.sumiu_em) AS escutas_antes,
    sum(d.escutas_no_dia) FILTER (WHERE d.data >= m.voltou_em) AS escutas_depois
FROM maior_intervalo m
JOIN dias d USING (faixa_uri)
WHERE m.dias_sumida >= 365
GROUP BY m.faixa_uri, m.faixa, m.artista, m.sumiu_em, m.voltou_em, m.dias_sumida
HAVING sum(d.escutas_no_dia) FILTER (WHERE d.data <= m.sumiu_em) >= 3
ORDER BY m.dias_sumida * ln(1 + sum(d.escutas_no_dia)) DESC, m.faixa
LIMIT 30;

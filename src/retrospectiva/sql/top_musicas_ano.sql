-- As 10 músicas mais escutadas de cada ano.
SELECT
    ano,
    row_number() OVER (
        PARTITION BY ano ORDER BY count(*) DESC, sum(ms_played) DESC, any_value(faixa)
    ) AS posicao,
    any_value(faixa) AS faixa,
    any_value(artista) AS artista,
    count(*) AS escutas,
    round(sum(ms_played) / 3600000.0, 1) AS horas
FROM escutas
GROUP BY ano, faixa_uri
QUALIFY posicao <= 10
ORDER BY ano, posicao;

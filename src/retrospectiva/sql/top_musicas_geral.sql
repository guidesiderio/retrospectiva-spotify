-- As 25 músicas da vida inteira.
SELECT
    row_number() OVER (ORDER BY count(*) DESC, sum(ms_played) DESC, any_value(faixa)) AS posicao,
    any_value(faixa) AS faixa,
    any_value(artista) AS artista,
    count(*) AS escutas,
    round(sum(ms_played) / 3600000.0, 1) AS horas,
    min(data) AS primeira_vez,
    max(data) AS ultima_vez
FROM escutas
GROUP BY faixa_uri
QUALIFY posicao <= 25
ORDER BY posicao;

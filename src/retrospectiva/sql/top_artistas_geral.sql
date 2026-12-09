-- Os 25 artistas da vida inteira.
SELECT
    row_number() OVER (ORDER BY sum(ms_played) DESC, count(*) DESC, artista) AS posicao,
    artista,
    count(*) AS escutas,
    round(sum(ms_played) / 3600000.0, 1) AS horas,
    count(DISTINCT faixa_uri) AS faixas_diferentes,
    min(ano) AS primeiro_ano,
    max(ano) AS ultimo_ano
FROM escutas
GROUP BY artista
QUALIFY posicao <= 25
ORDER BY posicao;

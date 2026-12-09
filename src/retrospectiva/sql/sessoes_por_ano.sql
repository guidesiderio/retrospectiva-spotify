-- Como são as sessões de escuta em cada ano.
SELECT
    year(inicio) AS ano,
    count(*) AS sessoes,
    round(avg(duracao_min), 1) AS duracao_media_min,
    round(median(duracao_min), 1) AS duracao_mediana_min,
    round(max(duracao_min), 1) AS maior_sessao_min,
    round(avg(reproducoes), 1) AS reproducoes_por_sessao
FROM sessoes
GROUP BY ALL
ORDER BY ano;

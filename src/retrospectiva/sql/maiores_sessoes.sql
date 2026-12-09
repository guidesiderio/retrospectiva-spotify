-- As 10 maiores maratonas de escuta.
SELECT
    inicio,
    fim,
    round(duracao_min / 60.0, 1) AS horas,
    reproducoes,
    artista_principal
FROM sessoes
ORDER BY duracao_min DESC, inicio
LIMIT 10;

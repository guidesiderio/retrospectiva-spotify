-- As 5 maiores descobertas de cada ano: artistas ouvidos pela primeira vez naquele ano,
-- ordenados pelo tempo ouvido no próprio ano da descoberta.
WITH primeira AS (
    SELECT artista, min(ano) AS ano_descoberta, min(inicio_local) AS primeira_escuta
    FROM escutas
    GROUP BY artista
)
SELECT
    p.ano_descoberta AS ano,
    row_number() OVER (
        PARTITION BY p.ano_descoberta ORDER BY sum(e.ms_played) DESC, p.artista
    ) AS posicao,
    p.artista,
    p.primeira_escuta,
    round(sum(e.ms_played) / 3600000.0, 1) AS horas_no_ano,
    count(*) AS escutas_no_ano
FROM primeira p
JOIN escutas e ON e.artista = p.artista AND e.ano = p.ano_descoberta
GROUP BY p.ano_descoberta, p.artista, p.primeira_escuta
QUALIFY posicao <= 5
ORDER BY ano, posicao;

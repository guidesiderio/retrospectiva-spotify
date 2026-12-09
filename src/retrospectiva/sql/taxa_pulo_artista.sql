-- Taxa de pulo por artista (só quem tocou pelo menos 50 vezes).
SELECT
    artista,
    count(*) AS reproducoes,
    count(*) FILTER (WHERE pulou) AS pulos,
    round(avg(CASE WHEN pulou THEN 1.0 ELSE 0.0 END), 3) AS taxa_pulo
FROM musicas
GROUP BY artista
HAVING count(*) >= 50
ORDER BY taxa_pulo DESC, reproducoes DESC, artista;

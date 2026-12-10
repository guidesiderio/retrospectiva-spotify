-- Um retrato de cada ano. Horas somam tudo; artistas e faixas contam só escutas (≥ 30 s).
WITH primeira AS (
    SELECT artista, min(ano) AS ano_descoberta FROM escutas GROUP BY artista
),
novos AS (
    SELECT ano_descoberta AS ano, count(*) AS artistas_novos FROM primeira GROUP BY 1
)
SELECT
    r.ano,
    round(sum(r.ms_played) / 3600000.0, 1) AS horas,
    coalesce(round(sum(r.ms_played) FILTER (WHERE r.tipo = 'musica') / 3600000.0, 1), 0) AS horas_musica,
    coalesce(round(sum(r.ms_played) FILTER (WHERE r.tipo = 'podcast') / 3600000.0, 1), 0) AS horas_podcast,
    count(*) FILTER (WHERE r.tipo = 'musica' AND r.ms_played >= 30000) AS escutas,
    count(DISTINCT r.artista) FILTER (WHERE r.tipo = 'musica' AND r.ms_played >= 30000) AS artistas,
    count(DISTINCT r.faixa_uri) FILTER (WHERE r.tipo = 'musica' AND r.ms_played >= 30000) AS faixas,
    count(DISTINCT r.data) AS dias_com_escuta,
    round(sum(r.ms_played) / 60000.0 / count(DISTINCT r.data), 1) AS minutos_por_dia_ativo,
    round(avg(CASE WHEN r.pulou THEN 1.0 ELSE 0.0 END)
          FILTER (WHERE r.tipo = 'musica'), 3) AS taxa_pulo,
    round(avg(CASE WHEN r.shuffle THEN 1.0 ELSE 0.0 END)
          FILTER (WHERE r.tipo = 'musica'), 3) AS taxa_aleatorio,
    coalesce(any_value(n.artistas_novos), 0) AS artistas_novos
FROM reproducoes r
LEFT JOIN novos n USING (ano)
GROUP BY r.ano
ORDER BY r.ano;

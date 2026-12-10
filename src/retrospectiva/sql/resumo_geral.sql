-- Números da vida inteira. Horas somam tudo; artistas e faixas contam só escutas (≥ 30 s).
SELECT
    round(sum(ms_played) / 3600000.0, 1) AS horas,
    coalesce(round(sum(ms_played) FILTER (WHERE tipo = 'musica') / 3600000.0, 1), 0) AS horas_musica,
    coalesce(round(sum(ms_played) FILTER (WHERE tipo = 'podcast') / 3600000.0, 1), 0) AS horas_podcast,
    count(*) FILTER (WHERE tipo = 'musica' AND ms_played >= 30000) AS escutas,
    count(DISTINCT artista) FILTER (WHERE tipo = 'musica' AND ms_played >= 30000) AS artistas,
    count(DISTINCT faixa_uri) FILTER (WHERE tipo = 'musica' AND ms_played >= 30000) AS faixas,
    count(DISTINCT podcast) FILTER (WHERE tipo = 'podcast') AS podcasts,
    count(DISTINCT data) AS dias_com_escuta,
    min(data) AS primeiro_dia,
    max(data) AS ultimo_dia,
    count(DISTINCT ano) AS anos
FROM reproducoes;

-- Visões base usadas por todas as análises.
-- musicas: toda reprodução de música (inclusive pulos curtos).
-- escutas: reproduções de música com pelo menos 30 s, a régua do Spotify para contar uma escuta.
CREATE OR REPLACE TEMP VIEW musicas AS
SELECT * FROM reproducoes
WHERE tipo = 'musica' AND artista IS NOT NULL;

CREATE OR REPLACE TEMP VIEW escutas AS
SELECT * FROM musicas
WHERE ms_played >= 30000;

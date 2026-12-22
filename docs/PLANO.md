# Plano: Retrospectiva do Spotify de todos os anos

## Objetivo

A partir do "Histórico de streaming estendido" que o Spotify entrega por pedido de privacidade, montar no DuckDB uma retrospectiva da vida inteira: artistas por ano, horários e dias em que mais ouve, músicas que voltam depois de anos, estações do ano, pulos, descobertas. É leve e divertido e treina análise de dados com arquivo real.

## Definição de pronto

Definida com o Guilherme em 2026-12-11. O projeto termina quando todos os itens abaixo estiverem marcados; depois disso só entra manutenção (algo que quebrou), não melhorias novas. Itens fora do escopo não são sugeridos.

**Base comum:** repositório público e sem segredos (público desde 2026-12-21); README completo com o link do projeto no ar; projeto no ar e funcionando; CI verde.

- [x] Tudo pronto com dados de demonstração; o repositório continua com eles.
- [x] Rodar com o histórico real, só no PC do Guilherme (pedido feito em 2026-12-10; arquivo chegou em
  2026-12-19 e rodou em 2026-12-21, site privado em `privado/site`).
- [x] Ajustar a ingestão se o formato do arquivo real for diferente do documentado (2026-12-21:
  só a família de plataforma de `tizen` e `web_player ...`; ver `docs/dados.md`).
- [x] O site em produção abre com a retrospectiva real do Guilherme, com o JSON real fora do git
  e a opção de o visitante abrir o próprio (pedido em 2026-12-21, PRO-70; feito no mesmo dia).

**Fora do escopo:** linha do tempo de "eras" por gênero, comparação de dois períodos.

## Situação dos dados

O arquivo real chegou em 2026-12-19 e fica em `data/`, fora do git. O projeto foi feito primeiro com dados sintéticos fiéis ao formato oficial, que continuam no repositório como demonstração.

- Formato: arquivos `Streaming_History_Audio_*.json` (e `Streaming_History_Video_*.json`) dentro de um zip, cada um uma lista de registros com campos como `ts`, `platform`, `ms_played`, `conn_country`, `master_metadata_track_name`, `master_metadata_album_artist_name`, `master_metadata_album_album_name`, `spotify_track_uri`, `episode_name`, `episode_show_name`, `spotify_episode_uri`, `reason_start`, `reason_end`, `shuffle`, `skipped`, `offline`, `offline_timestamp`, `incognito_mode` (confira a documentação atual do Spotify, "Understanding my data", e registre o formato em `docs/dados.md`).

## Stack

Python 3.12 + uv, DuckDB, gerador de dados sintéticos realista (gostos que mudam com os anos, artistas que somem e voltam, padrão de horário de estudante, fuso America/Fortaleza), relatório como site estático (Vite + React + TS, visual de "retrospectiva" com personalidade, usando a skill `frontend-design`) publicado na Vercel com os dados de exemplo. Nada de dados pessoais reais no git nem na Vercel sem decisão do Guilherme.

## Tarefas (núcleo)

- [x] Estrutura do repositório (uv, ruff, pytest, CI), `.gitignore` cobrindo `data/` e qualquer zip do Spotify.
- [x] Documentar o formato em `docs/dados.md` e escrever o gerador sintético (vários anos, ~100 mil reproduções).
- [x] Ingestão: aceita o zip ou a pasta do Spotify, lê todos os arquivos, normaliza fuso horário, separa música de podcast, grava Parquet; testes.
- [x] Análises em SQL no DuckDB (arquivos em `sql/`), com testes nos dados sintéticos: top artistas e músicas por ano, horas ouvidas por ano e mês, mapa de calor dia da semana × hora, "músicas que voltaram" (intervalo grande entre reproduções), artista de cada fase da vida, taxa de pulo por artista, primeira vez que ouviu cada artista favorito, sessões de escuta (gaps de 30 min), plataformas usadas, podcasts.
- [x] CLI `retrospectiva gerar --entrada <zip>` que roda tudo e exporta JSON para o site.
- [x] Site da retrospectiva: narrativa ano a ano, gráficos, cartões compartilháveis; funciona com o JSON exportado.
- [x] Deploy na Vercel com os dados sintéticos (deixar claro na página que é uma demonstração).
- [x] README completo e `PENDENCIAS-PARA-VOCE.md` com o passo a passo para pedir o histórico estendido (Spotify → Conta → Privacidade → "Histórico de streaming estendido") e para rodar com o arquivo real quando chegar.

## Extras

- [x] Modo "privado": gerar o site localmente com os dados reais sem publicar.
- [x] Enriquecimento opcional com gêneros via API do Spotify (só se não exigir conta nova; senão registrar como ideia). Feito com o MusicBrainz, que não exige conta (a API do Spotify exige app com Premium; ver DECISOES). O site publicado ficou sem gêneros por decisão do Guilherme em 2026-12-22.

## Melhorias futuras

- [x] Comparar a retrospectiva própria com os Wrapped oficiais de cada ano (2026-12-10: arquivo
  `data/wrapped.toml` digitado, janela 1º/jan a 15/nov, faixa "Você × Wrapped" no site).
- [x] Playlist automática das "músicas que voltaram" (2026-12-10: `retrospectiva playlist` e botão
  no site geram links para colar no Spotify; a API exigiria conta de desenvolvedor com Premium).
- [x] Testes de ponta a ponta do site (Playwright + axe nos dois temas) e job `e2e` no CI
  (2026-12-10).
- [x] Rodar com o histórico real e ajustar a ingestão ao PDF do Spotify (2026-12-21).
- [ ] Linha do tempo de "eras" musicais por gênero (precisa do cache de gêneros do histórico real
  para fazer sentido).
- [ ] Comparar dois períodos à escolha no site (ex.: graduação × ensino médio).

# Formato dos dados: histórico de streaming estendido do Spotify

Consultado em 2026-12-09 na página oficial "Understanding my data" (support.spotify.com) e
conferido com o formato dos arquivos que circulam em projetos públicos. A página oficial descreve
os campos pelo significado e manda ler o arquivo `Read Me First - Extended Streaming History.pdf`
que vem junto da exportação. **Quando o arquivo real chegar, confira esse PDF** e ajuste este
documento se algo mudou.

## Como chega

- Um zip (`my_spotify_data.zip`) com a pasta `Spotify Extended Streaming History/`.
- Dentro dela, arquivos JSON que são **uma lista de objetos**, um por reprodução, divididos por
  tamanho (cerca de 12 MB cada) e nomeados pelo intervalo de anos:
  - `Streaming_History_Audio_2016-2018_0.json`, `Streaming_History_Audio_2018-2020_1.json`, ...
  - `Streaming_History_Video_2021-2026.json` (vídeos e videocasts, mesmo esquema).
  - Exportações antigas (até 2023) usavam `endsong_0.json`, `endsong_1.json`, ... com os mesmos
    campos. A ingestão aceita os dois nomes.
- O PDF `Read Me First - Extended Streaming History.pdf`.

## Campos de cada registro

| Campo | Tipo | Significado |
|---|---|---|
| `ts` | texto `AAAA-MM-DDTHH:MM:SSZ` | Momento em que a reprodução **terminou**, em UTC. |
| `username` | texto | Usuário do Spotify (presente em exportações antigas; descartado na ingestão). |
| `platform` | texto | Plataforma. Antigo: `Android OS 9 API 28 (samsung, SM-G950F)`, `Windows 10 (10.0.19041; x64)`; novo: `android`, `windows`, `ios`, `web_player`... |
| `ms_played` | inteiro | Milissegundos tocados. |
| `conn_country` | texto | País da conexão (ISO 3166-1 alfa-2, ex. `BR`). |
| `ip_addr` / `ip_addr_decrypted` | texto | IP usado (descartado na ingestão). |
| `user_agent_decrypted` | texto | User agent (antigo; descartado). |
| `master_metadata_track_name` | texto | Nome da faixa (nulo em podcast). |
| `master_metadata_album_artist_name` | texto | Artista do álbum. |
| `master_metadata_album_album_name` | texto | Álbum. |
| `spotify_track_uri` | texto | `spotify:track:<id>`; nulo se não for música. |
| `episode_name` | texto | Episódio de podcast. |
| `episode_show_name` | texto | Nome do podcast. |
| `spotify_episode_uri` | texto | `spotify:episode:<id>`. |
| `audiobook_title`, `audiobook_uri`, `audiobook_chapter_uri`, `audiobook_chapter_title` | texto | Audiolivros (exportações a partir de 2024). |
| `reason_start` | texto | Por que começou: `trackdone`, `clickrow`, `fwdbtn`, `backbtn`, `playbtn`, `appload`, `remote`, `trackerror`, `unknown`... |
| `reason_end` | texto | Por que terminou: `trackdone`, `fwdbtn`, `backbtn`, `endplay`, `logout`, `remote`, `unexpected-exit`, `unexpected-exit-while-paused`, `trackerror`, `unknown`... |
| `shuffle` | booleano | Modo aleatório ligado. |
| `skipped` | booleano ou nulo | Pulou para a próxima. Em registros antigos costuma vir nulo. |
| `offline` | booleano | Tocou offline. |
| `offline_timestamp` | inteiro ou nulo | Epoch de quando o modo offline foi usado. A unidade varia (segundos em registros antigos, milissegundos em novos). |
| `incognito_mode` | booleano | Sessão privada. |

## Como a ingestão normaliza

- `ts` (fim, UTC) vira `fim_local` no fuso `America/Fortaleza` (configurável); `inicio_local` é
  `fim_local - ms_played`. Hora, dia da semana, mês e ano saem de `inicio_local`.
- `tipo`: `musica` (tem `spotify_track_uri`), `podcast` (tem `spotify_episode_uri`), `audiobook`
  (tem `audiobook_uri`) ou `outro` (nenhum URI; acontece com faixas locais ou registros
  incompletos).
- `plataforma` vira uma família: `Android`, `iOS`, `Windows`, `macOS`, `Linux`, `Web`, `TV/Console`,
  `Caixa de som/Cast`, `Carro` ou `Outra`.
- `pulou`: `skipped = true`; quando `skipped` é nulo, conta como pulo `reason_end` em
  (`fwdbtn`, `backbtn`) com menos de 30 s tocados.
- **Escuta contável**: reprodução de música com pelo menos 30 s (mesma régua do Spotify para
  contar uma reprodução). Rankings usam escutas contáveis; horas ouvidas somam tudo.
- Campos de identificação (`username`, `ip_addr*`, `user_agent_decrypted`) são descartados.
- Registros idênticos (mesmo `ts`, URI e `ms_played`) aparecem uma vez só.
- Saída: `data/processado/reproducoes.parquet`.

## Conferido com o arquivo real (2026-12-21)

O histórico real chegou em 2026-12-19 e rodou sem erro na ingestão. Diferenças em relação ao que
estava documentado acima:

- **Nomes dos arquivos:** só o ano, com sufixo quando o ano é dividido em mais de um arquivo:
  `Streaming_History_Audio_2022.json`, `Streaming_History_Audio_2022_1.json`,
  `Streaming_History_Video_2026.json`. O PDF agora se chama
  `ReadMeFirst_ExtendedStreamingHistory.pdf`. O padrão da ingestão já aceitava esses nomes.
- **Campos:** todos os registros têm os 23 campos da tabela, incluindo os de audiolivro (nulos).
  Não vieram `username`, `ip_addr_decrypted` nem `user_agent_decrypted`; veio `ip_addr`
  (descartado). O PDF ainda mostra o exemplo antigo, com `username` e os campos `_decrypted`.
- **`ts`:** sempre `AAAA-MM-DDTHH:MM:SSZ` (o PDF mostra `AAAA-MM-DD HH:MM:SS`, mas não é o que
  vem nos JSON).
- **`offline`:** pode vir nulo (poucos registros), como o PDF indica (`null/true/false`).
  `offline_timestamp` aparece em segundos e em milissegundos no mesmo arquivo.
- **`platform`:** mistura o formato antigo (`Android OS 12 API 31 (...)`, `Windows 10 (...)`) e o
  novo (`ios`, `android`, `windows`, `linux`), além de `tizen` (TV Samsung),
  `Partner android_tv ...` e `web_player <sistema>;<navegador>;<tipo>`. A ingestão passou a
  classificar `tizen`, `webos` e `roku` como TV/Console e qualquer `web_player ...` como Web
  (antes caía na família do sistema operacional).
- **Duplicados:** houve registros idênticos (mesmo `ts`, URI e `ms_played`), removidos pela
  deduplicação já existente.

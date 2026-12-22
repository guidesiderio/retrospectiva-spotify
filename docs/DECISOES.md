# Decisões técnicas

Formato: data, decisão, motivo, alternativas consideradas.

## 2026-12-09 — SQL dentro do pacote (`src/retrospectiva/sql/`)

- **Decisão:** as análises ficam em arquivos `.sql`, um por análise, dentro do pacote Python, e são lidas com `importlib.resources`.
- **Motivo:** o plano pede `sql/`; dentro do pacote os arquivos vão junto no wheel e a CLI funciona de qualquer pasta.
- **Alternativas:** `sql/` na raiz (quebraria fora do modo editável); SQL embutido em strings Python (pior de ler e de testar isoladamente).

## 2026-12-09 — Ingestão com DuckDB `read_json` e esquema explícito

- **Decisão:** o zip é extraído (só os `Streaming_History_*.json` e `endsong_*.json`, com nome plano) para uma pasta temporária e lido com `read_json(columns=..., format='array')`.
- **Motivo:** o esquema explícito transforma campos ausentes em exportações antigas ou novas (ex.: `skipped`, `audiobook_*`) em `NULL` sem quebrar; o DuckDB lê ~100 mil registros em cerca de 1 s. Nome plano evita "zip slip".
- **Alternativas:** `json.load` em Python (mais lento e mais código); extensão `zipfs` do DuckDB (comunitária, dependência extra).

## 2026-12-09 — Régua de escuta, pulo, sessão e fase

- **Escuta contável:** música com 30 s ou mais (régua do Spotify). Rankings e contagens de
  artistas e faixas diferentes contam escutas; horas (inclusive as de gênero) somam tudo. Assim um
  pulo de 2 s de um artista não o torna "artista ouvido" nem "descoberta" (revisão 2026-12-10).
- **Pulo:** `skipped = true`; se `skipped` for nulo (registros antigos), `reason_end` em `fwdbtn`/`backbtn` com menos de 30 s.
- **Sessão:** nova sessão após mais de 30 minutos sem nada tocando (inclui podcasts). A pausa é
  medida contra o maior fim anterior, não só o da reprodução anterior, para reproduções sobrepostas
  (podcast longo com música por cima) não partirem uma sessão. O artista principal da sessão é o
  que mais tocou, com empate decidido pelo nome (JSON reproduzível).
- **Fase da vida:** o artista mais ouvido de cada semestre; semestres seguidos com o mesmo líder viram uma fase
  (semestres sem nenhuma escuta são pulados e não quebram a fase). Escolhido por não depender de datas pessoais (formatura, mudança) que o código não sabe.
- **Hora e dia** saem do início da reprodução (`ts` é o fim) no fuso `America/Fortaleza`. O início é
  calculado em UTC (`ts - ms_played`) e só depois convertido, para não errar em fusos com horário de
  verão.

## 2026-12-09 — Marcador de dados sintéticos

- **Decisão:** o zip do gerador leva `LEIA-ME-SINTETICO.txt`; a CLI marca `meta.demonstracao = true` no JSON quando o encontra, e o site mostra o aviso de demonstração.
- **Motivo:** impede que o site publicado com dados de exemplo pareça real, e que um JSON real seja confundido com demonstração.
- **Saídas:** `retrospectiva gerar` grava por padrão em `saida/` (fora do git); só `retrospectiva demo` escreve em `site/public/dados/`, que é publicado.

## 2026-12-09 — DuckDB 2.0

- O pacote instalado é o DuckDB 2.0.1. Na API Python 2.0, relações não têm mais `fetchone()`; use `con.sql(...).fetchall()` ou `con.execute(...).fetchone()` sem deixar resultados pendentes na conexão.

## 2026-12-09 — Site: Vite 8 + React 19 + TypeScript 7, lint com oxlint

- **Decisão:** o site em `site/` usa o template atual do Vite (React + TS), que já vem com TypeScript 7 e `oxlint`. O lint é `oxlint --deny-warnings` em vez de ESLint.
- **Motivo:** o `typescript-eslint` 8.75 aceita só TypeScript `<6.1`; instalar ESLint obrigaria a rebaixar o TypeScript do template. O oxlint cobre as regras de hooks do React e roda em milissegundos.
- **Alternativas:** ESLint com TypeScript 5.x (versão mais velha só para caber no linter); Biome.

## 2026-12-09 — Gráficos sem biblioteca e cartões em canvas

- **Decisão:** os gráficos (barras mensais, mapa de calor, fases, plataformas) são HTML/CSS com grid, sem biblioteca de gráficos; os cartões compartilháveis são desenhados à mão num `<canvas>` 1080 × 1350 e exportados como PNG (com `navigator.share` quando o navegador aceita arquivos).
- **Motivo:** os gráficos são simples, o visual de "encarte de disco" pede controle fino de tipografia, e o bundle fica em ~83 kB gzip. Desenhar o cartão no canvas evita dependências como `html-to-image` e garante o mesmo resultado em qualquer tema.
- **Cores:** as 6 cores das plataformas são a paleta categórica de referência da skill de visualização, validada no fundo de papel (`#f2ebdd`) e no escuro (`#14120f`); no claro, 4 delas ficam abaixo de 3:1 de contraste, por isso há legenda com nome, dica no hover e tabela.
- **Alternativas:** Recharts/visx (mais peso, visual genérico); `html-to-image` para o cartão (depende de fontes e do tema da página).

## 2026-12-09 — Abrir o JSON no navegador ("modo privado" leve)

- **Decisão:** o site aceita arrastar ou escolher um `retrospectiva.json`; o arquivo é lido com `File.text()` e nunca é enviado.
- **Motivo:** permite ver a retrospectiva real usando o site publicado com dados de exemplo, sem subir dado pessoal para lugar nenhum.

## 2026-12-10 — Gêneros pelo MusicBrainz, não pela API do Spotify

- **Decisão:** o enriquecimento com gêneros usa a API aberta do MusicBrainz (`/ws/2/artist`
  para achar o MBID pelo nome e `/ws/2/artist/<mbid>?inc=genres` para os gêneros votados),
  com cache em `data/generos.json`. Comando separado (`retrospectiva generos`), porque é o único
  passo que usa a rede.
- **Motivo:** desde fevereiro de 2026 a API do Spotify em modo de desenvolvimento exige criar um
  app no painel de desenvolvedor com conta Premium (o plano proíbe conta ou cadastro novo), e o
  campo `genres` dos artistas vem cada vez mais vazio. O MusicBrainz não pede cadastro, só um
  User-Agent identificável e 1 requisição por segundo.
- **Privacidade:** só o nome do artista sai do computador. O User-Agent é genérico
  (`spotify-history-genres/0.1`); quem quiser põe um contato em `MUSICBRAINZ_CONTATO`.
- **Regras:** o artista só é aceito se o nome (ou um apelido) bater exatamente, sem diferença de
  acento e caixa, com nota de busca ≥ 80; guardam-se até 3 gêneros, do mais votado para o menos;
  as análises usam só o primeiro (gênero principal), para não contar horas em dobro. Artistas não
  encontrados ficam no cache com lista vazia. O JSON informa a `cobertura` (parte das horas com
  gênero conhecido) de cada ano na análise `cobertura_generos`, que inclui os anos sem nenhum
  gênero conhecido; no site, a parte sem gênero aparece tracejada em cada barra (sem isso, um ano
  com 5% de cobertura pareceria "100% indie").
- **Erros:** um 400 ou 404 de um artista fica gravado no cache (`erro`) e a fila segue. 401, 403,
  429 e 5xx são do serviço, não do nome: interrompem a rodada sem marcar o artista, e entradas
  antigas com esses erros são consultadas de novo (revisão 2026-12-10). Falha de rede usa
  a mesma espera crescente do 503; Ctrl+C sai com código 130 e o cache salvo.
- **Limite de taxa:** intervalo de 1,1 s entre requisições e, em 503/429, nova tentativa com o
  `Retry-After` do servidor ou espera de 2, 4, 8 e 16 s. Por padrão só os 200 artistas mais
  ouvidos são consultados (cerca de 8 minutos na primeira vez).
- **Demonstração:** `retrospectiva demo` grava um cache com os gêneros que o gerador sintético
  atribuiu (`fonte: sintetico`) em `data/exemplo/generos.json`.
- **Alternativas:** API do Spotify (precisa de app com Premium); Last.fm (precisa de chave de
  API, ou seja, cadastro); Discogs (gêneros só por lançamento, precisa de token para busca).

## 2026-12-10 — Comparação com o Wrapped oficial por arquivo digitado

- **Decisão:** os números do Wrapped de cada ano (minutos, top artistas, top músicas) são
  digitados num TOML (`data/wrapped.toml`, fora do git; modelo em `docs/wrapped.exemplo.toml`) e
  comparados com um ranking recalculado na **janela do Wrapped**, de 1º de janeiro a 15 de
  novembro (`--wrapped-fim MM-DD` muda o corte).
- **Motivo:** o Spotify não oferece download nem API para o Wrapped; o único jeito sem conta nova
  é copiar dos cartões (ou da playlist "Suas músicas favoritas de AAAA"). TOML aceita comentários,
  é lido pela biblioteca padrão (`tomllib`) e é fácil de editar à mão. O Spotify não divulga o
  corte e diz contar até "início/meados de novembro"; 15/11 é o meio-termo.
- **Regras:** artistas ordenados por tempo e músicas por número de escutas (≥ 30 s), como no resto
  do projeto; busca de cada item oficial até a 100ª posição recalculada; nomes comparados sem
  acento, caixa e espaços extras; música só com o nome vale a melhor posição de qualquer faixa com
  esse nome. Minutos contam tudo o que tocou (música e podcast), porque o cartão "minutos ouvidos"
  também conta. Anos que o histórico não cobre do início ao fim da janela saem com `parcial`.
- **Validação:** erros do arquivo (ano inválido, chave desconhecida, minutos com ponto de milhar,
  item repetido, mais de 10 itens) viram uma mensagem com o ano e o campo, sem traceback.
- **Demonstração:** `retrospectiva demo` inventa um Wrapped "oficial" a partir do ranking
  recalculado, com perturbações determinísticas (minutos ±2 a 6%, posições vizinhas trocadas, um
  intruso do 6º ao 9º lugar às vezes) e marca `sintetico = true`, para o site mostrar acertos e
  diferenças plausíveis.

## 2026-12-10 — Playlist das músicas que voltaram como links para colar

- **Decisão:** `retrospectiva playlist` (e o botão do site) gera a lista de links
  `https://open.spotify.com/track/<id>` das músicas que voltaram, mais um CSV; o usuário cola os
  links numa playlist vazia no Spotify para computador.
- **Motivo:** criar playlist pela Web API exige app de desenvolvedor com Premium e OAuth (o plano
  proíbe conta nova). Colar links de faixas numa playlist é um recurso do app de computador e não
  envia nada do histórico a terceiros.
- **Alternativas:** Web API do Spotify (conta de desenvolvedor); serviços de importação de
  playlists de terceiros (mandariam a lista para fora).

## 2026-12-10 — Testes de ponta a ponta com Playwright e axe

- **Decisão:** `site/e2e/` com Playwright (só Chromium) contra o build de produção servido por
  `vite preview` numa porta própria, e `@axe-core/playwright` para acessibilidade nos temas claro e
  escuro. Job separado `e2e` no CI.
- **Motivo:** os testes do Vitest cobrem a lógica de `lib/`, mas não a montagem da página (abrir
  JSON, trocar tema, copiar a playlist, faixa do Wrapped). Testar o build de produção pega erros que
  o servidor de desenvolvimento esconde. Um navegador só mantém o CI rápido.

## 2026-12-21 — Retrospectiva real publicada pela Vercel, fora do git

- **Decisão:** o site em produção mostra a retrospectiva real do Guilherme (pedido dele, PRO-70).
  O JSON real vai para a Vercel pelo comando `retrospectiva publicar`, que monta
  `privado/publicar/.vercel/output/` (Build Output API v3) e roda
  `vercel deploy --prebuilt --prod`. O repositório público continua só com a demonstração, e o
  `vercel.json` da raiz desliga o deploy automático pelo GitHub. Todas as análises aparecem,
  inclusive mapa de calor, sessões, podcasts e plataformas (escolha dele).
- **Motivo:** o repositório ficou público no mesmo dia; commitar o JSON deixaria o histórico de
  escuta no git para sempre. Com `--prebuilt` a Vercel não precisa construir nada nem ver o
  repositório, e o projeto da Vercel (Root Directory ".") já falhava em todo deploy pelo GitHub.
- **Alternativas:** commitar o JSON real no lugar da demonstração (mais simples, mas público no
  git para sempre); buscar o JSON de outro lugar em tempo de execução (Vercel Blob, variável de
  ambiente), que exigiria mais infraestrutura para o mesmo resultado.
- **Consequência:** um `vercel deploy` comum a partir de `site/` volta o site à demonstração.
  Para atualizar os dados reais, rode `publicar` de novo.

## 2026-12-22 — Site publicado sem gêneros

- **Decisão:** o projeto termina sem os gêneros do histórico real. Quando o arquivo não tem
  gêneros, o site omite a faixa e renumera as seguintes, em vez de explicar como rodar a busca.
- **Motivo:** o MusicBrainz estava lento e instável (503 seguidos) e a busca parou em 32 de 200
  artistas, 10 deles sem gênero. Publicar essa parte daria uma cobertura baixa e enganosa, e a
  instrução de como rodar a busca não serve a quem visita o site.
- **Consequência:** republicar exige `--sem-generos` enquanto houver um `data/generos.json`
  parcial, porque o `publicar` usa esse arquivo sozinho quando ele existe.
- **Alternativas:** insistir no MusicBrainz (sem prazo); publicar a busca parcial; outra fonte
  (exige cadastro, ver a decisão de 2026-12-10).

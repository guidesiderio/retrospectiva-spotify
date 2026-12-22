# Retrospectiva do Spotify de todos os anos

Um "Wrapped" da vida inteira, montado a partir do **histórico de streaming estendido** que o
Spotify entrega por pedido de privacidade. A ingestão e as análises rodam no DuckDB; o resultado
vira um JSON que alimenta um site estático com cara de encarte de disco.

**Site no ar:** https://retrospectiva-spotify.vercel.app — abre com a retrospectiva real do
Guilherme, e qualquer pessoa pode abrir a própria lá embaixo, em "Toque o seu disco".

> O repositório só tem dados sintéticos: o JSON real nunca entra no git. Ele vai direto para a
> Vercel pelo comando [`publicar`](#publicar-com-o-seu-histórico); quem preferir não publicar nada
> usa o [modo privado](#modo-privado).

## Pergunta que responde

*O que eu ouvi em cada fase da vida, e como isso mudou?* Em detalhe:

- artistas e músicas mais ouvidos em cada ano e no total;
- horas ouvidas por ano e por mês; mapa de calor dia da semana × hora;
- **músicas que voltaram** depois de anos sumidas;
- o artista de cada **fase** (semestres seguidos com o mesmo líder);
- estações do ano, taxa de pulo por artista, primeira vez que ouviu cada favorito;
- descobertas por ano, sessões de escuta (pausa de 30 min fecha a sessão), plataformas e podcasts;
- **gêneros** de cada ano (opcional, via MusicBrainz; o site publicado não usa);
- **o Wrapped oficial bate com a conta feita a partir do histórico?** (opcional, comparando com os
  números que você digita de cada Wrapped);
- e uma **playlist** com as músicas que voltaram, pronta para colar no Spotify.

## Arquitetura

```mermaid
flowchart LR
    Z["my_spotify_data.zip<br/>ou a pasta extraída"] --> I["ingestao.py<br/>read_json com esquema explícito,<br/>fuso America/Fortaleza,<br/>música × podcast × audiolivro"]
    S["sintetico.py<br/>gerador de 2016 a 2026<br/>(~100 mil reproduções)"] --> Z
    I --> P[("reproducoes.parquet<br/>data/processado/")]
    I --> A["analises.py<br/>23 consultas em<br/>src/retrospectiva/sql/*.sql"]
    W[("data/wrapped.toml<br/>Wrapped oficial digitado")] --> WP["wrapped.py<br/>janela 1º/jan a 15/nov,<br/>compara rankings e minutos"]
    S -.->|Wrapped inventado| WE[("data/exemplo/wrapped.toml")]
    WE --> WP
    A --> WP
    WP --> J
    I -->|artistas mais ouvidos| M["generos.py<br/>MusicBrainz, 1 req/s<br/>(só o nome do artista)"]
    M --> C[("data/generos.json<br/>cache")]
    S -.->|gêneros inventados| CE[("data/exemplo/generos.json")]
    CE --> A
    C --> A
    A --> J["retrospectiva.json"]
    J -->|retrospectiva demo| D["site/public/dados/<br/>(sintético, publicado)"]
    J -->|retrospectiva privado| L["privado/site/<br/>servido em 127.0.0.1"]
    D --> V["Vite + React + TS<br/>site/ → Vercel"]
    J -.->|arrastar o arquivo| V
    J -->|retrospectiva playlist| PL["links .txt + .csv<br/>para colar no Spotify"]
```

- **Python 3.12 + uv**, pacote em `src/retrospectiva/`, CLI `retrospectiva`.
- **DuckDB** lê os JSON do Spotify direto (`read_json` com esquema explícito), normaliza e roda as
  análises, uma por arquivo `.sql`.
- **Site** em `site/` (Vite 8, React 19, TypeScript 7, lint com oxlint, testes com Vitest).
  Gráficos em HTML/CSS e cartões compartilháveis desenhados em `<canvas>` (PNG 1080 × 1350).
- Decisões e motivos em [`docs/DECISOES.md`](docs/DECISOES.md); formato dos dados em
  [`docs/dados.md`](docs/dados.md).

## Como rodar do zero

Pré-requisitos: [uv](https://docs.astral.sh/uv/) e Node.js 22.12 ou mais novo (o Vite 8 e o Vitest
exigem).

```bash
git clone https://github.com/guidesiderio/retrospectiva-spotify.git
cd retrospectiva-spotify
uv sync

# 1. Dados sintéticos + JSON de demonstração em site/public/dados/
uv run retrospectiva demo

# 2. Site em modo de desenvolvimento
cd site
npm ci
npm run dev        # http://localhost:5173
```

Outros comandos:

```bash
uv run retrospectiva sintetico --saida data/exemplo/seed7.zip --seed 7   # outro histórico inventado
uv run retrospectiva gerar --entrada caminho/my_spotify_data.zip   # grava saida/retrospectiva.json
uv run retrospectiva gerar --entrada "caminho/Spotify Extended Streaming History"   # pasta também serve
```

Testes e lint:

```bash
uv run ruff check . && uv run ruff format --check . && uv run pytest
cd site && npm run lint && npm test && npm run build
npx playwright install chromium   # só na primeira vez
npm run test:e2e   # ponta a ponta: build de produção + Playwright + axe (acessibilidade)
```

O CI (GitHub Actions) roda os três blocos: Python, site (lint, Vitest, build) e ponta a ponta.

### Com o seu histórico real

1. No site do Spotify, em Conta → Privacidade, peça o "Histórico de streaming estendido" (pode levar
   até 30 dias).
2. Quando o e-mail chegar, baixe `my_spotify_data.zip` para `data/` (a pasta está fora do git).
3. Rode o modo privado (abaixo) ou só `uv run retrospectiva gerar --entrada data/my_spotify_data.zip`
   e arraste `saida/retrospectiva.json` para o site publicado: o arquivo é lido no navegador e não
   é enviado para lugar nenhum.

### Gêneros (opcional)

O histórico do Spotify não traz gênero. Este comando busca no [MusicBrainz](https://musicbrainz.org)
(API aberta, sem conta) o gênero dos artistas mais ouvidos e guarda em `data/generos.json`:

```bash
uv run retrospectiva generos --entrada data/my_spotify_data.zip   # 200 artistas, ~8 min na 1ª vez
uv run retrospectiva gerar --entrada data/my_spotify_data.zip     # usa o cache se existir
```

- Só o **nome do artista** sai do computador; o resto do histórico não.
- Respeita o limite de 1 requisição por segundo; Ctrl+C interrompe sem perder o que já veio, e
  rodar de novo só consulta quem falta. `--limite N` muda quantos artistas.
- Se parar com "HTTP Error 503", o MusicBrainz está sobrecarregado: espere um pouco e rode de novo.
- Opcional: `MUSICBRAINZ_CONTATO=seu-email-ou-site` no ambiente entra no User-Agent, como o
  MusicBrainz recomenda.
- `gerar`, `privado` e `publicar` aceitam `--generos outro.json` e `--sem-generos`.
- Sem gêneros, o site omite a faixa "Os gêneros" e renumera as seguintes. É o caso do site
  publicado (motivo em [DECISOES](docs/DECISOES.md)).

### Comparar com o Wrapped oficial (opcional)

O Spotify não deixa baixar os números do Wrapped, então eles são digitados à mão num TOML curto:
copie [`docs/wrapped.exemplo.toml`](docs/wrapped.exemplo.toml) para `data/wrapped.toml` (fora do
git) e preencha os anos que tiver (minutos, top artistas, top músicas; tudo opcional).

```bash
uv run retrospectiva gerar --entrada data/my_spotify_data.zip   # usa data/wrapped.toml se existir
```

- A conta é refeita na **janela do Wrapped**: 1º de janeiro a 15 de novembro de cada ano (o Spotify
  não divulga o corte; `--wrapped-fim 10-31` muda). Anos que o histórico não cobre inteiros saem
  marcados como parciais.
- Para cada item do seu Wrapped, o site mostra em que posição ele ficou no ranking recalculado
  (até a 100ª), e a diferença de minutos em porcentagem.
- Nomes são comparados sem acento, caixa e espaços extras; uma música pode vir só com o nome ou
  com o artista (aí os dois precisam bater).
- `gerar` e `privado` aceitam `--wrapped outro.toml` e `--sem-wrapped`.

### Playlist das músicas que voltaram

```bash
uv run retrospectiva playlist   # lê saida/retrospectiva.json
```

Grava `saida/playlist-musicas-que-voltaram.txt` (um link `open.spotify.com/track/...` por linha)
e um `.csv` com faixa, artista e link. No Spotify para computador, crie uma playlist vazia, copie
o conteúdo do `.txt` e cole na lista com Ctrl+V. Nada é enviado ao Spotify pelo programa: criar a
playlist pela API exigiria um app de desenvolvedor com Premium (ver
[DECISOES](docs/DECISOES.md)). O site também tem o botão "Copiar links da playlist" na faixa das músicas que voltaram.

### Modo privado

```bash
uv run retrospectiva privado --entrada data/my_spotify_data.zip
```

Gera o JSON real em `privado/`, constrói o site, copia para `privado/site/` com os dados reais
e serve em `http://127.0.0.1:8000/` (só esta máquina). Por segurança, só apaga e remonta uma
pasta de destino que ele mesmo criou (marcada com `.retrospectiva-privado`) e recusa destinos
dentro de `site/`. `privado/`, `saida/`, `data/`, zips e
Parquet estão no `.gitignore`. Opções: `--porta`, `--sem-build` (usa o `site/dist` existente),
`--sem-servir` (só monta a pasta), `--fuso`, `--titular`.

### Publicar com o seu histórico

```bash
cd site && vercel link --project retrospectiva-spotify --yes && cd ..   # só na primeira vez
uv run retrospectiva publicar --entrada data/my_spotify_data.zip --titular Guilherme --sem-generos
```

Gera o JSON real numa pasta temporária, constrói o site e monta `privado/publicar/` no formato
da Build Output API da Vercel (`.vercel/output/static/`, com o JSON real no lugar da
demonstração). Depois roda `vercel deploy --prebuilt --prod`: a Vercel recebe o site pronto e
não constrói nada. O JSON real não passa pelo git. `--titular` põe "retrospectiva de ..." na
capa e no título da aba; `--sem-generos` ignora o `data/generos.json`, se existir; `--sem-deploy`
só monta a pasta. O deploy automático pelo GitHub está
desligado (`vercel.json`), para um push não trocar o site publicado.

### Publicar a demonstração

Para voltar o site à demonstração: `uv run retrospectiva demo` e depois
`cd site && vercel deploy --prod --yes`. O JSON da demonstração leva `meta.demonstracao = true`
e o site mostra a faixa "DEMONSTRAÇÃO" em todas as páginas e cartões.

## Resultados (dados sintéticos)

Os números abaixo descrevem a pessoa fictícia do gerador (estudante em Teresina, 2016 a 2026), não
alguém real. Servem para mostrar o que a retrospectiva entrega.

| Métrica | Valor |
|---|---|
| Período | 2016-03-01 a 2026-11-30 (11 anos, 3.533 dias com escuta) |
| Escutas contáveis (≥ 30 s) | 80.964 |
| Horas ouvidas | 5.982 (5.063 de música, 919 de podcast) |
| Artistas / faixas diferentes (com escuta ≥ 30 s) | 122 / 1.642 |
| Artista mais ouvido | Quarto 302 (3.211 escutas, 195 h) |
| Música que mais tempo ficou sumida | "Lua da Meia-Noite", 5 anos (2019 → 2024) |
| Gêneros mais ouvidos | indie (731 h), mpb (717 h), pop (581 h) |
| Wrapped "oficial" (inventado) × recalculado, 2022 a 2026 | 47 de 50 itens do top 5 oficial no top 5 recalculado; minutos 2,4% a 6,2% fora |
| Músicas que voltaram (playlist) | 30 |

A ingestão e as 23 análises sobre ~100 mil registros levam poucos segundos num notebook.

## Limitações

- O formato foi conferido com um único histórico real, em 2026-12-21 (`docs/dados.md`). O Spotify
  muda campos de vez em quando; confira o PDF que vem no zip se algo parecer errado.
- `ts` é o **fim** da reprodução; o início é estimado como `ts - ms_played`.
- Fuso fixo por execução (`America/Fortaleza` por padrão): viagens a outros fusos aparecem no
  horário de casa.
- Registros antigos não têm `skipped`; o pulo é inferido por `reason_end` + menos de 30 s.
- Registros com `ts` que não é uma data válida são ignorados, com um aviso da contagem.
- "Fase da vida" é o líder de cada semestre, sem saber de datas pessoais (mudança, formatura).
- Gêneros dependem do MusicBrainz: artistas pequenos ou com nome ambíguo podem ficar sem gênero
  (o site mostra a cobertura) e cada artista conta só no gênero mais votado. A busca exige nome
  idêntico (ignorando acento e caixa), então grafias diferentes não casam.
- A comparação com o Wrapped depende de números digitados e de um corte de janela estimado
  (15 de novembro); o Spotify também conta coisas que o histórico estendido pode não trazer, e
  arredonda. Diferenças de alguns por cento nos minutos são esperadas.
- A playlist sai como lista de links para colar: o programa não cria a playlist sozinho, e colar
  vários links de uma vez só funciona no app para computador.

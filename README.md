# Retrospectiva do Spotify de todos os anos

Um "Wrapped" da vida inteira, montado a partir do **histórico de streaming estendido** que o
Spotify entrega por pedido de privacidade. A ingestão e as análises rodam no DuckDB; o resultado
vira um JSON que alimenta um site estático com cara de encarte de disco.

**Site de demonstração (dados sintéticos):** https://retrospectiva-spotify.vercel.app

> Tudo o que aparece no site publicado foi inventado por um gerador que imita o formato do
> Spotify. Os dados reais nunca vão para o git nem para a Vercel: veja o [modo privado](#modo-privado).

## Pergunta que responde

*O que eu ouvi em cada fase da vida, e como isso mudou?* Em detalhe:

- artistas e músicas mais ouvidos em cada ano e no total;
- horas ouvidas por ano e por mês; mapa de calor dia da semana × hora;
- **músicas que voltaram** depois de anos sumidas;
- o artista de cada **fase** (semestres seguidos com o mesmo líder);
- estações do ano, taxa de pulo por artista, primeira vez que ouviu cada favorito;
- descobertas por ano, sessões de escuta (pausa de 30 min fecha a sessão), plataformas e podcasts.

## Arquitetura

```mermaid
flowchart LR
    Z["my_spotify_data.zip<br/>ou a pasta extraída"] --> I["ingestao.py<br/>read_json com esquema explícito,<br/>fuso America/Fortaleza,<br/>música × podcast × audiolivro"]
    S["sintetico.py<br/>gerador de 2016 a 2026<br/>(~100 mil reproduções)"] --> Z
    I --> P[("reproducoes.parquet<br/>data/processado/")]
    I --> A["analises.py<br/>18 consultas em<br/>src/retrospectiva/sql/*.sql"]
    A --> J["retrospectiva.json"]
    J -->|retrospectiva demo| D["site/public/dados/<br/>(sintético, publicado)"]
    J -->|retrospectiva privado| L["privado/site/<br/>servido em 127.0.0.1"]
    D --> V["Vite + React + TS<br/>site/ → Vercel"]
    J -.->|arrastar o arquivo| V
```

- **Python 3.12 + uv**, pacote em `src/retrospectiva/`, CLI `retrospectiva`.
- **DuckDB** lê os JSON do Spotify direto (`read_json` com esquema explícito), normaliza e roda as
  análises, uma por arquivo `.sql`.
- **Site** em `site/` (Vite 8, React 19, TypeScript 7, lint com oxlint, testes com Vitest).
  Gráficos em HTML/CSS e cartões compartilháveis desenhados em `<canvas>` (PNG 1080 × 1350).
- Decisões e motivos em [`docs/DECISOES.md`](docs/DECISOES.md); formato dos dados em
  [`docs/dados.md`](docs/dados.md).

## Como rodar do zero

Pré-requisitos: [uv](https://docs.astral.sh/uv/) e Node.js 22 ou mais novo.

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
uv run retrospectiva sintetico --saida data/exemplo/my_spotify_data.zip --seed 7
uv run retrospectiva gerar --entrada caminho/my_spotify_data.zip   # grava saida/retrospectiva.json
uv run retrospectiva gerar --entrada "caminho/Spotify Extended Streaming History"   # pasta também serve
```

Testes e lint:

```bash
uv run ruff check . && uv run ruff format --check . && uv run pytest
cd site && npm run lint && npm test && npm run build
```

### Com o seu histórico real

1. Peça o histórico estendido (passo a passo em [`PENDENCIAS-PARA-VOCE.md`](PENDENCIAS-PARA-VOCE.md)).
2. Quando o e-mail chegar, baixe `my_spotify_data.zip` para `data/` (a pasta está fora do git).
3. Rode o modo privado (abaixo) ou só `uv run retrospectiva gerar --entrada data/my_spotify_data.zip`
   e arraste `saida/retrospectiva.json` para o site publicado: o arquivo é lido no navegador e não
   é enviado para lugar nenhum.

### Modo privado

```bash
uv run retrospectiva privado --entrada data/my_spotify_data.zip
```

Gera o JSON real em `privado/`, constrói o site, copia para `privado/site/` com os dados reais
e serve em `http://127.0.0.1:8000/` (só esta máquina). `privado/`, `saida/`, `data/`, zips e
Parquet estão no `.gitignore`. Opções: `--porta`, `--sem-build` (usa o `site/dist` existente),
`--sem-servir` (só monta a pasta), `--fuso`.

### Publicar a demonstração

```bash
cd site && vercel deploy --prod --yes
```

O JSON publicado leva `meta.demonstracao = true` (o gerador põe um arquivo marcador no zip) e o
site mostra a faixa "DEMONSTRAÇÃO" em todas as páginas e cartões.

## Resultados (dados sintéticos)

Os números abaixo descrevem a pessoa fictícia do gerador (estudante em Teresina, 2016 a 2026), não
alguém real. Servem para mostrar o que a retrospectiva entrega.

| Métrica | Valor |
|---|---|
| Período | 2016-03-01 a 2026-11-30 (11 anos, 3.533 dias com escuta) |
| Escutas contáveis (≥ 30 s) | 80.964 |
| Horas ouvidas | 5.982 (5.063 de música, 919 de podcast) |
| Artistas / faixas diferentes | 122 / 1.648 |
| Artista mais ouvido | Quarto 302 (3.211 escutas, 195 h) |
| Música que mais tempo ficou sumida | "Lua da Meia-Noite", 5 anos (2019 → 2024) |

A ingestão e as 18 análises sobre ~100 mil registros levam poucos segundos num notebook.

## Limitações

- **O histórico real ainda não foi testado**: tudo foi validado com dados sintéticos fiéis ao
  formato documentado. O Spotify muda campos de vez em quando; confira o PDF
  `Read Me First - Extended Streaming History.pdf` que vem no zip e ajuste `docs/dados.md`.
- `ts` é o **fim** da reprodução; o início é estimado como `ts - ms_played`.
- Fuso fixo por execução (`America/Fortaleza` por padrão): viagens a outros fusos aparecem no
  horário de casa.
- Registros antigos não têm `skipped`; o pulo é inferido por `reason_end` + menos de 30 s.
- "Fase da vida" é o líder de cada semestre, sem saber de datas pessoais (mudança, formatura).
- Sem gêneros musicais: o histórico não traz gênero. Veja a ideia de enriquecimento em
  [`docs/DECISOES.md`](docs/DECISOES.md).

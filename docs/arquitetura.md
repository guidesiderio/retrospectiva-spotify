# Arquitetura

O pacote Python (`src/retrospectiva/`) lê o histórico, roda as análises no DuckDB e grava um único
JSON. O site estático (`site/`) só lê esse JSON.

```mermaid
flowchart LR
    Z["my_spotify_data.zip<br/>ou a pasta extraída"] --> I["ingestao.py<br/>read_json com esquema explícito,<br/>fuso America/Fortaleza,<br/>música × podcast × audiolivro"]
    S["sintetico.py<br/>gerador de 2016 a 2026<br/>(~100 mil reproduções)"] --> Z
    I --> P[("reproducoes.parquet<br/>data/processado/")]
    I --> A["analises.py<br/>24 consultas em<br/>src/retrospectiva/sql/*.sql"]
    W[("data/wrapped.toml<br/>Wrapped oficial digitado")] --> WP["wrapped.py<br/>janela 1º/jan a 15/nov,<br/>compara rankings e minutos"]
    S -.->|Wrapped inventado| WE[("data/exemplo/wrapped.toml")]
    WE --> WP
    A --> WP
    WP --> J
    I -->|artistas mais ouvidos| M["generos.py (opcional)<br/>MusicBrainz, 1 req/s<br/>(só o nome do artista)"]
    M --> C[("data/generos.json<br/>cache")]
    S -.->|gêneros inventados| CE[("data/exemplo/generos.json")]
    CE --> A
    C --> A
    A --> J["retrospectiva.json"]
    J -->|retrospectiva demo| D["site/public/dados/<br/>(sintético, no git)"]
    J -->|retrospectiva privado| L["privado/site/<br/>servido em 127.0.0.1"]
    J -->|retrospectiva publicar| V["privado/publicar/<br/>→ Vercel, sem passar pelo git"]
    J -->|retrospectiva playlist| PL["links .txt + .csv<br/>para colar no Spotify"]
    J -.->|abrir o arquivo no site| N["navegador do visitante"]
```

- **Dados:** Python 3.12 ou mais novo, com uv. O DuckDB lê os JSON do Spotify direto, e cada
  análise é um arquivo `.sql`. A ingestão e as análises de ~100 mil registros levam poucos segundos
  num notebook.
- **Site:** Vite, React e TypeScript. Os gráficos são HTML/CSS, e os cartões compartilháveis são
  desenhados em `<canvas>` (PNG de 1080 × 1350).
- **CI:** o GitHub Actions roda três blocos: Python, site (lint, Vitest e build) e ponta a ponta
  (Playwright e axe, com o build de produção).

Os motivos estão em [DECISOES.md](DECISOES.md), e o formato dos dados em [dados.md](dados.md).

## Números da demonstração

São da pessoa fictícia do gerador (estudante em Teresina, 2016 a 2026) e saem iguais a cada
`retrospectiva demo`.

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

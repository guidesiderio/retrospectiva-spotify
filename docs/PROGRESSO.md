# Progresso

Entradas mais recentes no topo.

## 2026-12-10 02:07 — sessão: deploy, README e gêneros

**Encontrado ao começar:** a sessão anterior (2026-12-09) entregou estrutura, gerador sintético,
ingestão, 18 análises, CLI, site e modo privado, e já tinha publicado na Vercel, mas parou sem
marcar o plano, sem README e sem entrada neste diário. Nada ficou sem commit.

**Feito:**
- Plano atualizado com o que já estava pronto (site, modo privado).
- Deploy de produção conferido e refeito: https://retrospectiva-spotify.vercel.app (público,
  com a faixa "DEMONSTRAÇÃO" e `meta.demonstracao = true`).
- `README.md` completo (pergunta, arquitetura em Mermaid, como rodar do zero, resultados com os
  dados sintéticos, limitações) e `PENDENCIAS-PARA-VOCE.md` com o passo a passo para pedir o
  histórico estendido e rodar com ele.
- Extra de gêneros: a API do Spotify exige app de desenvolvedor com Premium desde 2026-02, então
  o enriquecimento usa o MusicBrainz (sem conta). Novo comando `retrospectiva generos` (cache em
  `data/generos.json`, 1 req/s, nova tentativa em 503, Ctrl+C sem perder progresso), análises
  `generos_por_ano` e `generos_geral` com cobertura, gêneros sintéticos na demonstração e a faixa
  06 "Os gêneros" no site (barras por ano com top 6 + "outros", ranking da vida inteira).
  Conferido de verdade contra a API com artistas públicos (Caetano Veloso, Luiz Gonzaga...).
- Revisão por subagente: corrigidos a cobertura inflada (anos sem gênero sumiam), divisão por
  zero, erro 4xx que travava a fila, falha de rede sem nova tentativa, traceback no Ctrl+C e cache
  malformado; a parte sem gênero aparece tracejada nas barras.
- Testes: 54 em Python, 29 no site; lint limpo.

**Pela metade:** nada.

**Próximo passo:** depende do Guilherme pedir o histórico (até 30 dias). Quando chegar, rodar
`retrospectiva generos` e `retrospectiva privado` e conferir o PDF do Spotify contra
`docs/dados.md`. Ideias em "Melhorias futuras" do plano (comparar com os Wrapped oficiais,
playlist das músicas que voltaram).

## 2026-12-09 — criação

Repositório criado pela fábrica de projetos com o plano inicial. Nenhum código ainda.

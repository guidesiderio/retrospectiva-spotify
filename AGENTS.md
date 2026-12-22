# Retrospectiva do Spotify de todos os anos

CLI em Python e DuckDB que transforma o histórico estendido do Spotify num JSON, mais um site estático
(`site/`) que o exibe. O projeto está concluído: só entra correção do que quebrou (escopo em
`docs/PLANO.md`).

## Comandos

```bash
uv sync                                                 # instalar (Python)
uv run ruff check . && uv run ruff format --check .
uv run pytest
uv run pytest tests/test_wrapped.py -k fim              # um teste só

cd site
npm ci
npm run lint && npm test && npm run build
npx vitest run -t "parte do nome"                       # um teste só
npm run test:e2e                                        # faz o build e sobe o servidor sozinho
npx playwright test site.spec.ts -g "Celular"           # um teste só
```

## Dados reais e publicação

- O JSON real e qualquer dado do histórico real nunca entram no git: o repositório é público. Em testes
  e docs, use o gerador sintético. Só `retrospectiva demo` deve escrever em `site/public/dados/`.
- Push na `main` dispara só o CI. O deploy automático está desligado de propósito no `vercel.json`,
  porque publicaria a demonstração no lugar do site real. `vercel deploy` a partir de `site/` tem o
  mesmo efeito.
- Para republicar: `uv run retrospectiva publicar --entrada data/my_spotify_data.zip --titular Guilherme --sem-generos`.
  Sem `--sem-generos`, a busca parcial em `data/generos.json` entraria sozinha no site.
- A busca de gêneros no MusicBrainz foi abandonada (serviço instável, cobertura baixa). O comando
  `generos` continua opcional; não o proponha como próximo passo.

## Armadilhas

- O site publicado aponta para `README.md#como-rodar-do-zero`: não renomeie esse título.
- Rankings contam só escutas de 30 s ou mais, a régua do Spotify; horas somam tudo. Não unifique.
- `ts` é o fim da reprodução. Calcule o início em UTC e só depois converta o fuso, senão erra 1 h em
  fusos com horário de verão.
- DuckDB 2.0: relações não têm `fetchone()`; use `con.sql(...).fetchall()`.
- O lint do site é oxlint porque o `typescript-eslint` não aceitava o TypeScript 7.

Textos, commits e interface em português do Brasil; datas em AAAA-MM-DD. Decisões técnicas novas vão
para `docs/DECISOES.md`, com o motivo.

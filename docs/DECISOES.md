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

- **Escuta contável:** música com 30 s ou mais (régua do Spotify). Rankings contam escutas; horas somam tudo.
- **Pulo:** `skipped = true`; se `skipped` for nulo (registros antigos), `reason_end` em `fwdbtn`/`backbtn` com menos de 30 s.
- **Sessão:** nova sessão após mais de 30 minutos sem nada tocando (inclui podcasts).
- **Fase da vida:** o artista mais ouvido de cada semestre; semestres seguidos com o mesmo líder viram uma fase. Escolhido por não depender de datas pessoais (formatura, mudança) que o código não sabe.
- **Hora e dia** saem do início da reprodução (`ts` é o fim) no fuso `America/Fortaleza`.

## 2026-12-09 — Marcador de dados sintéticos

- **Decisão:** o zip do gerador leva `LEIA-ME-SINTETICO.txt`; a CLI marca `meta.demonstracao = true` no JSON quando o encontra, e o site mostra o aviso de demonstração.
- **Motivo:** impede que o site publicado com dados de exemplo pareça real, e que um JSON real seja confundido com demonstração.
- **Saídas:** `retrospectiva gerar` grava por padrão em `saida/` (fora do git); só `retrospectiva demo` escreve em `site/public/dados/`, que é publicado.

## 2026-12-09 — DuckDB 2.0

- O pacote instalado é o DuckDB 2.0.1. Na API Python 2.0, relações não têm mais `fetchone()`; use `con.sql(...).fetchall()` ou `con.execute(...).fetchone()` sem deixar resultados pendentes na conexão.

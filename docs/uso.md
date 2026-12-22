# Guia de uso

Complementa o [README](../README.md), que mostra como instalar e rodar com o seu histórico. Rode os
comandos na raiz do projeto. `uv run retrospectiva <comando> --help` lista todas as opções.

## Gerar o JSON

```bash
uv run retrospectiva gerar --entrada data/my_spotify_data.zip
uv run retrospectiva gerar --entrada "caminho/Spotify Extended Streaming History"   # pasta também serve
```

Grava `saida/retrospectiva.json`. Registros com `ts` que não é uma data válida são ignorados, com um
aviso da contagem.

## Modo privado

```bash
uv run retrospectiva privado --entrada data/my_spotify_data.zip
```

Gera o JSON real em `privado/`, constrói o site, copia para `privado/site/` com os dados reais e
serve em http://127.0.0.1:8000 (só esta máquina).

- Opções: `--porta`, `--sem-build` (usa o `site/dist` existente), `--sem-servir` (só monta a pasta),
  `--fuso` e `--titular` (nome mostrado no site).
- O comando só apaga e remonta uma pasta de destino que ele mesmo criou, marcada com
  `.retrospectiva-privado`, e recusa destinos dentro de `site/`.
- `privado/`, `saida/`, `data/`, zips e Parquet estão no `.gitignore`.

## Playlist das músicas que voltaram

```bash
uv run retrospectiva playlist   # lê saida/retrospectiva.json
```

Grava `saida/playlist-musicas-que-voltaram.txt` (um link por linha) e um `.csv` com faixa, artista e
link. No Spotify para computador, crie uma playlist vazia, copie o conteúdo do `.txt` e cole na lista
com Ctrl+V. No celular não dá para colar vários links de uma vez. O site tem o botão "Copiar links da
playlist", que faz o mesmo.

O programa não envia nada ao Spotify nem cria a playlist sozinho
([motivo](DECISOES.md#2026-12-10--playlist-das-músicas-que-voltaram-como-links-para-colar)).

## Comparar com o Wrapped oficial (opcional)

O Spotify não deixa baixar os números do Wrapped, então eles são digitados à mão. Copie
[`wrapped.exemplo.toml`](wrapped.exemplo.toml) para `data/wrapped.toml` (fora do git), apague os anos
de exemplo e preencha os que tiver. O próprio arquivo explica onde achar os números. `gerar`,
`privado` e `publicar` usam `data/wrapped.toml` sozinhos quando ele existe.

- A conta é refeita de 1º de janeiro a 15 de novembro de cada ano. `--wrapped-fim 10-31` muda o corte.
- Anos que o histórico não cobre inteiros saem marcados como parciais.
- Para cada item do seu Wrapped, o site mostra a posição dele no ranking recalculado (até a 100ª) e a
  diferença de minutos em porcentagem. O Spotify arredonda e pode contar coisas que o histórico
  estendido não traz.
- Nomes são comparados sem acento, caixa e espaços extras. Uma música pode vir só com o nome ou com o
  artista; nesse caso, os dois precisam bater.
- `--wrapped outro.toml` usa outro arquivo, e `--sem-wrapped` ignora a comparação.

## Gêneros (opcional)

O histórico do Spotify não traz gênero. Este comando busca no [MusicBrainz](https://musicbrainz.org)
(API aberta, sem conta) o gênero dos artistas mais ouvidos e guarda em `data/generos.json`:

```bash
uv run retrospectiva generos --entrada data/my_spotify_data.zip   # 200 artistas, ~8 min na 1ª vez
uv run retrospectiva gerar --entrada data/my_spotify_data.zip     # usa o cache se existir
```

O site publicado não usa gêneros: o serviço estava instável e a busca foi abandonada
([motivo](DECISOES.md#2026-12-22--site-publicado-sem-gêneros)). Sem eles, o site omite a faixa e
renumera as seguintes.

- Só o nome do artista sai do computador.
- O limite é de 1 requisição por segundo. Ctrl+C interrompe sem perder o que já veio, e rodar de novo
  só consulta quem falta. `--limite N` muda quantos artistas.
- "HTTP Error 503" quer dizer que o MusicBrainz está sobrecarregado: espere e rode de novo.
- `MUSICBRAINZ_CONTATO=seu-email-ou-site` no ambiente entra no User-Agent, como o MusicBrainz
  recomenda (opcional).
- Artistas pequenos, com nome ambíguo ou com grafia diferente podem ficar sem gênero; o site mostra a
  cobertura. Cada artista conta só no gênero mais votado.
- `gerar`, `privado` e `publicar` aceitam `--generos outro.json` e `--sem-generos`.

## Publicar o site com o seu histórico

Precisa da Vercel CLI com login feito. O site fica público, com todas as análises.

```bash
cd site && vercel link --project retrospectiva-spotify --yes && cd ..   # só na primeira vez; use o nome do seu projeto
uv run retrospectiva publicar --entrada data/my_spotify_data.zip --titular SeuNome --sem-generos
```

O comando gera o JSON real numa pasta temporária, constrói o site, monta `privado/publicar/` com o
JSON real no lugar da demonstração e roda `vercel deploy --prebuilt --prod`. A Vercel recebe o site
pronto, e o JSON real não passa pelo git.

- `--titular` põe "retrospectiva de ..." na capa e no título da aba.
- `--sem-generos` ignora o `data/generos.json`, se existir. Sem essa opção, uma busca incompleta
  entraria no site.
- `--sem-deploy` só monta a pasta.
- O deploy automático pelo GitHub está desligado no `vercel.json`, para um push não trocar o site
  publicado.

## Demonstração

```bash
uv run retrospectiva demo                                                # refaz o JSON do site
uv run retrospectiva sintetico --saida data/exemplo/seed7.zip --seed 7   # outro histórico inventado
```

`demo` regrava `site/public/dados/retrospectiva.json`, que está no git. Esse JSON leva
`meta.demonstracao = true`, e o site mostra a faixa "DEMONSTRAÇÃO" nas páginas e nos cartões.

Para o site publicado voltar à demonstração, rode `demo` e depois `cd site && vercel deploy --prod --yes`.

# Pendências para o Guilherme

Só o que depende dele, com passo a passo. Itens resolvidos saem daqui.

## 1. Ver a sua retrospectiva real (já gerada em 2026-12-21)

O histórico chegou e já rodou: o zip está em `data/my_spotify_data.zip` (e uma cópia em
Downloads). Para abrir de novo, ou regerar depois de anotar o Wrapped ou buscar os gêneros:

Pré-requisitos no computador: [uv](https://docs.astral.sh/uv/) e Node.js 22.12 ou mais novo
(o Node só é necessário para o `privado` montar o site). Na pasta do projeto:

```bash
uv sync
mkdir data   # se ainda não existir
# copie o my_spotify_data.zip para data/
uv run retrospectiva privado --entrada data/my_spotify_data.zip
```

Isso gera a retrospectiva real e abre em http://127.0.0.1:8000/ (só no seu computador). Nada vai
para o GitHub nem para a Vercel: `data/`, `privado/`, `saida/` e qualquer `.zip` estão no
`.gitignore`.

Alternativa sem Node.js: `uv run retrospectiva gerar --entrada data/my_spotify_data.zip` e arraste
o `saida/retrospectiva.json` para https://retrospectiva-spotify.vercel.app (botão "Meus dados").
O arquivo é lido no navegador e não é enviado.

Para ver também os gêneros (opcional, uns 8 minutos na primeira vez, só os nomes dos artistas vão
para o MusicBrainz), rode antes do `privado`:

```bash
uv run retrospectiva generos --entrada data/my_spotify_data.zip
```

O formato do arquivo já foi conferido com o PDF (`docs/dados.md`, 2026-12-21).

## 2. Anotar os números dos seus Wrapped (opcional, dá para fazer já)

**Por quê:** a faixa "Você × Wrapped" do site compara o Wrapped oficial com a conta refeita a
partir do histórico. O Spotify não deixa baixar o Wrapped, então os números precisam ser copiados
à mão. O Wrapped 2026 está no app agora (dezembro); vale anotar antes que saia do ar.

1. Copie `docs/wrapped.exemplo.toml` para `data/wrapped.toml`.
2. Para cada ano que conseguir, anote numa seção `[AAAA]`: `minutos` (cartão "Minutos ouvidos"),
   `artistas` e `musicas` (os top 5, na ordem). Anos antigos: procure a playlist "Suas músicas
   favoritas de AAAA" na sua biblioteca, ou prints antigos. Tudo é opcional.
3. Quando rodar o `gerar` ou o `privado` do item 1, o arquivo é lido sozinho. Se algo estiver
   errado no arquivo, a mensagem diz o ano e o campo.

## 3. Decidir se quer publicar a sua retrospectiva real (opcional)

Hoje só a demonstração é publicada. Se quiser um link com os seus dados de verdade, decida onde
(projeto separado na Vercel, com ou sem senha) e registre aqui; nenhuma sessão vai publicar dado
pessoal sem essa decisão.


## 4. Terminar os gêneros e republicar (quando o MusicBrainz estiver estável)

Em 2026-12-21 o MusicBrainz estava instável (erros 500 e 503) e a busca foi interrompida com 10
dos 200 artistas no cache (`data/generos.json`, que é mantido). Para retomar de onde parou e
publicar com os gêneros, peça numa sessão "roda os gêneros e publica" ou rode:

```bash
uv run retrospectiva generos --entrada data/my_spotify_data.zip
uv run retrospectiva publicar --entrada data/my_spotify_data.zip --titular Guilherme
```

Se o primeiro comando parar com "Erro: HTTP Error 503", é o MusicBrainz sobrecarregado: espere e
rode de novo. Para ver se ele está estável, abra https://musicbrainz.org (página lenta ou com erro
é sinal para esperar).

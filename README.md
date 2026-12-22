# Retrospectiva do Spotify de todos os anos

Um "Wrapped" da vida inteira, para quem quer ver o que ouviu em cada fase e como isso mudou. O
programa lê o **histórico de streaming estendido**, que o Spotify entrega a quem pede, analisa tudo
no seu computador com DuckDB e gera um arquivo JSON que o site transforma em retrospectiva.

**Site no ar:** https://retrospectiva-spotify.vercel.app

O site abre com o histórico real do Guilherme, autor do projeto. Em "Toque o seu disco", no fim da
página, você pode abrir o seu: o arquivo é lido no navegador e não é enviado. Este repositório só
tem dados sintéticos.

## O que mostra

- Artistas e músicas mais ouvidos em cada ano e no total.
- Horas por ano e por mês, e mapa de calor de dia da semana × hora.
- Músicas que voltaram depois de anos sumidas, com links para montar uma playlist.
- O artista de cada fase: semestres seguidos com o mesmo líder.
- Descobertas, estações do ano, músicas puladas, sessões de escuta, plataformas e podcasts.
- Comparação com o Wrapped oficial, se você digitar os números dele (opcional).
- Cartões em PNG para compartilhar.

Na demonstração, uma pessoa fictícia ouve 5.982 horas entre 2016 e 2026. O artista mais ouvido é
"Quarto 302" (195 horas), e "Lua da Meia-Noite" volta depois de 5 anos sem tocar.

## Como rodar do zero

Você precisa do [uv](https://docs.astral.sh/uv/) e do Node.js 22.12 ou mais novo. Para ver a
demonstração:

```bash
git clone https://github.com/guidesiderio/retrospectiva-spotify.git
cd retrospectiva-spotify
uv sync
cd site
npm ci
npm run dev        # http://localhost:5173
```

### Com o seu histórico

1. No site do Spotify, em Conta → Privacidade, peça o "Histórico de streaming estendido". Pode
   levar até 30 dias.
2. Baixe o `my_spotify_data.zip` para a pasta `data/` do projeto, que fica fora do git.
3. Na raiz do projeto, rode:

   ```bash
   uv run retrospectiva privado --entrada data/my_spotify_data.zip
   ```

O comando monta o site com os seus dados e o serve em http://127.0.0.1:8000, só para a sua máquina.
Para gerar apenas o arquivo e abri-lo no site publicado, troque `privado` por `gerar`: o resultado
fica em `saida/retrospectiva.json`.

O [guia de uso](docs/uso.md) explica a playlist, a comparação com o Wrapped, os gêneros e como
publicar o seu site.

## Testes

```bash
uv run ruff check . && uv run ruff format --check . && uv run pytest

cd site
npm run lint && npm test && npm run build
npx playwright install chromium   # só na primeira vez
npm run test:e2e
```

## Limitações

- O formato foi conferido com um único histórico real, em 2026-12-21. O Spotify pode mudar campos;
  se algo parecer errado, compare o PDF que vem no zip com o [formato documentado](docs/dados.md).
- Rankings contam músicas tocadas por 30 segundos ou mais. As horas somam tudo.
- O Spotify registra o fim de cada reprodução; o início é calculado pela duração tocada.
- O fuso é um só para todo o histórico (`America/Fortaleza`, ou o que você passar em `--fuso`).
  O que você ouviu em viagens aparece no horário de casa.
- Registros antigos podem não dizer se a música foi pulada. Nesse caso, o pulo é inferido.
- As fases saem só do artista líder de cada semestre, sem saber de mudanças ou formaturas.
- O Spotify não divulga até que dia o Wrapped conta. A comparação usa 15 de novembro, então
  diferenças de alguns por cento nos minutos são esperadas.

## Mais detalhes

[Arquitetura](docs/arquitetura.md) · [Formato dos dados](docs/dados.md) ·
[Decisões técnicas](docs/DECISOES.md)

## Licença

[MIT](LICENSE).

# Pendências para o Guilherme

Só o que depende dele, com passo a passo. Itens resolvidos saem daqui.

## Anotar os números dos seus Wrapped (opcional)

**Por quê:** a faixa "Guilherme × Wrapped" do site compara o Wrapped oficial com a conta refeita a
partir do histórico. O Spotify não deixa baixar o Wrapped, então os números precisam ser copiados
à mão. O Wrapped 2026 está no app agora (dezembro); vale anotar antes que saia do ar.

1. Copie `docs/wrapped.exemplo.toml` para `data/wrapped.toml` (fora do git) e apague os anos de
   exemplo.
2. Para cada ano que conseguir, anote numa seção `[AAAA]`: `minutos` (cartão "Minutos ouvidos"),
   `artistas` e `musicas` (os top 5, na ordem). Anos antigos: procure a playlist "Suas músicas
   favoritas de AAAA" na sua biblioteca, ou prints antigos. Tudo é opcional.
3. Republique o site, na pasta do projeto:

   ```bash
   uv run retrospectiva publicar --entrada data/my_spotify_data.zip --titular Guilherme --sem-generos
   ```

O `data/wrapped.toml` é lido sozinho; se algo estiver errado nele, a mensagem diz o ano e o campo.
Mantenha o `--sem-generos`: sem ele, a busca parcial de gêneros que ficou em `data/generos.json`
entraria no site.

# Progresso

Entradas mais recentes no topo.

## 2026-12-22 — projeto encerrado sem os gêneros

Por decisão do Guilherme, o site publicado fica sem gêneros. O MusicBrainz estava lento e instável
(erros 503 seguidos): a busca foi interrompida com 32 dos 200 artistas consultados, 10 deles sem
gênero. O comando `retrospectiva generos` continua no código como opcional.

- Site: sem gêneros no arquivo, a faixa "Os gêneros" não aparece e as seguintes são renumeradas
  (14 faixas em vez de 15). Com gêneros, como na demonstração, nada muda. Dois testes de ponta a
  ponta novos, um para cada caso.
- Site republicado com `publicar --sem-generos`, para a busca parcial não entrar.
- `PENDENCIAS-PARA-VOCE.md` só tem o Wrapped, que é opcional; README e PLANO corrigidos onde
  ainda diziam que o histórico real não tinha chegado ou sido testado.

## 2026-12-21 — texto da faixa "Você × Wrapped" com titular

Com `meta.titular`, a faixa fala do dono em vez de falar com o leitor: "Guilherme × Wrapped",
"O Wrapped de Guilherme", "do histórico de Guilherme", e sem as instruções de anotar
`data/wrapped.toml` (o visitante só lê que o oficial daquele ano não foi anotado). Sem titular
(demonstração ou JSON do visitante) nada muda. Revisão por subagente: 5 ajustes pequenos
aplicados. 45 testes no site e 8 de ponta a ponta passando; site republicado com `publicar`.

## 2026-12-21 — site em produção com a retrospectiva real (PRO-70)

Pedido do Guilherme: o site publicado abre com a retrospectiva dele, para mandar o link a outras
pessoas, mantendo a opção de cada um abrir a própria. Escopo reaberto com o ok dele (o item
saiu de "fora do escopo").

- Novo comando `retrospectiva publicar` (JSON real numa pasta temporária, depois
  `privado/publicar/.vercel/output/` e `vercel deploy --prebuilt --prod`). O JSON real não passa
  pelo git. `vercel.json` desliga o deploy automático pelo GitHub, que falhava desde 2026-12-10
  (o site em produção era de um deploy da CLI).
- `meta.titular` (`--titular`): "retrospectiva de Guilherme" na capa e no título da aba, e um
  convite em "Toque o seu disco" com o link para o README. Quando o visitante abre o próprio
  JSON, o convite some.
- Revisão independente: 2 problemas corrigidos (o JSON real era gravado antes de validar o
  destino, podendo ficar fora do `.gitignore`; o `--dist` não era protegido) e 3 ajustes.
- 116 testes em Python, 43 no site e 8 de ponta a ponta passando. Produção conferida no
  navegador: capa com o titular, dados reais, sem erros no console; o marcador da pasta não é
  publicado.

## 2026-12-21 — projeto concluído

Com o ok do Guilherme, projeto marcado como `Completed` no Linear e `STATUS` como `CONCLUIDO`. Daqui em diante só entra manutenção (algo que quebrou).

## 2026-12-21 — repositório público (PRO-16)

Varredura antes de abrir o repositório: todas as versões de todos os arquivos do histórico (218
blobs) e as mensagens de commit. Nenhuma chave (OpenAI, GitHub, AWS, Vercel, JWT, URL de
Postgres, chave privada, atribuições `api_key=`/`token=`/`senha=`), nenhum e-mail pessoal, só os
IPs `127.0.0.1` e `203.0.113.9` (faixa de documentação, num teste). Nenhum zip, Parquet,
`data/` ou `privado/` entrou no git. Os 300 artistas e as 300 faixas mais ouvidos do histórico
real, os IDs de dispositivo e os URIs de faixa reais não aparecem em nenhum arquivo. Depois disso,
`gh repo edit --visibility public`, conferido com acesso anônimo à API do GitHub. README sem o
aviso de repositório privado.

## 2026-12-21 — histórico real (PRO-14 e PRO-15)

O e-mail do Spotify chegou em 2026-12-19. A pedido do Guilherme, o agente abriu o link do e-mail no
Chrome dele (já logado no Spotify), o `my_spotify_data.zip` (6,9 MB) foi baixado e copiado para
`data/` (fora do git).

- **PRO-14:** `retrospectiva gerar` e `privado --sem-servir` rodaram de primeira com o arquivo
  real: 62.886 escutas, 3.221 h, 4.588 artistas, de 2017-11 a 2026-12. Site privado montado em
  `privado/site` e conferido no navegador local (sem erros no console). Nada foi publicado.
  A pasta `privado/site` antiga (build de 2026-12-09 com dados sintéticos, sem o marcador) foi
  apagada para o `privado` poder montar a nova.
- **PRO-15:** o formato bate com `docs/dados.md`; diferenças anotadas lá (nomes de arquivo só com
  o ano, PDF renomeado, `offline` às vezes nulo, sem `username`). Único ajuste no código: `tizen`,
  `webos` e `roku` viram TV/Console e `web_player ...` vira Web. Dois testes novos; 112 testes
  passando. A demonstração pública não muda.
- Gêneros (MusicBrainz) e Wrapped digitado não foram rodados: são opcionais e dependem do
  Guilherme (o primeiro envia nomes de artistas a um serviço externo).

## 2026-12-10 20:40 — fechamento da fábrica

A fábrica de projetos foi encerrada a pedido do Guilherme. O supervisor tinha parado às 17:50 com sessões cortadas pelo limite de uso; o trabalho que ficou sem commit foi conferido (testes e lint passando) e commitado na sessão de fechamento. Não há mais sessões automáticas.

- Commitada a análise `artistas_por_ano` (além do top 10) com teste. 54+ testes em Python e 42 no site passando.

## 2026-12-10 07:00 — revisão independente

**Como revisei:** segui o README do zero (uv sync, ruff, pytest, `demo`, `gerar`, `privado
--sem-build --sem-servir`, `npm ci`, lint, Vitest, build, `npm run dev`), conferi o deploy e cada
número do README contra o JSON, e rodei três revisores em paralelo (Python/SQL, site, segurança e
documentação). Tudo funcionava e os números batiam; os problemas estavam nos casos de borda.

**Corrigido (com testes):**
- **Grave:** `retrospectiva privado --destino site` apagava o código-fonte do site (bastava a pasta
  ter `index.html`). Agora só apaga pastas com o marcador `.retrospectiva-privado` e recusa destinos
  que se sobrepõem a `site/` ou ao `dist`.
- Um `ts` com fração de segundo (ou inválido) derrubava a ingestão inteira; agora é lido com
  `try_cast` e os inválidos são descartados com aviso. Histórico vazio, fuso desconhecido
  (`--fuso Fortaleza`) e JSON malformado davam traceback; agora dão "Erro:" com mensagem clara.
- Sessões: com reproduções sobrepostas (podcast com música por cima) uma sessão nascia dentro de
  outra; a pausa agora é medida contra o maior fim anterior. O artista principal da sessão saía de
  `mode()` com empate aleatório, e o JSON da demonstração mudava a cada `demo`; agora é
  reproduzível.
- Início da reprodução calculado em UTC (antes errava 1 h em fusos com horário de verão); `fonte`
  (áudio/vídeo) vem do nome do arquivo, não do caminho; fases não quebram num semestre sem escuta.
- Artistas e faixas diferentes passam a contar só escutas ≥ 30 s, como os rankings e as
  descobertas (faixas da demonstração: 1.648 → 1.642; README atualizado).
- Gêneros: um 403/401/5xx do MusicBrainz marcava os 200 artistas como "sem gênero" para sempre;
  agora só 400/404 ficam no cache e os demais interrompem a rodada.
- `demo` gravava o Parquet em `data/processado/`, por cima do Parquet do histórico real; agora usa
  `data/exemplo/`.
- Site: eixo de anos de "As fases" desalinhado com número ímpar de semestres; contraste do laranja
  (botões e fase do ano) e dos números de ranking abaixo de 4,5:1; validação do JSON aberto
  (`analises: null`, números inválidos → "NaN horas"); "1 anos" e "2026–2026" na capa e no cartão;
  nomes longos sem espaço estouravam a largura no celular; decimais com ponto; "100%" de cobertura
  inventado em arquivos antigos; mensagem errada quando o MusicBrainz não acha nenhum artista;
  listas vazias sem aviso; blocos de fase inacessíveis por teclado; botão "Voltar à demonstração"
  que no modo privado recarrega os dados reais.
- CI com `permissions: contents: read`; README com Node 22.12+, aviso de repositório privado,
  `vercel link` para publicar de um clone novo, exemplo de `sintetico` que não sobrescreve o zip da
  demo, diagrama com a seta da ingestão para `generos.py`; pré-requisitos nas pendências.
- Testes: 67 em Python (eram 54) e 32 no site (eram 29). Demonstração regerada e republicada.

**Não corrigido (baixo risco, registrado):** extração do zip sem limite de tamanho (a entrada é o
arquivo do próprio usuário); site sem cabeçalhos de segurança extras (CSP etc.) e com Google Fonts;
o servidor do modo privado lista diretórios (só escuta em 127.0.0.1).

**Plano:** todos os itens marcados conferem com o que existe. **Pendências:** completas; só
dependem do Guilherme (pedir o histórico, rodar com ele, decidir se publica a versão real).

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

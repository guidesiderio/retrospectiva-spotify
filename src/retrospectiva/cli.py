"""Linha de comando: `retrospectiva gerar | sintetico | demo | generos | privado | playlist`."""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
import tempfile
import time
import zipfile
from datetime import datetime
from pathlib import Path

import duckdb

from retrospectiva import FUSO_PADRAO, __version__
from retrospectiva.analises import preparar, ranking_wrapped, rodar, rodar_todas
from retrospectiva.generos import (
    CACHE_PADRAO,
    INTERVALO_S,
    cache_sintetico,
    enriquecer,
    genero_principal,
    gravar_cache,
    ler_cache,
    precisa_consultar,
)
from retrospectiva.ingestao import carregar, exportar_parquet
from retrospectiva.privado import (
    DESTINO_PADRAO,
    DIST_PADRAO,
    PROJETO_VERCEL,
    PUBLICAR_PADRAO,
    construir_site,
    enviar_vercel,
    montar_publicacao,
    montar_site_privado,
    servir,
    validar_destino,
)
from retrospectiva.sintetico import generos_sinteticos, gerar_zip
from retrospectiva.wrapped import (
    ARQUIVO_PADRAO as WRAPPED_PADRAO,
)
from retrospectiva.wrapped import (
    FIM_PADRAO as WRAPPED_FIM_PADRAO,
)
from retrospectiva.wrapped import (
    gravar_wrapped_sintetico,
    ler_wrapped,
    resumo_comparacao,
    validar_fim,
    wrapped_sintetico,
)

MARCADOR_SINTETICO = "LEIA-ME-SINTETICO.txt"
SAIDA_PADRAO = Path("saida/retrospectiva.json")
PARQUET_PADRAO = Path("data/processado/reproducoes.parquet")
ZIP_EXEMPLO = Path("data/exemplo/my_spotify_data.zip")
JSON_SITE = Path("site/public/dados/retrospectiva.json")
JSON_PRIVADO = Path("privado/retrospectiva.json")
GENEROS_EXEMPLO = Path("data/exemplo/generos.json")
WRAPPED_EXEMPLO = Path("data/exemplo/wrapped.toml")
PLAYLIST_PADRAO = Path("saida/playlist-musicas-que-voltaram.txt")
# A demonstração grava o Parquet à parte para não sobrescrever o do histórico real.
PARQUET_EXEMPLO = Path("data/exemplo/reproducoes.parquet")
LIMITE_GENEROS = 200


def eh_sintetico(entrada: Path) -> bool:
    """Os zips do gerador levam um arquivo marcador; os do Spotify, não."""
    if entrada.is_file() and zipfile.is_zipfile(entrada):
        with zipfile.ZipFile(entrada) as zf:
            return any(n.endswith(MARCADOR_SINTETICO) for n in zf.namelist())
    if entrada.is_dir():
        return any(entrada.rglob(MARCADOR_SINTETICO))
    return False


def resolver_generos(caminho: Path | None, desligar: bool = False) -> Path | None:
    """Cache de gêneros a usar: o informado, senão `data/generos.json` se existir."""
    if desligar:
        return None
    if caminho is not None:
        if not caminho.exists():
            raise FileNotFoundError(f"Cache de gêneros não encontrado: {caminho}")
        return caminho
    return CACHE_PADRAO if CACHE_PADRAO.exists() else None


def resolver_wrapped(caminho: Path | None, desligar: bool = False) -> Path | None:
    """Wrapped oficial a usar: o informado, senão `data/wrapped.toml` se existir."""
    if desligar:
        return None
    if caminho is not None:
        if not caminho.exists():
            raise FileNotFoundError(f"Arquivo do Wrapped oficial não encontrado: {caminho}")
        return caminho
    return WRAPPED_PADRAO if WRAPPED_PADRAO.exists() else None


def gerar(
    entrada: Path,
    saida: Path = SAIDA_PADRAO,
    parquet: Path | None = PARQUET_PADRAO,
    fuso: str = FUSO_PADRAO,
    generos: Path | None = None,
    wrapped: Path | None = None,
    wrapped_fim: str = WRAPPED_FIM_PADRAO,
    titular: str | None = None,
) -> dict:
    """Ingestão + análises + exportação do JSON que o site lê."""
    # O site mostra no máximo 60 caracteres; o JSON já sai com o mesmo limite.
    titular = (titular or "").strip()[:60] or None
    inicio = time.perf_counter()
    validar_fim(wrapped_fim)
    oficial = ler_wrapped(wrapped) if wrapped is not None else None
    con = carregar(entrada, fuso=fuso)
    if parquet is not None:
        exportar_parquet(con, parquet)
    cache = ler_cache(generos) if generos is not None else None
    mapa = genero_principal(cache) if cache else None
    analises = rodar_todas(con, mapa, wrapped_fim, oficial["anos"] if oficial else None)
    documento = {
        "meta": {
            "versao": __version__,
            "gerado_em": datetime.now().astimezone().isoformat(timespec="seconds"),
            "fuso": fuso,
            "demonstracao": eh_sintetico(entrada),
            # Nome mostrado no site ("retrospectiva de ..."); null quando não informado.
            "titular": titular,
            "generos": (
                {"fonte": cache.get("fonte", "?"), "artistas": len(mapa or {})} if cache else None
            ),
            "wrapped": (
                {
                    "fonte": oficial["fonte"],
                    "anos": list(oficial["anos"]),
                    "fim_janela": wrapped_fim,
                }
                if oficial
                else None
            ),
            "wrapped_fim": wrapped_fim,
        },
        "analises": analises,
    }
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(json.dumps(documento, ensure_ascii=False, separators=(",", ":")), "utf-8")
    geral = analises["resumo_geral"][0]
    print(
        f"{geral['escutas']:,} escutas, {geral['horas']:,} horas, {geral['artistas']} artistas "
        f"({geral['primeiro_dia']} a {geral['ultimo_dia']}). "
        f"JSON em {saida} ({time.perf_counter() - inicio:.1f} s)."
    )
    if oficial:
        batem, total = resumo_comparacao(analises["comparacao_wrapped"])
        print(
            f"Wrapped oficial ({wrapped}): {len(oficial['anos'])} ano(s); {batem} de {total} "
            f"itens do top 5 oficial estão no top 5 recalculado (janela até {wrapped_fim})."
        )
    return documento


def demo(seed: int, saida: Path) -> dict:
    """Histórico sintético + gêneros + Wrapped "oficial" sintético + JSON do site."""
    zip_demo = gerar_zip(ZIP_EXEMPLO, seed=seed)
    gravar_cache(GENEROS_EXEMPLO, cache_sintetico(generos_sinteticos(seed)))
    # O Wrapped "oficial" sintético sai do ranking recalculado, com perturbações.
    con = carregar(zip_demo)
    preparar(con)
    ranking = ranking_wrapped(con, limite=10)
    oficial = wrapped_sintetico(ranking, rodar(con, "wrapped_minutos"), seed=seed)
    con.close()
    gravar_wrapped_sintetico(WRAPPED_EXEMPLO, oficial, seed=seed)
    return gerar(zip_demo, saida, PARQUET_EXEMPLO, generos=GENEROS_EXEMPLO, wrapped=WRAPPED_EXEMPLO)


# spotify:track:<id>, com o id de 22 caracteres em base 62 que o Spotify usa.
URI_FAIXA = re.compile(r"spotify:track:([0-9A-Za-z]{22})")


def links_playlist(musicas: list[dict]) -> list[str]:
    """Links `https://open.spotify.com/track/<id>` na ordem dada, sem repetir, ignorando
    URIs nulas ou fora do formato."""
    links: list[str] = []
    for m in musicas:
        uri = m.get("faixa_uri") if isinstance(m, dict) else None
        achou = URI_FAIXA.fullmatch(uri.strip()) if isinstance(uri, str) else None
        if achou:
            link = f"https://open.spotify.com/track/{achou.group(1)}"
            if link not in links:
                links.append(link)
    return links


def playlist(json_entrada: Path, saida: Path = PLAYLIST_PADRAO) -> list[str]:
    """Do JSON já gerado, escreve os links das músicas que voltaram (.txt) e uma tabela (.csv)."""
    if not json_entrada.exists():
        raise FileNotFoundError(
            f"JSON não encontrado: {json_entrada}. Rode antes `retrospectiva gerar`."
        )
    documento = json.loads(json_entrada.read_text("utf-8"))
    analises = documento.get("analises") if isinstance(documento, dict) else None
    musicas = analises.get("musicas_que_voltaram") if isinstance(analises, dict) else None
    if not isinstance(musicas, list):
        raise ValueError(f"{json_entrada} não tem a análise musicas_que_voltaram.")
    if musicas and not any(isinstance(m, dict) and "faixa_uri" in m for m in musicas):
        raise ValueError(
            f"{json_entrada} é de uma versão antiga, sem faixa_uri. Gere de novo com "
            "`retrospectiva gerar`."
        )
    tabela = saida.with_suffix(".csv")
    if tabela == saida:
        raise ValueError(
            f"--saida {saida} termina em .csv; use .txt (a tabela vai ao lado, em .csv)."
        )
    links = links_playlist(musicas)
    por_link = {}
    for m in musicas:
        (link,) = links_playlist([m]) or [None]
        if link and link not in por_link:
            por_link[link] = m

    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text("".join(f"{link}\n" for link in links), "utf-8")
    with tabela.open("w", encoding="utf-8-sig", newline="") as f:
        escritor = csv.writer(f)
        escritor.writerow(["faixa", "artista", "link"])
        for link in links:
            escritor.writerow([por_link[link].get("faixa"), por_link[link].get("artista"), link])

    print(f"{len(links)} músicas que voltaram: links em {saida} e tabela em {tabela}.")
    if (documento.get("meta") or {}).get("demonstracao"):
        print(
            "Atenção: este JSON é de demonstração. Os links são inventados e não abrem "
            "nenhuma música."
        )
    if links:
        print(
            "Para criar a playlist no Spotify para computador:\n"
            '  1. Crie uma playlist nova (botão + ao lado de "Sua Biblioteca").\n'
            f"  2. Abra {saida.name}, selecione tudo (Ctrl+A) e copie (Ctrl+C).\n"
            "  3. Clique na lista vazia da playlist e cole com Ctrl+V: o app aceita colar links "
            "de faixas.\n"
            "No celular não dá para colar vários links de uma vez."
        )
    else:
        print("Nenhuma música com link válido; a playlist ficaria vazia.")
    return links


def artistas_mais_ouvidos(entrada: Path, limite: int, fuso: str = FUSO_PADRAO) -> list[str]:
    """Os `limite` artistas com mais horas de música, do mais ouvido para o menos."""
    con = carregar(entrada, fuso=fuso)
    linhas = con.execute(
        """
        SELECT artista FROM reproducoes
        WHERE tipo = 'musica' AND artista IS NOT NULL
        GROUP BY artista
        ORDER BY sum(ms_played) DESC, artista
        LIMIT ?
        """,
        [limite],
    ).fetchall()
    return [a for (a,) in linhas]


def generos(args: argparse.Namespace) -> dict:
    artistas = artistas_mais_ouvidos(args.entrada, args.limite, args.fuso)
    ja = ler_cache(args.cache)["artistas"]
    novos = [a for a in artistas if precisa_consultar(ja.get(a))]
    minutos = len(novos) * 2 * INTERVALO_S / 60
    tempo = f"cerca de {minutos:.0f} min" if minutos >= 1 else "menos de 1 min"
    print(
        f"{len(artistas)} artistas mais ouvidos; {len(novos)} ainda fora do cache "
        f"({tempo}, 1 requisição por segundo ao MusicBrainz)."
    )
    print("Só o nome de cada artista é enviado. Ctrl+C interrompe sem perder o que já veio.")

    def progresso(i: int, total: int, artista: str) -> None:
        if i % 10 == 0 or i == total:
            print(f"  {i}/{total}  {artista}")

    cache = enriquecer(artistas, args.cache, progresso=progresso)
    com_genero = sum(1 for a in artistas if cache["artistas"].get(a, {}).get("generos"))
    print(
        f"Gêneros encontrados para {com_genero} de {len(artistas)} artistas. Cache em {args.cache}."
    )
    return cache


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="retrospectiva",
        description="Retrospectiva de todos os anos a partir do histórico estendido do Spotify.",
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="comando", required=True)

    g = sub.add_parser("gerar", help="lê o zip ou a pasta do Spotify e exporta o JSON do site")
    g.add_argument("--entrada", type=Path, required=True, help="my_spotify_data.zip ou a pasta")
    g.add_argument("--saida", type=Path, default=SAIDA_PADRAO, help=f"padrão: {SAIDA_PADRAO}")
    g.add_argument("--parquet", type=Path, default=PARQUET_PADRAO, help="Parquet normalizado")
    g.add_argument("--sem-parquet", action="store_true", help="não grava o Parquet")
    g.add_argument("--fuso", default=FUSO_PADRAO, help=f"fuso horário (padrão: {FUSO_PADRAO})")
    _opcoes_generos(g)
    _opcoes_wrapped(g)
    _opcao_titular(g)

    s = sub.add_parser("sintetico", help="gera um histórico sintético no formato do Spotify")
    s.add_argument("--saida", type=Path, default=ZIP_EXEMPLO, help=f"padrão: {ZIP_EXEMPLO}")
    s.add_argument("--seed", type=int, default=42)
    s.add_argument("--reproducoes", type=int, default=100_000, help="volume aproximado")

    d = sub.add_parser("demo", help="gera os dados sintéticos e o JSON de demonstração do site")
    d.add_argument("--saida", type=Path, default=JSON_SITE, help=f"padrão: {JSON_SITE}")
    d.add_argument("--seed", type=int, default=42)

    e = sub.add_parser(
        "generos",
        help="busca no MusicBrainz o gênero dos artistas mais ouvidos (só o nome sai daqui)",
    )
    e.add_argument("--entrada", type=Path, required=True, help="my_spotify_data.zip ou a pasta")
    e.add_argument("--cache", type=Path, default=CACHE_PADRAO, help=f"padrão: {CACHE_PADRAO}")
    e.add_argument(
        "--limite",
        type=int,
        default=LIMITE_GENEROS,
        help=f"quantos artistas, dos mais ouvidos (padrão: {LIMITE_GENEROS})",
    )
    e.add_argument("--fuso", default=FUSO_PADRAO, help=argparse.SUPPRESS)
    pl = sub.add_parser(
        "playlist",
        help="links das músicas que voltaram, para colar numa playlist do Spotify",
    )
    pl.add_argument("--json", type=Path, default=SAIDA_PADRAO, help=f"padrão: {SAIDA_PADRAO}")
    pl.add_argument(
        "--saida", type=Path, default=PLAYLIST_PADRAO, help=f"padrão: {PLAYLIST_PADRAO}"
    )
    v = sub.add_parser(
        "privado",
        help="gera o JSON real e monta o site só nesta máquina (nada é publicado)",
    )
    v.add_argument("--entrada", type=Path, required=True, help="my_spotify_data.zip ou a pasta")
    v.add_argument("--destino", type=Path, default=DESTINO_PADRAO, help=f"padrão: {DESTINO_PADRAO}")
    v.add_argument("--porta", type=int, default=8000, help="porta local (padrão: 8000)")
    v.add_argument("--fuso", default=FUSO_PADRAO, help=f"fuso horário (padrão: {FUSO_PADRAO})")
    v.add_argument("--sem-build", action="store_true", help="usa o site/dist que já existe")
    v.add_argument("--sem-servir", action="store_true", help="só monta a pasta, sem servidor")
    v.add_argument("--dist", type=Path, default=DIST_PADRAO, help=argparse.SUPPRESS)
    _opcoes_generos(v)
    _opcoes_wrapped(v)
    _opcao_titular(v)

    u = sub.add_parser(
        "publicar",
        help="publica o site na Vercel com o histórico real como padrão (o JSON não vai pro git)",
    )
    u.add_argument("--entrada", type=Path, required=True, help="my_spotify_data.zip ou a pasta")
    u.add_argument(
        "--destino", type=Path, default=PUBLICAR_PADRAO, help=f"padrão: {PUBLICAR_PADRAO}"
    )
    u.add_argument("--fuso", default=FUSO_PADRAO, help=f"fuso horário (padrão: {FUSO_PADRAO})")
    u.add_argument("--sem-build", action="store_true", help="usa o site/dist que já existe")
    u.add_argument(
        "--sem-deploy", action="store_true", help="só monta a pasta, sem enviar para a Vercel"
    )
    u.add_argument("--dist", type=Path, default=DIST_PADRAO, help=argparse.SUPPRESS)
    u.add_argument("--projeto", type=Path, default=PROJETO_VERCEL, help=argparse.SUPPRESS)
    _opcoes_generos(u)
    _opcoes_wrapped(u)
    _opcao_titular(u)
    return p


def _opcao_titular(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--titular",
        default=None,
        help='nome mostrado no site, como em "retrospectiva de Guilherme" (padrão: nenhum)',
    )


def _opcoes_generos(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--generos",
        type=Path,
        default=None,
        help=f"cache de gêneros (padrão: {CACHE_PADRAO}, se existir)",
    )
    p.add_argument("--sem-generos", action="store_true", help="ignora o cache de gêneros")


def _opcoes_wrapped(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--wrapped",
        type=Path,
        default=None,
        help=f"Wrapped oficial digitado, em TOML (padrão: {WRAPPED_PADRAO}, se existir)",
    )
    p.add_argument("--sem-wrapped", action="store_true", help="ignora o Wrapped oficial")
    p.add_argument(
        "--wrapped-fim",
        default=WRAPPED_FIM_PADRAO,
        metavar="MM-DD",
        help=f"último dia contado pelo Wrapped de cada ano (padrão: {WRAPPED_FIM_PADRAO})",
    )


def privado(args: argparse.Namespace) -> Path:
    json_real = args.destino.parent / JSON_PRIVADO.name
    cache = resolver_generos(args.generos, args.sem_generos)
    wrapped = resolver_wrapped(args.wrapped, args.sem_wrapped)
    gerar(
        args.entrada,
        json_real,
        PARQUET_PADRAO,
        args.fuso,
        cache,
        wrapped,
        args.wrapped_fim,
        args.titular,
    )
    dist = args.dist if args.sem_build else construir_site()
    destino = montar_site_privado(json_real, dist, args.destino)
    print(f"Site privado montado em {destino}")
    if not args.sem_servir:
        servir(destino, args.porta)
    return destino


def publicar(args: argparse.Namespace) -> Path:
    """Gera o JSON real, monta o site com ele e envia para a produção da Vercel.

    O JSON real nunca passa pelo git: o repositório continua com a demonstração, e a Vercel
    recebe o site já construído (`vercel deploy --prebuilt`).
    """
    # Valida antes de gerar: um destino recusado não pode deixar o JSON real para trás.
    validar_destino(args.destino, args.dist)
    cache = resolver_generos(args.generos, args.sem_generos)
    wrapped = resolver_wrapped(args.wrapped, args.sem_wrapped)
    dist = args.dist if args.sem_build else construir_site()
    # O JSON real só existe numa pasta temporária e dentro do destino montado.
    with tempfile.TemporaryDirectory() as tmp:
        json_real = Path(tmp) / "retrospectiva.json"
        documento = gerar(
            args.entrada,
            json_real,
            PARQUET_PADRAO,
            args.fuso,
            cache,
            wrapped,
            args.wrapped_fim,
            args.titular,
        )
        if documento["meta"]["demonstracao"]:
            print("Atenção: a entrada é sintética; o site publicado vai mostrar a demonstração.")
        pasta = montar_publicacao(json_real, dist, args.destino, args.projeto)
    print(f"Site com os dados reais montado em {pasta}")
    if not args.sem_deploy:
        enviar_vercel(pasta)
    return pasta


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.comando == "gerar":
            parquet = None if args.sem_parquet else args.parquet
            cache = resolver_generos(args.generos, args.sem_generos)
            wrapped = resolver_wrapped(args.wrapped, args.sem_wrapped)
            gerar(
                args.entrada,
                args.saida,
                parquet,
                args.fuso,
                cache,
                wrapped,
                args.wrapped_fim,
                args.titular,
            )
        elif args.comando == "sintetico":
            destino = gerar_zip(args.saida, seed=args.seed, alvo=args.reproducoes)
            print(f"Histórico sintético gravado em {destino}")
        elif args.comando == "demo":
            demo(args.seed, args.saida)
        elif args.comando == "generos":
            if args.limite < 1:
                raise ValueError("--limite precisa ser pelo menos 1.")
            generos(args)
        elif args.comando == "privado":
            privado(args)
        elif args.comando == "publicar":
            publicar(args)
        elif args.comando == "playlist":
            playlist(args.json, args.saida)
    except (
        FileNotFoundError,
        ValueError,
        OSError,
        subprocess.CalledProcessError,
        duckdb.Error,
    ) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nInterrompido. O que já tinha sido feito foi salvo.", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Linha de comando: `retrospectiva gerar | sintetico | demo | generos | privado`."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import zipfile
from datetime import datetime
from pathlib import Path

import duckdb

from retrospectiva import FUSO_PADRAO, __version__
from retrospectiva.analises import rodar_todas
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
    construir_site,
    montar_site_privado,
    servir,
)
from retrospectiva.sintetico import generos_sinteticos, gerar_zip

MARCADOR_SINTETICO = "LEIA-ME-SINTETICO.txt"
SAIDA_PADRAO = Path("saida/retrospectiva.json")
PARQUET_PADRAO = Path("data/processado/reproducoes.parquet")
ZIP_EXEMPLO = Path("data/exemplo/my_spotify_data.zip")
JSON_SITE = Path("site/public/dados/retrospectiva.json")
JSON_PRIVADO = Path("privado/retrospectiva.json")
GENEROS_EXEMPLO = Path("data/exemplo/generos.json")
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


def gerar(
    entrada: Path,
    saida: Path = SAIDA_PADRAO,
    parquet: Path | None = PARQUET_PADRAO,
    fuso: str = FUSO_PADRAO,
    generos: Path | None = None,
) -> dict:
    """Ingestão + análises + exportação do JSON que o site lê."""
    inicio = time.perf_counter()
    con = carregar(entrada, fuso=fuso)
    if parquet is not None:
        exportar_parquet(con, parquet)
    cache = ler_cache(generos) if generos is not None else None
    mapa = genero_principal(cache) if cache else None
    analises = rodar_todas(con, mapa)
    documento = {
        "meta": {
            "versao": __version__,
            "gerado_em": datetime.now().astimezone().isoformat(timespec="seconds"),
            "fuso": fuso,
            "demonstracao": eh_sintetico(entrada),
            "generos": (
                {"fonte": cache.get("fonte", "?"), "artistas": len(mapa or {})} if cache else None
            ),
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
    return documento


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
    return p


def _opcoes_generos(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--generos",
        type=Path,
        default=None,
        help=f"cache de gêneros (padrão: {CACHE_PADRAO}, se existir)",
    )
    p.add_argument("--sem-generos", action="store_true", help="ignora o cache de gêneros")


def privado(args: argparse.Namespace) -> Path:
    json_real = args.destino.parent / JSON_PRIVADO.name
    cache = resolver_generos(args.generos, args.sem_generos)
    gerar(args.entrada, json_real, PARQUET_PADRAO, args.fuso, cache)
    dist = args.dist if args.sem_build else construir_site()
    destino = montar_site_privado(json_real, dist, args.destino)
    print(f"Site privado montado em {destino}")
    if not args.sem_servir:
        servir(destino, args.porta)
    return destino


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.comando == "gerar":
            parquet = None if args.sem_parquet else args.parquet
            cache = resolver_generos(args.generos, args.sem_generos)
            gerar(args.entrada, args.saida, parquet, args.fuso, cache)
        elif args.comando == "sintetico":
            destino = gerar_zip(args.saida, seed=args.seed, alvo=args.reproducoes)
            print(f"Histórico sintético gravado em {destino}")
        elif args.comando == "demo":
            zip_demo = gerar_zip(ZIP_EXEMPLO, seed=args.seed)
            gravar_cache(GENEROS_EXEMPLO, cache_sintetico(generos_sinteticos(args.seed)))
            gerar(zip_demo, args.saida, PARQUET_EXEMPLO, generos=GENEROS_EXEMPLO)
        elif args.comando == "generos":
            if args.limite < 1:
                raise ValueError("--limite precisa ser pelo menos 1.")
            generos(args)
        elif args.comando == "privado":
            privado(args)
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

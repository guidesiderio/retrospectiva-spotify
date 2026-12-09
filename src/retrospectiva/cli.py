"""Linha de comando: `retrospectiva gerar | sintetico | demo`."""

from __future__ import annotations

import argparse
import json
import sys
import time
import zipfile
from datetime import datetime
from pathlib import Path

from retrospectiva import FUSO_PADRAO, __version__
from retrospectiva.analises import rodar_todas
from retrospectiva.ingestao import carregar, exportar_parquet
from retrospectiva.sintetico import gerar_zip

MARCADOR_SINTETICO = "LEIA-ME-SINTETICO.txt"
SAIDA_PADRAO = Path("saida/retrospectiva.json")
PARQUET_PADRAO = Path("data/processado/reproducoes.parquet")
ZIP_EXEMPLO = Path("data/exemplo/my_spotify_data.zip")
JSON_SITE = Path("site/public/dados/retrospectiva.json")


def eh_sintetico(entrada: Path) -> bool:
    """Os zips do gerador levam um arquivo marcador; os do Spotify, não."""
    if entrada.is_file() and zipfile.is_zipfile(entrada):
        with zipfile.ZipFile(entrada) as zf:
            return any(n.endswith(MARCADOR_SINTETICO) for n in zf.namelist())
    if entrada.is_dir():
        return any(entrada.rglob(MARCADOR_SINTETICO))
    return False


def gerar(
    entrada: Path,
    saida: Path = SAIDA_PADRAO,
    parquet: Path | None = PARQUET_PADRAO,
    fuso: str = FUSO_PADRAO,
) -> dict:
    """Ingestão + análises + exportação do JSON que o site lê."""
    inicio = time.perf_counter()
    con = carregar(entrada, fuso=fuso)
    if parquet is not None:
        exportar_parquet(con, parquet)
    analises = rodar_todas(con)
    documento = {
        "meta": {
            "versao": __version__,
            "gerado_em": datetime.now().astimezone().isoformat(timespec="seconds"),
            "fuso": fuso,
            "demonstracao": eh_sintetico(entrada),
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

    s = sub.add_parser("sintetico", help="gera um histórico sintético no formato do Spotify")
    s.add_argument("--saida", type=Path, default=ZIP_EXEMPLO, help=f"padrão: {ZIP_EXEMPLO}")
    s.add_argument("--seed", type=int, default=42)
    s.add_argument("--reproducoes", type=int, default=100_000, help="volume aproximado")

    d = sub.add_parser("demo", help="gera os dados sintéticos e o JSON de demonstração do site")
    d.add_argument("--saida", type=Path, default=JSON_SITE, help=f"padrão: {JSON_SITE}")
    d.add_argument("--seed", type=int, default=42)
    return p


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.comando == "gerar":
            parquet = None if args.sem_parquet else args.parquet
            gerar(args.entrada, args.saida, parquet, args.fuso)
        elif args.comando == "sintetico":
            destino = gerar_zip(args.saida, seed=args.seed, alvo=args.reproducoes)
            print(f"Histórico sintético gravado em {destino}")
        elif args.comando == "demo":
            zip_demo = gerar_zip(ZIP_EXEMPLO, seed=args.seed)
            gerar(zip_demo, args.saida, PARQUET_PADRAO)
    except (FileNotFoundError, ValueError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

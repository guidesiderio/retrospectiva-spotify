"""Roda as análises em SQL (pasta `sql/` do pacote) sobre a tabela `reproducoes`."""

from __future__ import annotations

import datetime as dt
import decimal
import math
from importlib import resources

import duckdb

# Ordem de execução. Arquivos que começam com "_" criam visões auxiliares.
PREPARACAO = ["_views", "_sessoes"]
ANALISES = [
    "resumo_geral",
    "resumo_por_ano",
    "horas_por_mes",
    "top_artistas_ano",
    "top_musicas_ano",
    "top_artistas_geral",
    "top_musicas_geral",
    "mapa_calor",
    "musicas_que_voltaram",
    "fases",
    "taxa_pulo_artista",
    "primeira_vez_favoritos",
    "sessoes_por_ano",
    "maiores_sessoes",
    "plataformas",
    "podcasts",
    "estacoes",
    "descobertas",
    "generos_por_ano",
    "generos_geral",
    "cobertura_generos",
]


def ler_sql(nome: str) -> str:
    return resources.files("retrospectiva").joinpath("sql", f"{nome}.sql").read_text("utf-8")


def _valor_json(valor):
    if isinstance(valor, dt.datetime):
        return valor.isoformat(timespec="seconds")
    if isinstance(valor, dt.date):
        return valor.isoformat()
    if isinstance(valor, decimal.Decimal):
        return float(valor)
    if isinstance(valor, float) and (math.isnan(valor) or math.isinf(valor)):
        return None
    return valor


def registrar_generos(con: duckdb.DuckDBPyConnection, generos: dict[str, str] | None) -> None:
    """Cria `generos_artista(artista, genero)`; sem cache, a tabela fica vazia."""
    con.execute(
        "CREATE OR REPLACE TEMP TABLE generos_artista (artista VARCHAR PRIMARY KEY, genero VARCHAR)"
    )
    if generos:
        artistas, nomes = zip(*sorted(generos.items()), strict=True)
        con.execute(
            "INSERT INTO generos_artista SELECT unnest($1::VARCHAR[]), unnest($2::VARCHAR[])",
            [list(artistas), list(nomes)],
        )


def preparar(con: duckdb.DuckDBPyConnection, generos: dict[str, str] | None = None) -> None:
    for nome in PREPARACAO:
        con.execute(ler_sql(nome))
    registrar_generos(con, generos)


def rodar(con: duckdb.DuckDBPyConnection, nome: str) -> list[dict]:
    """Roda uma análise e devolve as linhas como dicionários com valores serializáveis."""
    rel = con.sql(ler_sql(nome))
    colunas = rel.columns
    return [
        {c: _valor_json(v) for c, v in zip(colunas, linha, strict=True)} for linha in rel.fetchall()
    ]


def rodar_todas(
    con: duckdb.DuckDBPyConnection, generos: dict[str, str] | None = None
) -> dict[str, list[dict]]:
    """Roda todas as análises; `generos` (artista → gênero) alimenta as análises de gênero."""
    preparar(con, generos)
    return {nome: rodar(con, nome) for nome in ANALISES}

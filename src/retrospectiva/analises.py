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


def preparar(con: duckdb.DuckDBPyConnection) -> None:
    for nome in PREPARACAO:
        con.execute(ler_sql(nome))


def rodar(con: duckdb.DuckDBPyConnection, nome: str) -> list[dict]:
    """Roda uma análise e devolve as linhas como dicionários com valores serializáveis."""
    rel = con.sql(ler_sql(nome))
    colunas = rel.columns
    return [
        {c: _valor_json(v) for c, v in zip(colunas, linha, strict=True)} for linha in rel.fetchall()
    ]


def rodar_todas(con: duckdb.DuckDBPyConnection) -> dict[str, list[dict]]:
    preparar(con)
    return {nome: rodar(con, nome) for nome in ANALISES}

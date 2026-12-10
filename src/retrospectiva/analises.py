"""Roda as análises em SQL (pasta `sql/` do pacote) sobre a tabela `reproducoes`."""

from __future__ import annotations

import datetime as dt
import decimal
import math
from importlib import resources

import duckdb

from retrospectiva.wrapped import (
    FIM_PADRAO,
    LIMITE_BUSCA,
    comparar_minutos,
    comparar_rankings,
    validar_fim,
)

# Ordem de execução. Arquivos que começam com "_" criam visões auxiliares.
PREPARACAO = ["_views", "_sessoes"]
ANALISES = [
    "resumo_geral",
    "resumo_por_ano",
    "horas_por_mes",
    "top_artistas_ano",
    "artistas_por_ano",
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
    "wrapped_recalculado",
    "wrapped_minutos",
]
# Calculadas em Python a partir do Wrapped oficial digitado; vazias sem o arquivo.
COMPARACOES = ["comparacao_wrapped", "comparacao_wrapped_minutos"]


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


def registrar_janela_wrapped(con: duckdb.DuckDBPyConnection, fim: str = FIM_PADRAO) -> None:
    """Cria `janelas_wrapped(ano, inicio, fim)`: de 1º/jan até `fim` (MM-DD) de cada ano do
    histórico, e as visões que dependem dela (`sql/_wrapped.sql`)."""
    mes, dia = validar_fim(fim)
    con.execute(
        """
        CREATE OR REPLACE TEMP TABLE janelas_wrapped AS
        SELECT ano, make_date(ano, 1, 1) AS inicio, make_date(ano, $mes, $dia) AS fim
        FROM (SELECT DISTINCT ano FROM reproducoes)
        """,
        {"mes": mes, "dia": dia},
    )
    con.execute(ler_sql("_wrapped"))


def preparar(
    con: duckdb.DuckDBPyConnection,
    generos: dict[str, str] | None = None,
    wrapped_fim: str = FIM_PADRAO,
) -> None:
    for nome in PREPARACAO:
        con.execute(ler_sql(nome))
    registrar_generos(con, generos)
    registrar_janela_wrapped(con, wrapped_fim)


def rodar(con: duckdb.DuckDBPyConnection, nome: str) -> list[dict]:
    """Roda uma análise e devolve as linhas como dicionários com valores serializáveis."""
    rel = con.sql(ler_sql(nome))
    colunas = rel.columns
    return [
        {c: _valor_json(v) for c, v in zip(colunas, linha, strict=True)} for linha in rel.fetchall()
    ]


def ranking_wrapped(con: duckdb.DuckDBPyConnection, limite: int = LIMITE_BUSCA) -> list[dict]:
    """Ranking da janela do Wrapped até a posição `limite` (precisa de `preparar` antes)."""
    rel = con.execute(
        "SELECT ano, tipo, posicao, nome, artista, escutas, minutos FROM wrapped_ranking "
        "WHERE posicao <= ? ORDER BY ano, tipo, posicao",
        [limite],
    )
    colunas = [d[0] for d in rel.description]
    return [dict(zip(colunas, linha, strict=True)) for linha in rel.fetchall()]


def rodar_todas(
    con: duckdb.DuckDBPyConnection,
    generos: dict[str, str] | None = None,
    wrapped_fim: str = FIM_PADRAO,
    wrapped_oficial: dict[int, dict] | None = None,
) -> dict[str, list[dict]]:
    """Roda todas as análises.

    `generos` (artista → gênero) alimenta as análises de gênero; `wrapped_fim` (MM-DD) fecha a
    janela do Wrapped; `wrapped_oficial` (ano → dados, de `wrapped.ler_wrapped`) alimenta as
    comparações, que ficam vazias sem ele.
    """
    preparar(con, generos, wrapped_fim)
    resultado = {nome: rodar(con, nome) for nome in ANALISES}
    if wrapped_oficial:
        resultado["comparacao_wrapped"] = comparar_rankings(wrapped_oficial, ranking_wrapped(con))
        resultado["comparacao_wrapped_minutos"] = comparar_minutos(
            wrapped_oficial, resultado["wrapped_minutos"]
        )
    else:
        resultado.update({nome: [] for nome in COMPARACOES})
    return resultado

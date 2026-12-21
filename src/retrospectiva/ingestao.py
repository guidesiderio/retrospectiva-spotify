"""Ingestão do histórico estendido: zip ou pasta do Spotify para Parquet normalizado."""

from __future__ import annotations

import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

import duckdb

from retrospectiva import FUSO_PADRAO

# Streaming_History_Audio_2016-2018_0.json, Streaming_History_Video_2021-2026.json, endsong_0.json
PADRAO_ARQUIVO = re.compile(
    r"(^|/)(Streaming_History_(Audio|Video)_[^/]*|endsong_\d+)\.json$", re.IGNORECASE
)

# Esquema explícito: campos ausentes em exportações antigas ou novas viram NULL.
COLUNAS_JSON = {
    "ts": "VARCHAR",
    "platform": "VARCHAR",
    "ms_played": "BIGINT",
    "conn_country": "VARCHAR",
    "master_metadata_track_name": "VARCHAR",
    "master_metadata_album_artist_name": "VARCHAR",
    "master_metadata_album_album_name": "VARCHAR",
    "spotify_track_uri": "VARCHAR",
    "episode_name": "VARCHAR",
    "episode_show_name": "VARCHAR",
    "spotify_episode_uri": "VARCHAR",
    "audiobook_title": "VARCHAR",
    "audiobook_uri": "VARCHAR",
    "audiobook_chapter_uri": "VARCHAR",
    "audiobook_chapter_title": "VARCHAR",
    "reason_start": "VARCHAR",
    "reason_end": "VARCHAR",
    "shuffle": "BOOLEAN",
    "skipped": "BOOLEAN",
    "offline": "BOOLEAN",
    "offline_timestamp": "BIGINT",
    "incognito_mode": "BOOLEAN",
}

PULO_MS = 30_000

SQL_NORMALIZAR = """
WITH validos AS (
    -- try_cast aceita "2020-01-01T12:00:00Z" e também frações de segundo; o que não for data
    -- vira NULL e é descartado em vez de derrubar a ingestão inteira.
    SELECT try_cast(ts AS TIMESTAMPTZ) AS fim_tz, *
    FROM bruto
    WHERE ms_played IS NOT NULL
),
dedup AS (
    SELECT DISTINCT ON (fim_tz, coalesce(spotify_track_uri, spotify_episode_uri, audiobook_uri,
                        master_metadata_track_name, ''), ms_played) *
    FROM validos
    WHERE fim_tz IS NOT NULL
),
base AS (
    SELECT
        fim_tz AT TIME ZONE 'UTC' AS fim_utc,
        fim_tz AT TIME ZONE $fuso AS fim_local,
        -- O início é calculado em UTC e só depois convertido: assim uma mudança de horário de
        -- verão no fuso escolhido não desloca a hora de início.
        (fim_tz - to_milliseconds(ms_played)) AT TIME ZONE $fuso AS inicio_local,
        *
    FROM dedup
)
SELECT
    fim_utc,
    fim_local,
    inicio_local,
    CAST(inicio_local AS DATE) AS data,
    year(inicio_local) AS ano,
    month(inicio_local) AS mes,
    isodow(inicio_local) AS dia_semana,
    hour(inicio_local) AS hora,
    ms_played,
    ms_played / 60000.0 AS minutos,
    CASE
        WHEN spotify_track_uri IS NOT NULL THEN 'musica'
        WHEN spotify_episode_uri IS NOT NULL THEN 'podcast'
        WHEN audiobook_uri IS NOT NULL THEN 'audiobook'
        ELSE 'outro'
    END AS tipo,
    master_metadata_track_name AS faixa,
    master_metadata_album_artist_name AS artista,
    master_metadata_album_album_name AS album,
    spotify_track_uri AS faixa_uri,
    episode_name AS episodio,
    episode_show_name AS podcast,
    spotify_episode_uri AS episodio_uri,
    audiobook_title AS audiolivro,
    platform AS plataforma,
    CASE
        WHEN platform IS NULL THEN 'Outra'
        WHEN platform ILIKE '%cast%' OR platform ILIKE '%speaker%'
            OR platform ILIKE '%sonos%' OR platform ILIKE '%alexa%'
            OR platform ILIKE '%echo%' THEN 'Caixa de som/Cast'
        -- tizen (Samsung), webos (LG) e roku são sistemas de TV que aparecem sem "tv" no nome.
        WHEN platform ILIKE '%tv%' OR platform ILIKE '%playstation%'
            OR platform ILIKE '%xbox%' OR platform ILIKE '%tizen%'
            OR platform ILIKE '%webos%' OR platform ILIKE '%roku%' THEN 'TV/Console'
        -- "web_player windows 10;chrome ..." é o player web, não o app do sistema.
        WHEN platform ILIKE 'web_player%' THEN 'Web'
        WHEN platform ILIKE '%car%' OR platform ILIKE '%auto%' THEN 'Carro'
        WHEN platform ILIKE '%android%' THEN 'Android'
        WHEN platform ILIKE '%ios%' OR platform ILIKE '%iphone%'
            OR platform ILIKE '%ipad%' THEN 'iOS'
        WHEN platform ILIKE '%windows%' THEN 'Windows'
        WHEN platform ILIKE '%os x%' OR platform ILIKE '%osx%'
            OR platform ILIKE '%macos%' THEN 'macOS'
        WHEN platform ILIKE '%linux%' THEN 'Linux'
        WHEN platform ILIKE '%web%' THEN 'Web'
        ELSE 'Outra'
    END AS plataforma_familia,
    conn_country AS pais,
    reason_start,
    reason_end,
    shuffle,
    skipped,
    coalesce(
        skipped,
        reason_end IN ('fwdbtn', 'backbtn') AND ms_played < $pulo_ms
    ) AS pulou,
    offline,
    CASE
        WHEN offline_timestamp IS NULL OR offline_timestamp <= 0 THEN NULL
        WHEN offline_timestamp > 100000000000
            THEN to_timestamp(offline_timestamp / 1000.0) AT TIME ZONE 'UTC'
        ELSE to_timestamp(offline_timestamp) AT TIME ZONE 'UTC'
    END AS offline_em,
    coalesce(incognito_mode, false) AS incognito,
    CASE
        WHEN regexp_extract(replace(filename, '\\', '/'), '[^/]+$') ILIKE '%Video%' THEN 'video'
        ELSE 'audio'
    END AS fonte,
    regexp_extract(replace(filename, '\\', '/'), '[^/]+$') AS arquivo
FROM base
ORDER BY fim_utc
"""


def listar_arquivos(pasta: Path) -> list[Path]:
    """Arquivos de histórico dentro de uma pasta (recursivo)."""
    encontrados = [p for p in Path(pasta).rglob("*.json") if PADRAO_ARQUIVO.search(p.as_posix())]
    return sorted(encontrados, key=lambda p: p.as_posix())


def _extrair_zip(zip_path: Path, destino: Path) -> list[Path]:
    extraidos = []
    with zipfile.ZipFile(zip_path) as zf:
        for i, info in enumerate(zf.infolist()):
            if info.is_dir() or not PADRAO_ARQUIVO.search(info.filename):
                continue
            # Grava com nome plano e prefixo numérico: evita "zip slip" e colisões de nome.
            alvo = destino / f"{i:04d}_{Path(info.filename).name}"
            with zf.open(info) as origem, open(alvo, "wb") as saida:
                shutil.copyfileobj(origem, saida)
            extraidos.append(alvo)
    return extraidos


def carregar(
    entrada: Path | str,
    con: duckdb.DuckDBPyConnection | None = None,
    fuso: str = FUSO_PADRAO,
    tabela: str = "reproducoes",
) -> duckdb.DuckDBPyConnection:
    """Lê o zip, a pasta ou um arquivo JSON e cria a tabela normalizada em `con`."""
    entrada = Path(entrada)
    con = con or duckdb.connect()
    if not entrada.exists():
        raise FileNotFoundError(f"Entrada não encontrada: {entrada}")
    validar_fuso(con, fuso)

    with tempfile.TemporaryDirectory(prefix="retrospectiva_") as tmp:
        if entrada.is_file() and zipfile.is_zipfile(entrada):
            arquivos = _extrair_zip(entrada, Path(tmp))
        elif entrada.is_dir():
            arquivos = listar_arquivos(entrada)
        else:
            arquivos = [entrada]
        if not arquivos:
            raise ValueError(
                f"Nenhum arquivo Streaming_History_*.json ou endsong_*.json em {entrada}"
            )
        bruto = con.read_json(
            [p.as_posix() for p in arquivos],
            columns=COLUNAS_JSON,
            format="array",
            filename=True,
        )
        con.register("bruto", bruto)
        try:
            con.execute(
                f"CREATE OR REPLACE TABLE {tabela} AS {SQL_NORMALIZAR}",
                {"fuso": fuso, "pulo_ms": PULO_MS},
            )
            (lidos,) = con.execute("SELECT count(*) FROM bruto").fetchall()[0]
            (sem_data,) = con.execute(
                "SELECT count(*) FROM bruto WHERE try_cast(ts AS TIMESTAMPTZ) IS NULL"
            ).fetchall()[0]
        except duckdb.Error as erro:
            raise ValueError(f"Não consegui ler o histórico em {entrada}: {erro}") from erro
        finally:
            con.unregister("bruto")
    if sem_data:
        print(
            f"Aviso: {sem_data} de {lidos} registros sem data válida em 'ts' foram ignorados.",
            file=sys.stderr,
        )
    (total,) = con.execute(f"SELECT count(*) FROM {tabela}").fetchall()[0]
    if total == 0:
        raise ValueError(f"O histórico em {entrada} não tem nenhuma reprodução.")
    return con


def validar_fuso(con: duckdb.DuckDBPyConnection, fuso: str) -> None:
    """Recusa fusos desconhecidos com uma mensagem clara (ex.: 'Fortaleza' em vez de
    'America/Fortaleza')."""
    try:
        con.execute(
            "SELECT TIMESTAMPTZ '2020-01-01 00:00:00+00' AT TIME ZONE $fuso", {"fuso": fuso}
        ).fetchall()
    except duckdb.Error as erro:
        raise ValueError(
            f"Fuso horário desconhecido: {fuso!r}. Use um nome IANA, como 'America/Fortaleza'."
        ) from erro


def exportar_parquet(con: duckdb.DuckDBPyConnection, destino: Path | str) -> Path:
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    caminho = destino.as_posix().replace("'", "''")
    con.execute(f"COPY reproducoes TO '{caminho}' (FORMAT parquet, COMPRESSION zstd)")
    return destino


def abrir_parquet(origem: Path | str) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute(
        "CREATE TABLE reproducoes AS SELECT * FROM read_parquet($origem)",
        {"origem": Path(origem).as_posix()},
    )
    return con

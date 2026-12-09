"""Ingestão do histórico estendido: zip ou pasta do Spotify para Parquet normalizado."""

from __future__ import annotations

import re
import shutil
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
WITH dedup AS (
    SELECT DISTINCT ON (ts, coalesce(spotify_track_uri, spotify_episode_uri, audiobook_uri,
                        master_metadata_track_name, ''), ms_played) *
    FROM bruto
    WHERE ts IS NOT NULL AND ms_played IS NOT NULL
),
base AS (
    SELECT
        strptime(ts, '%Y-%m-%dT%H:%M:%SZ') AS fim_utc,
        CAST(ts AS TIMESTAMPTZ) AT TIME ZONE $fuso AS fim_local,
        *
    FROM dedup
)
SELECT
    fim_utc,
    fim_local,
    fim_local - to_milliseconds(ms_played) AS inicio_local,
    CAST(fim_local - to_milliseconds(ms_played) AS DATE) AS data,
    year(fim_local - to_milliseconds(ms_played)) AS ano,
    month(fim_local - to_milliseconds(ms_played)) AS mes,
    isodow(fim_local - to_milliseconds(ms_played)) AS dia_semana,
    hour(fim_local - to_milliseconds(ms_played)) AS hora,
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
        WHEN platform ILIKE '%tv%' OR platform ILIKE '%playstation%'
            OR platform ILIKE '%xbox%' THEN 'TV/Console'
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
    CASE WHEN filename ILIKE '%Video%' THEN 'video' ELSE 'audio' END AS fonte,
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
        finally:
            con.unregister("bruto")
    return con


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

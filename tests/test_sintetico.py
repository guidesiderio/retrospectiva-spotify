import json
import zipfile
from collections import Counter
from datetime import date

from retrospectiva.sintetico import PASTA_ZIP, gerar_registros

CAMPOS = {
    "ts",
    "platform",
    "ms_played",
    "conn_country",
    "ip_addr",
    "master_metadata_track_name",
    "master_metadata_album_artist_name",
    "master_metadata_album_album_name",
    "spotify_track_uri",
    "episode_name",
    "episode_show_name",
    "spotify_episode_uri",
    "audiobook_title",
    "audiobook_uri",
    "audiobook_chapter_uri",
    "audiobook_chapter_title",
    "reason_start",
    "reason_end",
    "shuffle",
    "skipped",
    "offline",
    "offline_timestamp",
    "incognito_mode",
}


def test_campos_do_formato_oficial(registros_pequenos):
    for r in registros_pequenos[:500]:
        assert set(r) == CAMPOS
        assert r["ts"].endswith("Z") and len(r["ts"]) == 20
        assert r["ms_played"] >= 0


def test_musica_ou_podcast_exclusivos(registros_pequenos):
    for r in registros_pequenos:
        assert (r["spotify_track_uri"] is None) != (r["spotify_episode_uri"] is None)


def test_determinismo():
    a = gerar_registros(seed=3, inicio=date(2020, 1, 1), fim=date(2020, 3, 1), alvo=800)
    b = gerar_registros(seed=3, inicio=date(2020, 1, 1), fim=date(2020, 3, 1), alvo=800)
    assert a == b


def test_volume_proximo_do_alvo(registros_pequenos):
    assert 9_000 <= len(registros_pequenos) <= 15_000


def test_ordenado_e_sem_sobreposicao_grosseira(registros_pequenos):
    ts = [r["ts"] for r in registros_pequenos]
    assert ts == sorted(ts)


def test_gostos_mudam_com_os_anos(registros_pequenos):
    def top(ano: str) -> str:
        c = Counter(
            r["master_metadata_album_artist_name"]
            for r in registros_pequenos
            if r["ts"].startswith(ano) and r["spotify_track_uri"]
        )
        return c.most_common(1)[0][0]

    assert top("2017") != top("2020") != top("2025")


def test_skipped_nulo_nos_anos_antigos(registros_pequenos):
    antigos = [r["skipped"] for r in registros_pequenos if r["ts"] < "2018-06"]
    novos = [r["skipped"] for r in registros_pequenos if r["ts"] > "2020"]
    assert all(s is None for s in antigos)
    assert all(isinstance(s, bool) for s in novos)


def test_zip_com_estrutura_do_spotify(zip_sintetico, registros_pequenos):
    with zipfile.ZipFile(zip_sintetico) as zf:
        nomes = [n for n in zf.namelist() if n.endswith(".json")]
        assert nomes and all(n.startswith(f"{PASTA_ZIP}/Streaming_History_Audio_") for n in nomes)
        total = sum(len(json.loads(zf.read(n))) for n in nomes)
    assert total == len(registros_pequenos)

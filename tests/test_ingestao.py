import json
import zipfile
from datetime import datetime

import pytest

from retrospectiva.ingestao import abrir_parquet, carregar, exportar_parquet, listar_arquivos


def _reg(ts, **extra):
    base = {
        "ts": ts,
        "platform": "android",
        "ms_played": 200_000,
        "conn_country": "BR",
        "master_metadata_track_name": "Faixa",
        "master_metadata_album_artist_name": "Artista",
        "master_metadata_album_album_name": "Álbum",
        "spotify_track_uri": "spotify:track:abc",
        "episode_name": None,
        "episode_show_name": None,
        "spotify_episode_uri": None,
        "reason_start": "trackdone",
        "reason_end": "trackdone",
        "shuffle": False,
        "skipped": False,
        "offline": False,
        "offline_timestamp": 0,
        "incognito_mode": False,
    }
    base.update(extra)
    return base


def _uma(con, sql):
    return con.sql(sql).fetchall()[0]


def test_zip_sintetico_completo(zip_sintetico, registros_pequenos):
    con = carregar(zip_sintetico)
    (n,) = _uma(con, "SELECT count(*) FROM reproducoes")
    assert n == len(registros_pequenos)
    tipos = dict(con.sql("SELECT tipo, count(*) FROM reproducoes GROUP BY tipo").fetchall())
    assert set(tipos) == {"musica", "podcast"}
    assert tipos["musica"] > tipos["podcast"]


def test_fuso_fortaleza_e_inicio(tmp_path):
    (tmp_path / "Streaming_History_Audio_2020_0.json").write_text(
        json.dumps([_reg("2020-06-01T03:10:00Z", ms_played=600_000)]), encoding="utf-8"
    )
    con = carregar(tmp_path)
    fim, inicio, data, hora, dow = _uma(
        con, "SELECT fim_local, inicio_local, data, hora, dia_semana FROM reproducoes"
    )
    # 03:10 UTC = 00:10 em Fortaleza; começou 10 minutos antes, à meia-noite de segunda.
    assert fim == datetime(2020, 6, 1, 0, 10)
    assert inicio == datetime(2020, 6, 1, 0, 0)
    assert str(data) == "2020-06-01" and hora == 0 and dow == 1

    con = carregar(tmp_path, fuso="UTC")
    assert _uma(con, "SELECT hora FROM reproducoes") == (3,)


def test_tipos_plataformas_e_pulos(tmp_path):
    dados = [
        _reg(
            "2017-01-01T10:00:00Z",
            platform="Android OS 7.0 API 24 (Motorola, Moto G (5))",
            skipped=None,
            reason_end="fwdbtn",
            ms_played=5_000,
        ),
        _reg(
            "2017-01-01T10:05:00Z",
            platform="Windows 10 (10.0.17134; x64)",
            skipped=None,
            reason_end="fwdbtn",
            ms_played=90_000,
        ),
        _reg("2022-01-01T10:00:00Z", platform="Partner google cast_tv Chromecast", skipped=True),
        _reg("2022-01-01T11:00:00Z", platform="android_tv"),
        _reg(
            "2022-01-01T12:00:00Z",
            platform="ios",
            spotify_track_uri=None,
            master_metadata_track_name=None,
            master_metadata_album_artist_name=None,
            episode_name="Ep 1",
            episode_show_name="Pod",
            spotify_episode_uri="spotify:episode:x",
        ),
        _reg("2022-01-01T13:00:00Z", platform="OS X 10.15", spotify_track_uri=None),
    ]
    (tmp_path / "endsong_0.json").write_text(json.dumps(dados), encoding="utf-8")
    con = carregar(tmp_path)
    linhas = con.sql(
        "SELECT plataforma_familia, tipo, pulou FROM reproducoes ORDER BY fim_utc"
    ).fetchall()
    assert linhas == [
        ("Android", "musica", True),
        ("Windows", "musica", False),
        ("Caixa de som/Cast", "musica", True),
        ("TV/Console", "musica", False),
        ("iOS", "podcast", False),
        ("macOS", "outro", False),
    ]


def test_plataformas_do_arquivo_real(tmp_path):
    # Valores vistos no histórico real (2026-12): TV Samsung e player web com o sistema no nome.
    dados = [
        _reg("2024-01-01T10:00:00Z", platform="tizen"),
        _reg("2024-01-01T11:00:00Z", platform="web_player windows 10;firefox 105.0;desktop"),
        _reg(
            "2024-01-01T12:00:00Z",
            platform="web_player android 11;samsung_internet_for_android 16.0;mobile",
        ),
        _reg("2024-01-01T13:00:00Z", platform="Windows 10 (10.0.19044; x64; AppX)"),
        _reg("2024-01-01T14:00:00Z", platform="webos"),
        _reg("2024-01-01T15:00:00Z", platform="roku"),
    ]
    (tmp_path / "Streaming_History_Audio_2024_1.json").write_text(
        json.dumps(dados), encoding="utf-8"
    )
    con = carregar(tmp_path)
    familias = [
        f
        for (f,) in con.sql(
            "SELECT plataforma_familia FROM reproducoes ORDER BY fim_utc"
        ).fetchall()
    ]
    assert familias == ["TV/Console", "Web", "Web", "Windows", "TV/Console", "TV/Console"]


def test_nomes_de_arquivo_do_export_real(tmp_path):
    pasta = tmp_path / "Spotify Extended Streaming History"
    pasta.mkdir()
    for nome in [
        "Streaming_History_Audio_2017.json",
        "Streaming_History_Audio_2022_1.json",
        "Streaming_History_Video_2026.json",
    ]:
        (pasta / nome).write_text("[]", encoding="utf-8")
    (pasta / "ReadMeFirst_ExtendedStreamingHistory.pdf").write_bytes(b"%PDF")
    nomes = sorted(p.name for p in listar_arquivos(tmp_path))
    assert nomes == [
        "Streaming_History_Audio_2017.json",
        "Streaming_History_Audio_2022_1.json",
        "Streaming_History_Video_2026.json",
    ]


def test_campos_ausentes_viram_nulos_e_dedup(tmp_path):
    antigo = _reg("2016-05-05T12:00:00Z")
    del antigo["skipped"]
    antigo["username"] = "fulano"
    antigo["ip_addr_decrypted"] = "203.0.113.9"
    (tmp_path / "Streaming_History_Audio_2016_0.json").write_text(
        json.dumps([antigo, antigo]), encoding="utf-8"
    )
    con = carregar(tmp_path)
    assert _uma(con, "SELECT count(*), any_value(skipped) FROM reproducoes") == (1, None)
    colunas = {c[0] for c in con.sql("DESCRIBE reproducoes").fetchall()}
    assert not {"username", "ip_addr", "ip_addr_decrypted"} & colunas


def test_offline_timestamp_segundos_e_ms(tmp_path):
    dados = [
        _reg("2018-01-01T00:00:00Z", offline=True, offline_timestamp=1514764800),
        _reg("2024-01-01T00:00:00Z", offline=True, offline_timestamp=1704067200000),
    ]
    (tmp_path / "Streaming_History_Audio_x_0.json").write_text(json.dumps(dados), "utf-8")
    con = carregar(tmp_path, fuso="UTC")
    anos = [r[0] for r in con.sql("SELECT year(offline_em) FROM reproducoes ORDER BY 1").fetchall()]
    assert anos == [2018, 2024]


def test_zip_ignora_outros_arquivos(tmp_path):
    destino = tmp_path / "my_spotify_data.zip"
    with zipfile.ZipFile(destino, "w") as zf:
        zf.writestr(
            "Spotify Extended Streaming History/Streaming_History_Audio_2020_0.json",
            json.dumps([_reg("2020-01-01T12:00:00Z")]),
        )
        zf.writestr(
            "Spotify Extended Streaming History/Streaming_History_Video_2020.json",
            json.dumps(
                [
                    _reg(
                        "2020-01-02T12:00:00Z",
                        spotify_track_uri=None,
                        spotify_episode_uri="spotify:episode:v",
                    )
                ]
            ),
        )
        zf.writestr("Spotify Extended Streaming History/ReadMeFirst.pdf", b"%PDF")
        zf.writestr("outra/coisa.json", "[]")
    con = carregar(destino)
    assert con.sql("SELECT fonte FROM reproducoes ORDER BY fim_utc").fetchall() == [
        ("audio",),
        ("video",),
    ]


def test_entrada_inexistente_ou_vazia(tmp_path):
    with pytest.raises(FileNotFoundError):
        carregar(tmp_path / "nada.zip")
    with pytest.raises(ValueError):
        carregar(tmp_path)


def test_listar_arquivos(tmp_path):
    for nome in ["Streaming_History_Audio_2019-2021_1.json", "endsong_3.json", "Userdata.json"]:
        (tmp_path / nome).write_text("[]", encoding="utf-8")
    assert [p.name for p in listar_arquivos(tmp_path)] == [
        "Streaming_History_Audio_2019-2021_1.json",
        "endsong_3.json",
    ]


def test_parquet_ida_e_volta(tmp_path, zip_sintetico):
    con = carregar(zip_sintetico)
    destino = exportar_parquet(con, tmp_path / "sub" / "reproducoes.parquet")
    con2 = abrir_parquet(destino)
    assert _uma(con, "SELECT count(*), sum(ms_played) FROM reproducoes") == _uma(
        con2, "SELECT count(*), sum(ms_played) FROM reproducoes"
    )


def test_inicio_no_dia_anterior_ao_fim(tmp_path):
    # ts é o FIM: 03:05 UTC = 00:05 de segunda em Fortaleza; tocou 10 min, então começou às 23:55
    # de domingo, e é o início que define data, hora e dia da semana.
    (tmp_path / "Streaming_History_Audio_2020_0.json").write_text(
        json.dumps([_reg("2020-06-01T03:05:00Z", ms_played=600_000)]), encoding="utf-8"
    )
    data, hora, dow = _uma(carregar(tmp_path), "SELECT data, hora, dia_semana FROM reproducoes")
    assert str(data) == "2020-05-31" and hora == 23 and dow == 7


def test_inicio_calculado_em_utc_na_troca_de_horario_de_verao(tmp_path):
    # 2018-11-04 00:00 em São Paulo virou 01:00 (início do horário de verão). Terminou às 03:30 UTC
    # (01:30 local, já no verão) depois de 1 h: começou às 02:30 UTC = 23:30 do dia 3 (sem verão).
    (tmp_path / "Streaming_History_Audio_2018_0.json").write_text(
        json.dumps([_reg("2018-11-04T03:30:00Z", ms_played=3_600_000)]), encoding="utf-8"
    )
    con = carregar(tmp_path, fuso="America/Sao_Paulo")
    assert _uma(con, "SELECT inicio_local FROM reproducoes") == (datetime(2018, 11, 3, 23, 30),)


def test_ts_com_fracao_ou_invalido_nao_derruba_a_ingestao(tmp_path, capsys):
    dados = [
        _reg("2020-01-01T12:00:00.123Z"),
        _reg("nao-e-data", spotify_track_uri="spotify:track:x"),
        _reg(None, spotify_track_uri="spotify:track:y"),
    ]
    (tmp_path / "Streaming_History_Audio_2020_0.json").write_text(
        json.dumps(dados), encoding="utf-8"
    )
    con = carregar(tmp_path, fuso="UTC")
    assert _uma(con, "SELECT count(*), max(hour(fim_utc)) FROM reproducoes") == (1, 12)
    assert "2 de 3 registros" in capsys.readouterr().err


def test_historico_vazio_e_fuso_invalido(tmp_path):
    (tmp_path / "Streaming_History_Audio_2020_0.json").write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="nenhuma reprodução"):
        carregar(tmp_path)
    with pytest.raises(ValueError, match="Fuso horário desconhecido"):
        carregar(tmp_path, fuso="Fortaleza")


def test_fonte_vem_do_nome_do_arquivo_e_nao_da_pasta(tmp_path):
    pasta = tmp_path / "Videos" / "spotify"
    pasta.mkdir(parents=True)
    (pasta / "Streaming_History_Audio_2020_0.json").write_text(
        json.dumps([_reg("2020-01-01T12:00:00Z")]), encoding="utf-8"
    )
    (pasta / "Streaming_History_Video_2020.json").write_text(
        json.dumps([_reg("2020-01-02T12:00:00Z", spotify_track_uri="spotify:track:v")]),
        encoding="utf-8",
    )
    fontes = carregar(pasta).sql("SELECT fonte FROM reproducoes ORDER BY fim_utc").fetchall()
    assert fontes == [("audio",), ("video",)]


def test_duplicata_entre_endsong_e_streaming_history_no_zip(tmp_path):
    destino = tmp_path / "my_spotify_data.zip"
    registro = [_reg("2020-01-01T12:00:00Z")]
    with zipfile.ZipFile(destino, "w") as zf:
        zf.writestr("MyData/endsong_0.json", json.dumps(registro))
        zf.writestr(
            "Spotify Extended Streaming History/Streaming_History_Audio_2020_0.json",
            json.dumps(registro),
        )
    assert _uma(carregar(destino), "SELECT count(*) FROM reproducoes") == (1,)

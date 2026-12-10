import json
from datetime import datetime, timedelta

import pytest

from retrospectiva.analises import (
    ANALISES,
    COMPARACOES,
    preparar,
    ranking_wrapped,
    registrar_generos,
    registrar_janela_wrapped,
    rodar,
    rodar_todas,
)
from retrospectiva.ingestao import carregar
from retrospectiva.sintetico import generos_sinteticos


def _musica(fim: datetime, faixa: str, artista: str, ms: int = 180_000, **extra) -> dict:
    r = {
        "ts": fim.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "platform": extra.pop("platform", "android"),
        "ms_played": ms,
        "conn_country": "BR",
        "master_metadata_track_name": faixa,
        "master_metadata_album_artist_name": artista,
        "master_metadata_album_album_name": "Álbum",
        "spotify_track_uri": f"spotify:track:{faixa}",
        "reason_start": "trackdone",
        "reason_end": "trackdone",
        "shuffle": False,
        "skipped": False,
        "offline": False,
        "incognito_mode": False,
    }
    r.update(extra)
    return r


def _podcast(fim: datetime, show: str, ms: int) -> dict:
    return {
        "ts": fim.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "platform": "android",
        "ms_played": ms,
        "episode_name": "ep",
        "episode_show_name": show,
        "spotify_episode_uri": f"spotify:episode:{show}{fim.isoformat()}",
    }


@pytest.fixture
def con_manual(tmp_path):
    t0 = datetime(2019, 3, 4, 12, 0)  # segunda-feira
    dados = [
        # Sessão 1: três músicas seguidas.
        _musica(t0, "A1", "Ana"),
        _musica(t0 + timedelta(minutes=3), "A1", "Ana"),
        _musica(t0 + timedelta(minutes=6), "B1", "Beto"),
        # Pulo curto (não conta como escuta, conta na taxa de pulo).
        _musica(t0 + timedelta(minutes=7), "B1", "Beto", ms=10_000, skipped=True),
        # Sessão 2: 2 horas depois.
        _musica(t0 + timedelta(hours=2), "A1", "Ana"),
        # "A1" volta depois de 2 anos e 1 dia; "B1" volta só depois de 100 dias.
        _musica(t0 + timedelta(days=731), "A1", "Ana"),
        _musica(t0 + timedelta(days=100), "B1", "Beto"),
        # Segundo semestre de 2019 dominado por Beto.
        _musica(datetime(2019, 8, 1, 12), "B2", "Beto", ms=3_600_000),
        _podcast(datetime(2020, 1, 10, 9), "Café com Código", 1_800_000),
    ]
    (tmp_path / "Streaming_History_Audio_2019-2021_0.json").write_text(
        json.dumps(dados), encoding="utf-8"
    )
    con = carregar(tmp_path, fuso="UTC")
    preparar(con)
    return con


def test_resumo_geral(con_manual):
    (r,) = rodar(con_manual, "resumo_geral")
    assert r["escutas"] == 7
    assert r["artistas"] == 2
    assert r["podcasts"] == 1
    assert r["horas_podcast"] == 0.5
    assert r["primeiro_dia"] == "2019-03-04"


def test_top_artistas_e_musicas(con_manual):
    top = rodar(con_manual, "top_artistas_ano")
    de_2019 = [(t["posicao"], t["artista"]) for t in top if t["ano"] == 2019]
    assert de_2019 == [(1, "Beto"), (2, "Ana")]  # Beto tem 1 hora numa faixa só
    musicas = rodar(con_manual, "top_musicas_geral")
    assert musicas[0]["faixa"] == "A1" and musicas[0]["escutas"] == 4


def test_artistas_por_ano_estende_o_top_10(con_manual, resultado_sintetico):
    amplo = rodar(con_manual, "artistas_por_ano")
    de_2019 = [(t["posicao"], t["artista"]) for t in amplo if t["ano"] == 2019]
    assert de_2019 == [(1, "Beto"), (2, "Ana")]
    assert {"ano", "posicao", "artista", "escutas", "horas"} <= set(amplo[0])

    amplo = resultado_sintetico["artistas_por_ano"]
    top10 = resultado_sintetico["top_artistas_ano"]
    for ano in {t["ano"] for t in top10}:
        do_ano = [a for a in amplo if a["ano"] == ano]
        assert 10 < len(do_ano) <= 50
        assert [a["posicao"] for a in do_ano] == list(range(1, len(do_ano) + 1))
        # Os 10 primeiros são os mesmos do top 10 (que arredonda as horas em uma casa).
        dez = [(t["artista"], t["escutas"]) for t in top10 if t["ano"] == ano]
        assert [(a["artista"], a["escutas"]) for a in do_ano[:10]] == dez


def test_sessoes(con_manual):
    por_ano = {s["ano"]: s for s in rodar(con_manual, "sessoes_por_ano")}
    # 2019: sessão de 4 faixas, sessão das 14h, dia 100 e 1º de agosto.
    assert por_ano[2019]["sessoes"] == 4
    maior = rodar(con_manual, "maiores_sessoes")[0]
    assert maior["horas"] == 1.0 and maior["artista_principal"] == "Beto"


def test_musicas_que_voltaram(con_manual):
    voltaram = rodar(con_manual, "musicas_que_voltaram")
    # A1 tem 3 escutas antes do sumiço (mínimo exigido) e voltou após 731 dias.
    assert [
        (v["faixa"], v["dias_sumida"], v["escutas_antes"], v["escutas_depois"]) for v in voltaram
    ] == [("A1", 731, 3, 1)]
    assert voltaram[0]["faixa_uri"] == "spotify:track:A1"  # alimenta `retrospectiva playlist`


def test_taxa_pulo_exige_volume(con_manual):
    assert rodar(con_manual, "taxa_pulo_artista") == []


def test_fases(con_manual):
    fases = rodar(con_manual, "fases")
    assert [(f["artista"], f["ano_inicio"], f["semestre_inicio"]) for f in fases] == [
        ("Ana", 2019, 1),
        ("Beto", 2019, 2),
        ("Ana", 2021, 1),
    ]


def test_mapa_calor_tem_total_e_por_ano(con_manual):
    mapa = rodar(con_manual, "mapa_calor")
    total = [m for m in mapa if m["ano"] is None]
    por_ano = [m for m in mapa if m["ano"] is not None]
    assert sum(m["minutos"] for m in total) == pytest.approx(sum(m["minutos"] for m in por_ano))
    assert all(1 <= m["dia_semana"] <= 7 and 0 <= m["hora"] <= 23 for m in mapa)


def test_descobertas_e_primeira_vez(con_manual):
    descobertas = rodar(con_manual, "descobertas")
    assert {d["artista"] for d in descobertas} == {"Ana", "Beto"}
    primeira = {p["artista"]: p for p in rodar(con_manual, "primeira_vez_favoritos")}
    assert primeira["Ana"]["primeira_faixa"] == "A1"
    assert primeira["Ana"]["primeira_escuta"] == "2019-03-04T11:57:00"


def test_generos_sem_cache_ficam_vazios(con_manual):
    assert rodar(con_manual, "generos_por_ano") == []
    assert rodar(con_manual, "generos_geral") == []
    assert rodar(con_manual, "cobertura_generos") == []


def test_generos_com_cobertura_parcial(con_manual):
    registrar_generos(con_manual, {"Beto": "forró", "Zé": "rap"})  # Ana fica sem gênero
    por_ano = rodar(con_manual, "generos_por_ano")
    # Beto só toca em 2019; em 2021 só Ana (sem gênero), então o ano não aparece.
    assert [(g["ano"], g["genero"], g["participacao"]) for g in por_ano] == [(2019, "forró", 1.0)]
    # 2019: Beto tem 3 min + 10 s + 3 min + 1 h; Ana tem 9 min.
    beto = 3 * 60 + 10 + 3 * 60 + 3600
    assert por_ano[0]["cobertura"] == pytest.approx(round(beto / (beto + 9 * 60), 3))
    (geral,) = rodar(con_manual, "generos_geral")
    assert geral["genero"] == "forró" and geral["artista_principal"] == "Beto"
    assert geral["artistas"] == 1 and geral["participacao"] == 1.0
    assert (geral["primeiro_ano"], geral["ultimo_ano"]) == (2019, 2019)
    # 2021 só tem Ana (sem gênero): some do gráfico, mas entra na cobertura com 0.
    cobertura = {c["ano"]: c for c in rodar(con_manual, "cobertura_generos")}
    assert cobertura[2021]["cobertura"] == 0 and cobertura[2021]["horas_com_genero"] == 0
    assert cobertura[2019]["cobertura"] == por_ano[0]["cobertura"]


def test_podcasts(con_manual):
    (p,) = rodar(con_manual, "podcasts")
    assert p["podcast"] == "Café com Código" and p["horas"] == 0.5


# --- Dados sintéticos: as análises rodam e contam uma história coerente. ---


@pytest.fixture(scope="module")
def resultado_sintetico(zip_sintetico):
    # conftest gera o histórico com seed=7
    return rodar_todas(carregar(zip_sintetico), generos_sinteticos(7))


def test_todas_as_analises_tem_resultado(resultado_sintetico):
    assert list(resultado_sintetico) == ANALISES + COMPARACOES
    for nome in ANALISES:
        assert resultado_sintetico[nome], f"{nome} vazio"
    # Sem Wrapped oficial, as comparações ficam vazias.
    assert all(resultado_sintetico[nome] == [] for nome in COMPARACOES)
    json.dumps(resultado_sintetico)  # serializável
    assert all(isinstance(u["faixa_uri"], str) for u in resultado_sintetico["musicas_que_voltaram"])


def test_wrapped_sintetico_coerente(resultado_sintetico):
    r = resultado_sintetico
    minutos = {m["ano"]: m for m in r["wrapped_minutos"]}
    # conftest: histórico de 2016-03-01 a 2026-11-30; só 2016 começa depois de 1º/jan.
    assert [a for a, m in minutos.items() if m["parcial"]] == [2016]
    for m in minutos.values():
        assert m["minutos"] == pytest.approx(m["minutos_musica"] + m["minutos_podcast"], abs=1)
        assert m["fim"] == f"{m['ano']}-11-15"
    for ano in minutos:
        for tipo in ("artista", "musica"):
            posicoes = [
                w["posicao"]
                for w in r["wrapped_recalculado"]
                if (w["ano"], w["tipo"]) == (ano, tipo)
            ]
            assert posicoes == [1, 2, 3, 4, 5]


def test_coerencia_sintetica(resultado_sintetico):
    r = resultado_sintetico
    geral = r["resumo_geral"][0]
    por_ano = r["resumo_por_ano"]
    assert sum(a["escutas"] for a in por_ano) == geral["escutas"]
    assert sum(a["horas"] for a in por_ano) == pytest.approx(geral["horas"], abs=1)
    assert {t["ano"] for t in r["top_artistas_ano"]} == {a["ano"] for a in por_ano}
    assert all(v["dias_sumida"] >= 365 for v in r["musicas_que_voltaram"])
    assert len(r["fases"]) >= 3
    assert {e["estacao"] for e in r["estacoes"]} == {"verão", "outono", "inverno", "primavera"}
    for ano in {p["ano"] for p in r["plataformas"]}:
        soma = sum(p["participacao"] for p in r["plataformas"] if p["ano"] == ano)
        assert soma == pytest.approx(1, abs=0.01)
    # Gêneros sintéticos cobrem todos os artistas.
    assert all(g["cobertura"] == 1.0 for g in r["generos_por_ano"])
    for ano in {g["ano"] for g in r["generos_por_ano"]}:
        soma = sum(g["participacao"] for g in r["generos_por_ano"] if g["ano"] == ano)
        assert soma == pytest.approx(1, abs=0.01)
    lo_fi_2020 = {g["genero"]: g["participacao"] for g in r["generos_por_ano"] if g["ano"] == 2020}
    assert max(lo_fi_2020, key=lo_fi_2020.get) in {"lo-fi", "indie"}


def _con(tmp_path, dados):
    (tmp_path / "Streaming_History_Audio_2019_0.json").write_text(
        json.dumps(dados), encoding="utf-8"
    )
    con = carregar(tmp_path, fuso="UTC")
    preparar(con)
    return con


def test_sessao_nao_se_parte_com_reproducoes_sobrepostas(tmp_path):
    t0 = datetime(2019, 5, 1, 10, 0)
    con = _con(
        tmp_path,
        [
            # Podcast das 10:00 às 12:00 e duas músicas tocando por cima dele.
            _podcast(t0 + timedelta(hours=2), "Pod", 7_200_000),
            _musica(t0 + timedelta(minutes=33), "M1", "Ana"),
            _musica(t0 + timedelta(minutes=93), "M2", "Ana"),
            # 12:30 em ponto (exatamente 30 min de pausa) continua a mesma sessão...
            _musica(t0 + timedelta(hours=2, minutes=33), "M3", "Ana"),
            # ...e 13:04 (31 min depois do fim anterior) abre outra.
            _musica(t0 + timedelta(hours=3, minutes=7), "M4", "Ana"),
        ],
    )
    (por_ano,) = rodar(con, "sessoes_por_ano")
    assert por_ano["sessoes"] == 2


def test_fase_continua_apesar_de_semestre_sem_escuta(tmp_path):
    con = _con(
        tmp_path,
        [
            _musica(datetime(2019, 3, 1, 12), "A1", "Ana"),
            # Nenhuma escuta no 2º semestre de 2019.
            _musica(datetime(2020, 3, 1, 12), "A1", "Ana"),
            _musica(datetime(2020, 9, 1, 12), "B1", "Beto"),
        ],
    )
    fases = [(f["artista"], f["semestres"]) for f in rodar(con, "fases")]
    assert fases == [("Ana", 2), ("Beto", 1)]


def test_artistas_e_faixas_contam_so_escutas(tmp_path):
    con = _con(
        tmp_path,
        [
            _musica(datetime(2019, 3, 1, 12), "A1", "Ana"),
            # Pulo de 5 s de outro artista: soma nas horas, mas não conta como artista ouvido.
            _musica(datetime(2019, 3, 1, 13), "Z1", "Zeca", ms=5_000, skipped=True),
        ],
    )
    (geral,) = rodar(con, "resumo_geral")
    (ano,) = rodar(con, "resumo_por_ano")
    assert (geral["artistas"], geral["faixas"]) == (1, 1)
    assert (ano["artistas"], ano["faixas"], ano["artistas_novos"]) == (1, 1, 1)


# --- Janela do Wrapped -----------------------------------------------------------------------


@pytest.fixture
def con_wrapped(tmp_path):
    dados = [
        # 2019: o histórico começa em março (janela parcial).
        _musica(datetime(2019, 3, 1, 12), "A1", "Ana"),
        _musica(datetime(2019, 3, 2, 12), "A1", "Ana"),
        _musica(datetime(2019, 6, 1, 12), "C1", "Carla", ms=300_000),
        # Último dia da janela (15/11) entra; começa às 23:40 e termina às 23:50.
        _musica(datetime(2019, 11, 15, 23, 50), "B1", "Beto", ms=600_000),
        # 16/11 fica de fora da janela padrão: senão Beto teria a faixa mais ouvida.
        *[_musica(datetime(2019, 11, 16, 12 + i), "B2", "Beto") for i in range(3)],
        # Pulo curto: soma nos minutos, não entra nos rankings.
        _musica(datetime(2019, 7, 1, 12), "Z1", "Zeca", ms=5_000, skipped=True),
        _podcast(datetime(2019, 5, 1, 12), "Pod", 1_800_000),
        # 2020: janela inteira coberta (o histórico vai até 2021).
        _musica(datetime(2020, 1, 1, 12), "A1", "Ana"),
        _musica(datetime(2020, 12, 20, 12), "C1", "Carla"),
        # 2021: nada dentro da janela.
        _musica(datetime(2021, 12, 1, 12), "A1", "Ana"),
    ]
    return _con(tmp_path, dados)


def test_wrapped_minutos_e_parcial(con_wrapped):
    minutos = {m["ano"]: m for m in rodar(con_wrapped, "wrapped_minutos")}
    assert list(minutos) == [2019, 2020]  # 2021 não tem nada na janela
    m = minutos[2019]
    assert (m["inicio"], m["fim"]) == ("2019-01-01", "2019-11-15")
    # 3 + 3 + 5 + 10 min de música, 5 s de pulo e 30 min de podcast.
    assert (m["minutos"], m["minutos_musica"], m["minutos_podcast"]) == (51, 21, 30)
    assert m["parcial"] is True
    assert minutos[2020]["parcial"] is False and minutos[2020]["minutos"] == 3


def test_wrapped_recalculado_respeita_a_janela(con_wrapped):
    top = rodar(con_wrapped, "wrapped_recalculado")
    de_2019 = [(w["tipo"], w["posicao"], w["nome"], w["artista"]) for w in top if w["ano"] == 2019]
    assert de_2019 == [
        ("artista", 1, "Beto", None),  # 10 min
        ("artista", 2, "Ana", None),  # 6 min
        ("artista", 3, "Carla", None),  # 5 min
        ("musica", 1, "A1", "Ana"),  # 2 escutas
        ("musica", 2, "B1", "Beto"),  # 1 escuta, 10 min
        ("musica", 3, "C1", "Carla"),  # 1 escuta, 5 min
    ]
    beto = next(w for w in top if w["nome"] == "Beto")
    assert (beto["escutas"], beto["minutos"]) == (1, 10)
    assert [(w["ano"], w["tipo"]) for w in top if w["ano"] == 2020] == [
        (2020, "artista"),
        (2020, "musica"),
    ]


def test_wrapped_fim_configuravel(con_wrapped):
    registrar_janela_wrapped(con_wrapped, "11-16")
    top = rodar(con_wrapped, "wrapped_recalculado")
    musicas_2019 = [w["nome"] for w in top if w["ano"] == 2019 and w["tipo"] == "musica"]
    assert musicas_2019[0] == "B2"  # as 3 escutas de 16/11 agora contam
    (m,) = [m for m in rodar(con_wrapped, "wrapped_minutos") if m["ano"] == 2019]
    assert m["fim"] == "2019-11-16" and m["minutos"] == 60
    with pytest.raises(ValueError, match="MM-DD"):
        registrar_janela_wrapped(con_wrapped, "16/11")


def test_ranking_wrapped_vai_alem_do_top_5(con_wrapped):
    ranking = ranking_wrapped(con_wrapped, limite=2)
    assert {r["posicao"] for r in ranking} == {1, 2}
    assert {"ano", "tipo", "posicao", "nome", "artista", "escutas", "minutos"} == set(ranking[0])


def test_rodar_todas_com_wrapped_oficial(con_wrapped):
    oficial = {
        2019: {
            "minutos": 50,
            "artistas": ["beto", "Zeca"],
            "musicas": [{"faixa": "a1", "artista": None}, {"faixa": "B1", "artista": "Ana"}],
        },
        2018: {"minutos": 10, "artistas": [], "musicas": []},
    }
    r = rodar_todas(con_wrapped, wrapped_oficial=oficial)
    assert [(c["nome"], c["posicao_recalculada"]) for c in r["comparacao_wrapped"]] == [
        ("beto", 1),
        ("Zeca", None),  # só tem pulo na janela
        ("a1", 1),
        ("B1", None),  # B1 é do Beto, não da Ana
    ]
    assert r["comparacao_wrapped_minutos"] == [
        {
            "ano": 2018,
            "minutos_oficial": 10,
            "minutos_recalculado": None,
            "diferenca": None,
            "diferenca_pct": None,
        },
        {
            "ano": 2019,
            "minutos_oficial": 50,
            "minutos_recalculado": 51,
            "diferenca": 1,
            "diferenca_pct": 0.02,
        },
    ]

import json
import urllib.parse
from datetime import date

import pytest

from retrospectiva.generos import (
    ClienteMusicBrainz,
    cache_sintetico,
    enriquecer,
    genero_principal,
    gravar_cache,
    ler_cache,
    traduzir,
    user_agent,
)

MBID_CAETANO = "f07dbc2f-317b-470f-bad4-5f1b0eb6faf1"


def _resposta_falsa(url: str) -> dict:
    """Imita a API: busca por nome e consulta de gêneros (formato conferido em 2026-12-10)."""
    partes = urllib.parse.urlparse(url)
    params = urllib.parse.parse_qs(partes.query)
    assert params["fmt"] == ["json"]
    if partes.path.endswith("/artist"):
        consulta = params["query"][0].casefold()
        if "caetano" in consulta:
            return {
                "artists": [
                    {"id": "outro", "name": "Caetano Veloso Tribute", "score": 95},
                    {
                        "id": MBID_CAETANO,
                        "name": "Caetano Veloso",
                        "sort-name": "Veloso, Caetano",
                        "score": 100,
                        "aliases": [{"name": "Caetano Velloso"}],
                    },
                ]
            }
        if "parecido" in consulta:
            return {"artists": [{"id": "x", "name": "Outro Nome", "score": 100}]}
        return {"artists": []}
    assert params["inc"] == ["genres"]
    return {
        "genres": [
            {"name": "bossa nova", "count": 5},
            {"name": "mpb", "count": 12},
            {"name": "electronic", "count": 1},
            {"name": "tropicália", "count": 9},
        ]
    }


class Relogio:
    def __init__(self):
        self.agora = 0.0
        self.dormiu: list[float] = []

    def __call__(self) -> float:
        return self.agora

    def dormir(self, s: float) -> None:
        self.dormiu.append(s)
        self.agora += s


@pytest.fixture
def cliente():
    relogio = Relogio()
    c = ClienteMusicBrainz(_resposta_falsa, intervalo=1.1, dormir=relogio.dormir, relogio=relogio)
    c.relogio = relogio
    return c


def test_acha_por_nome_exato_ignorando_acento_e_caixa(cliente):
    assert cliente.achar_artista("caetano veloso") == MBID_CAETANO
    assert cliente.achar_artista("Caetano Velloso") == MBID_CAETANO  # apelido
    assert cliente.achar_artista("Nome Parecido") is None
    assert cliente.achar_artista("Ninguém") is None


def test_generos_ordenados_por_votos_e_traduzidos(cliente):
    assert cliente.generos(MBID_CAETANO) == ["mpb", "tropicália", "bossa nova"]
    assert traduzir("Electronic") == "eletrônica"
    assert traduzir("forró") == "forró"


def test_respeita_intervalo_entre_requisicoes(cliente):
    cliente.achar_artista("Caetano Veloso")
    cliente.generos(MBID_CAETANO)
    cliente.generos(MBID_CAETANO)
    assert cliente.requisicoes == 3
    assert cliente.relogio.dormiu == [pytest.approx(1.1), pytest.approx(1.1)]


def test_escapa_aspas_na_busca():
    urls = []
    c = ClienteMusicBrainz(lambda u: urls.append(u) or {}, intervalo=0)
    c.achar_artista('Banda "Aspas"')
    consulta = urllib.parse.parse_qs(urllib.parse.urlparse(urls[0]).query)["query"][0]
    assert consulta == 'artist:"Banda \\"Aspas\\""'


def test_enriquecer_usa_e_atualiza_cache(tmp_path, cliente):
    caminho = tmp_path / "generos.json"
    cache = enriquecer(
        ["Caetano Veloso", "Ninguém", "Caetano Veloso"], caminho, cliente, hoje=date(2026, 12, 10)
    )
    assert cache["artistas"]["Caetano Veloso"] == {
        "mbid": MBID_CAETANO,
        "generos": ["mpb", "tropicália", "bossa nova"],
        "consultado_em": "2026-12-10",
    }
    assert cache["artistas"]["Ninguém"]["generos"] == []
    assert json.loads(caminho.read_text("utf-8")) == cache
    feitas = cliente.requisicoes
    # Segunda rodada: nada novo para consultar.
    enriquecer(["Caetano Veloso", "Ninguém"], caminho, cliente)
    assert cliente.requisicoes == feitas
    assert genero_principal(ler_cache(caminho)) == {"Caetano Veloso": "mpb"}


def test_enriquecer_grava_o_parcial_se_interromper(tmp_path):
    def falha_no_segundo(url: str) -> dict:
        if "Segundo" in url:
            raise KeyboardInterrupt
        return {"artists": []}

    caminho = tmp_path / "generos.json"
    with pytest.raises(KeyboardInterrupt):
        enriquecer(["Primeiro", "Segundo"], caminho, ClienteMusicBrainz(falha_no_segundo, 0))
    assert list(ler_cache(caminho)["artistas"]) == ["Primeiro"]


def test_nao_mistura_com_cache_sintetico(tmp_path, cliente):
    caminho = tmp_path / "generos.json"
    caminho.write_text(json.dumps(cache_sintetico({"A": "pop"})), "utf-8")
    with pytest.raises(ValueError, match="MusicBrainz"):
        enriquecer(["A"], caminho, cliente)


def test_cache_invalido(tmp_path):
    caminho = tmp_path / "generos.json"
    caminho.write_text("[]", "utf-8")
    with pytest.raises(ValueError):
        ler_cache(caminho)


def test_user_agent(monkeypatch):
    monkeypatch.delenv("MUSICBRAINZ_CONTATO", raising=False)
    assert user_agent().startswith("spotify-history-genres/")
    monkeypatch.setenv("MUSICBRAINZ_CONTATO", "https://exemplo.org")
    assert user_agent().endswith("( https://exemplo.org )")


def test_buscar_http_espera_e_tenta_de_novo_em_503(monkeypatch):
    import io
    import urllib.error

    from retrospectiva import generos

    respostas = [
        urllib.error.HTTPError("u", 503, "ocupado", {"Retry-After": "3"}, None),
        urllib.error.HTTPError("u", 503, "ocupado", {}, None),
        io.BytesIO(b'{"ok": true}'),
    ]

    def urlopen_falso(pedido, timeout):
        assert pedido.get_header("User-agent").startswith("spotify-history-genres/")
        r = respostas.pop(0)
        if isinstance(r, Exception):
            raise r
        return r

    monkeypatch.setattr(generos.urllib.request, "urlopen", urlopen_falso)
    esperas = []
    assert generos.buscar_http("https://x", dormir=esperas.append) == {"ok": True}
    assert esperas == [3.0, 4.0]


def test_erro_4xx_de_um_artista_nao_trava_a_fila(tmp_path):
    import urllib.error

    def busca(url: str) -> dict:
        if "Ruim" in url:
            raise urllib.error.HTTPError(url, 400, "ruim", {}, None)
        return {"artists": []}

    cache = enriquecer(["Ruim", "Bom"], tmp_path / "g.json", ClienteMusicBrainz(busca, 0))
    assert cache["artistas"]["Ruim"]["erro"] == 400
    assert cache["artistas"]["Bom"]["generos"] == []


def test_cache_com_entrada_malformada(tmp_path):
    caminho = tmp_path / "generos.json"
    caminho.write_text('{"fonte": "musicbrainz", "artistas": {"A": {"generos": "pop"}}}', "utf-8")
    with pytest.raises(ValueError, match="'A'"):
        ler_cache(caminho)
    caminho.write_text("{quebrado", "utf-8")
    with pytest.raises(ValueError, match="JSON"):
        ler_cache(caminho)


def test_buscar_http_tenta_de_novo_em_falha_de_rede(monkeypatch):
    import io
    import urllib.error

    from retrospectiva import generos

    respostas = [urllib.error.URLError("sem rede"), io.BytesIO(b"{}")]

    def urlopen_falso(pedido, timeout):
        r = respostas.pop(0)
        if isinstance(r, Exception):
            raise r
        return r

    monkeypatch.setattr(generos.urllib.request, "urlopen", urlopen_falso)
    esperas = []
    assert generos.buscar_http("https://x", dormir=esperas.append) == {}
    assert esperas == [2.0]


def test_erro_do_servico_interrompe_sem_marcar_o_artista(tmp_path):
    import urllib.error

    caminho = tmp_path / "g.json"

    def bloqueado(url: str) -> dict:
        raise urllib.error.HTTPError(url, 403, "proibido", {}, None)

    with pytest.raises(urllib.error.HTTPError):
        enriquecer(["Ana", "Beto"], caminho, ClienteMusicBrainz(bloqueado, 0))
    assert ler_cache(caminho)["artistas"] == {}

    # Uma entrada antiga com erro 403 (de versões anteriores) é consultada de novo.
    gravar_cache(
        caminho,
        {"fonte": "musicbrainz", "artistas": {"Ana": {"mbid": None, "generos": [], "erro": 403}}},
    )
    cache = enriquecer(["Ana"], caminho, ClienteMusicBrainz(lambda url: {"artists": []}, 0))
    assert "erro" not in cache["artistas"]["Ana"]

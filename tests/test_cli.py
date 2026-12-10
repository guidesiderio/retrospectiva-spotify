import json
import zipfile

import pytest

from retrospectiva import generos as modulo_generos
from retrospectiva.analises import ANALISES, COMPARACOES
from retrospectiva.cli import eh_sintetico, main
from retrospectiva.generos import cache_sintetico, gravar_cache
from retrospectiva.sintetico import generos_sinteticos


@pytest.fixture(autouse=True)
def pasta_isolada(tmp_path, monkeypatch):
    """Caminhos padrão (data/, saida/) relativos à pasta do teste, nunca à do projeto."""
    monkeypatch.chdir(tmp_path)


def test_sintetico_e_gerar(tmp_path, capsys):
    zip_path = tmp_path / "exemplo.zip"
    assert main(["sintetico", "--saida", str(zip_path), "--reproducoes", "3000"]) == 0
    assert eh_sintetico(zip_path)

    saida = tmp_path / "out" / "retrospectiva.json"
    parquet = tmp_path / "out" / "reproducoes.parquet"
    codigo = main(
        ["gerar", "--entrada", str(zip_path), "--saida", str(saida), "--parquet", str(parquet)]
    )
    assert codigo == 0
    doc = json.loads(saida.read_text("utf-8"))
    assert doc["meta"]["demonstracao"] is True
    assert doc["meta"]["fuso"] == "America/Fortaleza"
    assert list(doc["analises"]) == ANALISES + COMPARACOES
    assert parquet.exists()
    assert "escutas" in capsys.readouterr().out


def test_zip_real_nao_e_demonstracao(tmp_path):
    destino = tmp_path / "my_spotify_data.zip"
    with zipfile.ZipFile(destino, "w") as zf:
        zf.writestr("Spotify Extended Streaming History/Streaming_History_Audio_2020_0.json", "[]")
    assert not eh_sintetico(destino)


def test_entrada_inexistente(tmp_path, capsys):
    assert main(["gerar", "--entrada", str(tmp_path / "nada.zip"), "--sem-parquet"]) == 1
    assert "Erro" in capsys.readouterr().err


def _dist_falso(pasta):
    (pasta / "dados").mkdir(parents=True)
    (pasta / "index.html").write_text("<!doctype html><title>site</title>", "utf-8")
    (pasta / "dados" / "retrospectiva.json").write_text('{"demo": true}', "utf-8")
    return pasta


def test_privado_monta_site_com_json_real(tmp_path, zip_sintetico, capsys):
    dist = _dist_falso(tmp_path / "dist")
    destino = tmp_path / "privado" / "site"
    codigo = main(
        [
            "privado",
            "--entrada",
            str(zip_sintetico),
            "--destino",
            str(destino),
            "--sem-build",
            "--sem-servir",
            "--dist",
            str(dist),
        ]
    )
    assert codigo == 0
    assert (destino / "index.html").exists()
    doc = json.loads((destino / "dados" / "retrospectiva.json").read_text("utf-8"))
    assert "analises" in doc
    assert (tmp_path / "privado" / "retrospectiva.json").exists()
    # o dist original continua com a demonstração
    assert json.loads((dist / "dados" / "retrospectiva.json").read_text("utf-8")) == {"demo": True}
    assert "Site privado montado" in capsys.readouterr().out


def test_gerar_com_cache_de_generos(tmp_path, zip_sintetico):
    cache = tmp_path / "generos.json"
    gravar_cache(cache, cache_sintetico(generos_sinteticos(7)))
    saida = tmp_path / "com.json"
    args = ["gerar", "--entrada", str(zip_sintetico), "--saida", str(saida), "--sem-parquet"]
    assert main([*args, "--generos", str(cache)]) == 0
    doc = json.loads(saida.read_text("utf-8"))
    assert doc["meta"]["generos"]["fonte"] == "sintetico"
    assert doc["analises"]["generos_por_ano"] and doc["analises"]["generos_geral"]

    # Sem --generos, usa data/generos.json se existir; --sem-generos desliga.
    assert main(args) == 0
    assert json.loads(saida.read_text("utf-8"))["meta"]["generos"] is None
    gravar_cache(tmp_path / "data" / "generos.json", cache_sintetico(generos_sinteticos(7)))
    assert main(args) == 0
    assert json.loads(saida.read_text("utf-8"))["analises"]["generos_geral"]
    assert main([*args, "--sem-generos"]) == 0
    assert json.loads(saida.read_text("utf-8"))["analises"]["generos_geral"] == []


def test_gerar_com_cache_inexistente(tmp_path, zip_sintetico, capsys):
    args = ["gerar", "--entrada", str(zip_sintetico), "--sem-parquet", "--generos", "nada.json"]
    assert main(args) == 1
    assert "gêneros" in capsys.readouterr().err


def test_comando_generos_consulta_so_os_mais_ouvidos(tmp_path, zip_sintetico, monkeypatch, capsys):
    pedidos = []

    def falso(url):
        pedidos.append(url)
        return {"artists": []}

    monkeypatch.setattr(modulo_generos, "buscar_http", falso)
    monkeypatch.setattr(modulo_generos, "INTERVALO_S", 0)
    cache = tmp_path / "g.json"
    args = ["generos", "--entrada", str(zip_sintetico), "--cache", str(cache), "--limite", "3"]
    assert main(args) == 0
    dados = json.loads(cache.read_text("utf-8"))
    assert len(dados["artistas"]) == 3 and len(pedidos) == 3
    assert "Gêneros encontrados para 0 de 3" in capsys.readouterr().out


def test_fuso_invalido_e_historico_vazio_dao_erro_sem_traceback(tmp_path, capsys):
    zip_path = tmp_path / "exemplo.zip"
    assert main(["sintetico", "--saida", str(zip_path), "--reproducoes", "500"]) == 0
    assert main(["gerar", "--entrada", str(zip_path), "--sem-parquet", "--fuso", "Fortaleza"]) == 1
    assert "Fuso horário desconhecido" in capsys.readouterr().err

    pasta = tmp_path / "vazio"
    pasta.mkdir()
    (pasta / "Streaming_History_Audio_2020_0.json").write_text("[]", "utf-8")
    assert main(["gerar", "--entrada", str(pasta), "--sem-parquet"]) == 1
    assert "nenhuma reprodução" in capsys.readouterr().err

    (pasta / "Streaming_History_Audio_2020_0.json").write_text('{"ts": 1}', "utf-8")
    assert main(["gerar", "--entrada", str(pasta), "--sem-parquet"]) == 1
    assert "Erro" in capsys.readouterr().err

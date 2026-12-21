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


def test_gerar_com_titular(tmp_path, zip_sintetico):
    saida = tmp_path / "r.json"
    args = ["gerar", "--entrada", str(zip_sintetico), "--saida", str(saida), "--sem-parquet"]
    assert main([*args, "--titular", "  Fulana  "]) == 0
    assert json.loads(saida.read_text("utf-8"))["meta"]["titular"] == "Fulana"
    assert main(args) == 0
    assert json.loads(saida.read_text("utf-8"))["meta"]["titular"] is None


def test_publicar_monta_saida_prebuilt_sem_deploy(tmp_path, zip_sintetico, capsys):
    dist = _dist_falso(tmp_path / "dist")
    projeto = tmp_path / "project.json"
    projeto.write_text('{"projectId": "prj_x", "orgId": "team_x"}', "utf-8")
    destino = tmp_path / "privado" / "publicar"
    args = [
        "publicar",
        "--entrada",
        str(zip_sintetico),
        "--destino",
        str(destino),
        "--sem-build",
        "--sem-deploy",
        "--dist",
        str(dist),
        "--projeto",
        str(projeto),
        "--titular",
        "Fulana",
    ]
    assert main(args) == 0
    estatico = destino / ".vercel" / "output" / "static"
    assert (estatico / "index.html").exists()
    doc = json.loads((estatico / "dados" / "retrospectiva.json").read_text("utf-8"))
    assert doc["meta"]["titular"] == "Fulana" and "analises" in doc
    assert json.loads((destino / ".vercel" / "output" / "config.json").read_text()) == {
        "version": 3
    }
    assert (destino / ".vercel" / "project.json").read_text("utf-8") == projeto.read_text("utf-8")
    # o marcador fica fora do que é publicado e permite remontar por cima
    assert not (estatico / ".retrospectiva-privado").exists()
    assert main(args) == 0
    # o dist original continua com a demonstração
    assert json.loads((dist / "dados" / "retrospectiva.json").read_text("utf-8")) == {"demo": True}
    assert "montado em" in capsys.readouterr().out


def test_publicar_recusa_pasta_alheia_e_sem_link_da_vercel(tmp_path, zip_sintetico, capsys):
    dist = _dist_falso(tmp_path / "dist")
    base = ["publicar", "--entrada", str(zip_sintetico), "--sem-build", "--sem-deploy"]
    base += ["--dist", str(dist)]
    alheia = tmp_path / "minha-pasta"
    alheia.mkdir()
    (alheia / "importante.txt").write_text("não apagar", "utf-8")
    projeto = tmp_path / "project.json"
    projeto.write_text("{}", "utf-8")
    assert main([*base, "--destino", str(alheia), "--projeto", str(projeto)]) == 1
    assert (alheia / "importante.txt").exists()
    sem_link = ["--destino", str(tmp_path / "p"), "--projeto", str(tmp_path / "nao.json")]
    assert main([*base, *sem_link]) == 1
    assert "vercel link" in capsys.readouterr().err


def test_publicar_recusado_nao_deixa_json_real_para_tras(tmp_path, zip_sintetico):
    dist = _dist_falso(tmp_path / "dist")
    projeto = tmp_path / "project.json"
    projeto.write_text("{}", "utf-8")
    # destino dentro do dist: recusado antes de gerar qualquer coisa
    args = ["publicar", "--entrada", str(zip_sintetico), "--sem-build", "--sem-deploy"]
    args += ["--dist", str(dist), "--projeto", str(projeto), "--destino", str(dist / "x")]
    antes = {p for p in tmp_path.rglob("*") if p.is_file()}
    assert main(args) == 1
    novos = {p for p in tmp_path.rglob("*") if p.is_file()} - antes
    assert not [p for p in novos if p.suffix == ".json"]


def test_titular_longo_e_cortado_em_60(tmp_path, zip_sintetico):
    saida = tmp_path / "r.json"
    args = ["gerar", "--entrada", str(zip_sintetico), "--saida", str(saida), "--sem-parquet"]
    assert main([*args, "--titular", "x" * 100]) == 0
    assert json.loads(saida.read_text("utf-8"))["meta"]["titular"] == "x" * 60


def test_enviar_vercel(tmp_path, monkeypatch):
    from retrospectiva import privado as modulo_privado

    monkeypatch.setattr(modulo_privado.shutil, "which", lambda nome: None)
    with pytest.raises(FileNotFoundError, match="Vercel CLI"):
        modulo_privado.enviar_vercel(tmp_path)

    chamadas = []
    monkeypatch.setattr(modulo_privado.shutil, "which", lambda nome: "C:/bin/vercel.CMD")
    monkeypatch.setattr(
        modulo_privado.subprocess, "run", lambda cmd, **kw: chamadas.append((cmd, kw))
    )
    modulo_privado.enviar_vercel(tmp_path)
    assert chamadas == [
        (
            ["C:/bin/vercel.CMD", "deploy", "--prebuilt", "--prod", "--yes"],
            {"cwd": tmp_path, "check": True},
        )
    ]

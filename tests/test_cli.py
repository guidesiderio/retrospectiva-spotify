import json
import zipfile

from retrospectiva.analises import ANALISES
from retrospectiva.cli import eh_sintetico, main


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
    assert list(doc["analises"]) == ANALISES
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

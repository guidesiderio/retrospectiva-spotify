import pytest

from retrospectiva.privado import montar_site_privado


def _dist(pasta):
    pasta.mkdir(parents=True)
    (pasta / "index.html").write_text("ok", "utf-8")
    return pasta


def test_remonta_por_cima_de_site_anterior(tmp_path):
    dist = _dist(tmp_path / "dist")
    json_real = tmp_path / "real.json"
    json_real.write_text('{"a": 1}', "utf-8")
    destino = tmp_path / "saida"
    montar_site_privado(json_real, dist, destino)
    (destino / "lixo.txt").write_text("velho", "utf-8")
    montar_site_privado(json_real, dist, destino)
    assert not (destino / "lixo.txt").exists()
    assert (destino / "dados" / "retrospectiva.json").read_text("utf-8") == '{"a": 1}'


def test_nao_apaga_pasta_que_nao_e_site(tmp_path):
    dist = _dist(tmp_path / "dist")
    json_real = tmp_path / "real.json"
    json_real.write_text("{}", "utf-8")
    destino = tmp_path / "documentos"
    destino.mkdir()
    (destino / "importante.txt").write_text("não apague", "utf-8")
    with pytest.raises(ValueError, match="não parece um site"):
        montar_site_privado(json_real, dist, destino)
    assert (destino / "importante.txt").exists()


def test_exige_site_construido(tmp_path):
    with pytest.raises(FileNotFoundError, match=r"index\.html"):
        montar_site_privado(tmp_path / "x.json", tmp_path / "sem-dist", tmp_path / "d")

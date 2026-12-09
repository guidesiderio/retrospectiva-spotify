import retrospectiva


def test_versao():
    assert retrospectiva.__version__
    assert retrospectiva.FUSO_PADRAO == "America/Fortaleza"

from datetime import date
from pathlib import Path

import pytest

from retrospectiva.sintetico import escrever_zip, gerar_registros


@pytest.fixture(scope="session")
def registros_pequenos() -> list[dict]:
    """Histórico sintético menor (cerca de 12 mil reproduções) para os testes."""
    return gerar_registros(seed=7, inicio=date(2016, 3, 1), fim=date(2026, 11, 30), alvo=12_000)


@pytest.fixture(scope="session")
def zip_sintetico(tmp_path_factory, registros_pequenos) -> Path:
    destino = tmp_path_factory.mktemp("spotify") / "my_spotify_data.zip"
    return escrever_zip(registros_pequenos, destino)

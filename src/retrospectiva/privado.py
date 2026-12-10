"""Modo privado: monta o site com os dados reais numa pasta local e serve só para esta máquina.

Nada sai do computador: o JSON real fica em `privado/` (fora do git) e o servidor escuta
apenas em 127.0.0.1.
"""

from __future__ import annotations

import functools
import http.server
import shutil
import subprocess
from pathlib import Path

PASTA_SITE = Path("site")
DIST_PADRAO = PASTA_SITE / "dist"
DESTINO_PADRAO = Path("privado/site")
# Arquivo que marca uma pasta montada por este módulo; só pastas com ele podem ser apagadas.
MARCADOR = ".retrospectiva-privado"


def construir_site(pasta_site: Path = PASTA_SITE) -> Path:
    """Roda `npm run build` no site e devolve a pasta `dist`."""
    npm = shutil.which("npm")
    if npm is None:
        raise FileNotFoundError(
            "npm não encontrado. Instale o Node.js (https://nodejs.org) ou use --sem-build "
            "com um site/dist já construído."
        )
    if not (pasta_site / "node_modules").exists():
        subprocess.run([npm, "ci"], cwd=pasta_site, check=True)
    subprocess.run([npm, "run", "build"], cwd=pasta_site, check=True)
    return pasta_site / "dist"


def _pode_apagar(pasta: Path) -> bool:
    """Só apaga o destino se ele estiver vazio ou tiver o marcador de um site montado antes."""
    return not any(pasta.iterdir()) or (pasta / MARCADOR).exists()


def _sobrepoe(a: Path, b: Path) -> bool:
    """True se as pastas forem a mesma ou uma estiver dentro da outra."""
    a, b = a.resolve(), b.resolve()
    return a == b or a in b.parents or b in a.parents


def montar_site_privado(json_real: Path, dist: Path, destino: Path = DESTINO_PADRAO) -> Path:
    """Copia o site construído para `destino` e troca o JSON de demonstração pelo real."""
    if not (dist / "index.html").exists():
        raise FileNotFoundError(
            f"{dist} não tem index.html: construa o site antes (npm run build)."
        )
    if not json_real.exists():
        raise FileNotFoundError(f"JSON não encontrado: {json_real}")
    for protegida in (dist, PASTA_SITE):
        if protegida.exists() and _sobrepoe(destino, protegida):
            raise ValueError(
                f"{destino} se sobrepõe a {protegida}; escolha uma pasta fora do site "
                "(o padrão é privado/site)."
            )
    if destino.is_file():
        raise ValueError(f"{destino} é um arquivo; escolha uma pasta.")
    if destino.exists():
        if not _pode_apagar(destino):
            raise ValueError(
                f"{destino} já existe e não parece um site montado; escolha outra pasta."
            )
        shutil.rmtree(destino)
    shutil.copytree(dist, destino)
    (destino / MARCADOR).write_text("Pasta montada por `retrospectiva privado`.\n", "utf-8")
    (destino / "dados").mkdir(exist_ok=True)
    shutil.copyfile(json_real, destino / "dados" / "retrospectiva.json")
    return destino


def servir(pasta: Path, porta: int = 8000) -> None:
    """Serve a pasta em http://127.0.0.1:<porta>/ até Ctrl+C."""
    manipulador = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(pasta))
    with http.server.ThreadingHTTPServer(("127.0.0.1", porta), manipulador) as servidor:
        print(f"Retrospectiva privada em http://127.0.0.1:{porta}/  (Ctrl+C para parar)")
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            print("\nServidor parado.")

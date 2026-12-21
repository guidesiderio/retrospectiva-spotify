"""Modo privado: monta o site com os dados reais numa pasta local e serve só para esta máquina.

Nada sai do computador: o JSON real fica em `privado/` (fora do git) e o servidor escuta
apenas em 127.0.0.1. A exceção é `montar_publicacao` + `enviar_vercel`, usados pelo comando
`publicar`, que mandam o site com o JSON real direto para a Vercel (sem passar pelo git).
"""

from __future__ import annotations

import functools
import http.server
import json
import shutil
import subprocess
from pathlib import Path

PASTA_SITE = Path("site")
DIST_PADRAO = PASTA_SITE / "dist"
DESTINO_PADRAO = Path("privado/site")
# Arquivo que marca uma pasta montada por este módulo; só pastas com ele podem ser apagadas.
MARCADOR = ".retrospectiva-privado"
PUBLICAR_PADRAO = Path("privado/publicar")
# Criado por `vercel link` dentro de site/; diz para qual projeto da Vercel o deploy vai.
PROJETO_VERCEL = PASTA_SITE / ".vercel" / "project.json"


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
    preparar_destino(destino, dist)
    shutil.copytree(dist, destino)
    (destino / MARCADOR).write_text("Pasta montada por `retrospectiva privado`.\n", "utf-8")
    (destino / "dados").mkdir(exist_ok=True)
    shutil.copyfile(json_real, destino / "dados" / "retrospectiva.json")
    return destino


def validar_destino(destino: Path, dist: Path = DIST_PADRAO) -> None:
    """Recusa destinos que se sobrepõem ao site ou ao dist, arquivos e pastas alheias."""
    for protegida in (dist, DIST_PADRAO, PASTA_SITE):
        if protegida.exists() and _sobrepoe(destino, protegida):
            raise ValueError(
                f"{destino} se sobrepõe a {protegida}; escolha uma pasta fora do site "
                "(os padrões ficam em privado/)."
            )
    if destino.is_file():
        raise ValueError(f"{destino} é um arquivo; escolha uma pasta.")
    if destino.exists() and not _pode_apagar(destino):
        raise ValueError(f"{destino} já existe e não parece um site montado; escolha outra pasta.")


def preparar_destino(destino: Path, dist: Path = DIST_PADRAO) -> None:
    """Valida o destino e apaga o que um comando anterior montou nele (com o marcador)."""
    validar_destino(destino, dist)
    if destino.exists():
        shutil.rmtree(destino)


def montar_publicacao(
    json_real: Path, dist: Path, destino: Path = PUBLICAR_PADRAO, projeto: Path = PROJETO_VERCEL
) -> Path:
    """Monta `destino` no formato da Build Output API v3 da Vercel, com o JSON real no lugar
    da demonstração, pronto para `vercel deploy --prebuilt` (a Vercel não constrói nada).

    destino/.vercel/project.json          (cópia do link de site/.vercel)
    destino/.vercel/output/config.json
    destino/.vercel/output/static/...     (o site, com dados/retrospectiva.json real)
    """
    if not (dist / "index.html").exists():
        raise FileNotFoundError(
            f"{dist} não tem index.html: construa o site antes (npm run build)."
        )
    if not json_real.exists():
        raise FileNotFoundError(f"JSON não encontrado: {json_real}")
    if not projeto.exists():
        raise FileNotFoundError(
            f"{projeto} não existe. Ligue o site ao projeto da Vercel antes: "
            "cd site && vercel link --project retrospectiva-spotify --yes"
        )
    preparar_destino(destino, dist)
    saida = destino / ".vercel" / "output"
    estatico = saida / "static"
    shutil.copytree(dist, estatico)
    (estatico / "dados").mkdir(exist_ok=True)
    shutil.copyfile(json_real, estatico / "dados" / "retrospectiva.json")
    (saida / "config.json").write_text(json.dumps({"version": 3}), "utf-8")
    shutil.copyfile(projeto, destino / ".vercel" / "project.json")
    # O marcador fica na raiz, fora de .vercel/output: não é publicado.
    (destino / MARCADOR).write_text("Pasta montada por `retrospectiva publicar`.\n", "utf-8")
    return destino


def enviar_vercel(pasta: Path) -> None:
    """`vercel deploy --prebuilt --prod` na pasta montada por `montar_publicacao`."""
    vercel = shutil.which("vercel")
    if vercel is None:
        raise FileNotFoundError(
            "Vercel CLI não encontrada. Instale com `npm i -g vercel` e faça `vercel login`."
        )
    subprocess.run([vercel, "deploy", "--prebuilt", "--prod", "--yes"], cwd=pasta, check=True)


def servir(pasta: Path, porta: int = 8000) -> None:
    """Serve a pasta em http://127.0.0.1:<porta>/ até Ctrl+C."""
    manipulador = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(pasta))
    with http.server.ThreadingHTTPServer(("127.0.0.1", porta), manipulador) as servidor:
        print(f"Retrospectiva privada em http://127.0.0.1:{porta}/  (Ctrl+C para parar)")
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            print("\nServidor parado.")

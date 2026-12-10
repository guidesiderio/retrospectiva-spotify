"""Enriquecimento opcional com gêneros musicais via MusicBrainz (API aberta, sem conta).

O histórico do Spotify não traz gênero. Este módulo busca cada artista no MusicBrainz, pega o
MBID e consulta os gêneros votados pela comunidade. O resultado fica num cache JSON
(`data/generos.json` por padrão), então cada artista é consultado uma vez só.

Só o **nome do artista** sai do computador; nada do histórico (horários, faixas, contas) é
enviado. A API pede no máximo 1 requisição por segundo e um User-Agent identificável.
"""

from __future__ import annotations

import json
import os
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterable
from datetime import date
from pathlib import Path

URL_BASE = "https://musicbrainz.org/ws/2"
USER_AGENT_BASE = "spotify-history-genres/0.1"
INTERVALO_S = 1.1
CACHE_PADRAO = Path("data/generos.json")
MAX_GENEROS = 3
# Erros HTTP que dizem respeito ao nome consultado; ficam gravados no cache.
ERROS_DO_ARTISTA = frozenset({400, 404})

# Nomes do MusicBrainz (em inglês) que ficam melhores em português. O resto passa como está.
TRADUCAO = {
    "electronic": "eletrônica",
    "classical": "clássica",
    "alternative rock": "rock alternativo",
    "latin": "latina",
    "christian": "cristã",
    "singer-songwriter": "cantor-compositor",
    "soundtrack": "trilha sonora",
    "children's music": "infantil",
    "brazilian music": "música brasileira",
    "dance-pop": "dance pop",
    "lo-fi hip hop": "lo-fi",
}

Busca = Callable[[str], dict]


def traduzir(genero: str) -> str:
    g = genero.strip().lower()
    return TRADUCAO.get(g, g)


def _chave(nome: str) -> str:
    """Compara nomes sem diferença de maiúsculas, acentos e espaços extras."""
    sem_acento = unicodedata.normalize("NFKD", nome)
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return " ".join(sem_acento.casefold().split())


def _escapar_lucene(texto: str) -> str:
    return texto.replace("\\", "\\\\").replace('"', '\\"')


def user_agent() -> str:
    """User-Agent genérico; `MUSICBRAINZ_CONTATO` (e-mail ou URL) entra se você definir."""
    contato = os.environ.get("MUSICBRAINZ_CONTATO", "").strip()
    sufixo = contato or "https://musicbrainz.org/doc/MusicBrainz_API"
    return f"{USER_AGENT_BASE} ( {sufixo} )"


TENTATIVAS = 5


def _espera_503(erro: urllib.error.HTTPError, tentativa: int) -> float:
    """Usa o Retry-After do servidor quando vem; senão 2, 4, 8, 16 s."""
    try:
        return max(1.0, float(erro.headers.get("Retry-After", "")))
    except (TypeError, ValueError):
        return 2.0 * 2**tentativa


def buscar_http(url: str, dormir: Callable[[float], None] = time.sleep) -> dict:
    """GET com o User-Agent exigido; em 503 (limite de taxa) espera e tenta de novo."""
    pedido = urllib.request.Request(url, headers={"User-Agent": user_agent()})
    for tentativa in range(TENTATIVAS):
        try:
            with urllib.request.urlopen(pedido, timeout=20) as resposta:
                return json.load(resposta)
        except urllib.error.HTTPError as erro:
            if erro.code == 404:
                return {}
            if erro.code in (429, 503) and tentativa < TENTATIVAS - 1:
                dormir(_espera_503(erro, tentativa))
                continue
            raise
        except (urllib.error.URLError, TimeoutError):
            # Soluço de rede: mesma espera crescente do 503.
            if tentativa < TENTATIVAS - 1:
                dormir(2.0 * 2**tentativa)
                continue
            raise
    return {}


class ClienteMusicBrainz:
    """Busca o artista e os gêneros, respeitando o intervalo mínimo entre requisições."""

    def __init__(
        self,
        buscar: Busca | None = None,
        intervalo: float | None = None,
        dormir: Callable[[float], None] = time.sleep,
        relogio: Callable[[], float] = time.monotonic,
    ):
        # Padrões resolvidos na hora (e não na definição) para os testes poderem trocá-los.
        self._buscar = buscar or buscar_http
        self._intervalo = INTERVALO_S if intervalo is None else intervalo
        self._dormir = dormir
        self._relogio = relogio
        self._ultima: float | None = None
        self.requisicoes = 0

    def _get(self, caminho: str, params: dict[str, str]) -> dict:
        if self._ultima is not None:
            espera = self._intervalo - (self._relogio() - self._ultima)
            if espera > 0:
                self._dormir(espera)
        url = f"{URL_BASE}/{caminho}?{urllib.parse.urlencode({**params, 'fmt': 'json'})}"
        try:
            return self._buscar(url)
        finally:
            self._ultima = self._relogio()
            self.requisicoes += 1

    def achar_artista(self, nome: str) -> str | None:
        """MBID do artista cujo nome (ou apelido) bate com `nome`; None se não houver."""
        dados = self._get("artist", {"query": f'artist:"{_escapar_lucene(nome)}"', "limit": "5"})
        alvo = _chave(nome)
        for artista in dados.get("artists", []):
            if artista.get("score", 0) < 80:
                continue
            nomes = [artista.get("name", ""), artista.get("sort-name", "")]
            nomes += [a.get("name", "") for a in artista.get("aliases", []) or []]
            if any(_chave(n) == alvo for n in nomes if n):
                return artista.get("id")
        return None

    def generos(self, mbid: str) -> list[str]:
        """Até `MAX_GENEROS` gêneros (já traduzidos), do mais votado para o menos votado."""
        dados = self._get(f"artist/{mbid}", {"inc": "genres"})
        votados = sorted(
            (g for g in dados.get("genres", []) if g.get("name")),
            key=lambda g: (-g.get("count", 0), g["name"]),
        )
        saida: list[str] = []
        for g in votados:
            nome = traduzir(g["name"])
            if nome not in saida:
                saida.append(nome)
            if len(saida) == MAX_GENEROS:
                break
        return saida


# ---------- cache ----------


def ler_cache(caminho: Path) -> dict:
    if not caminho.exists():
        return {"fonte": "musicbrainz", "artistas": {}}
    try:
        dados = json.loads(caminho.read_text("utf-8"))
    except json.JSONDecodeError as erro:
        raise ValueError(f"{caminho} não é um JSON válido: {erro}") from erro
    if not isinstance(dados, dict) or not isinstance(dados.get("artistas"), dict):
        raise ValueError(f"{caminho} não é um cache de gêneros válido.")
    for artista, info in dados["artistas"].items():
        generos = info.get("generos") if isinstance(info, dict) else None
        if not isinstance(generos, list) or not all(isinstance(g, str) for g in generos):
            raise ValueError(
                f'{caminho}: a entrada de {artista!r} precisa ter "generos" como lista de '
                "textos; corrija ou apague essa entrada."
            )
    return dados


def gravar_cache(caminho: Path, cache: dict) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_suffix(".tmp")
    temporario.write_text(json.dumps(cache, ensure_ascii=False, indent=1, sort_keys=True), "utf-8")
    temporario.replace(caminho)


def genero_principal(cache: dict) -> dict[str, str]:
    """artista → gênero mais votado (artistas sem gênero ficam de fora)."""
    return {
        artista: info["generos"][0]
        for artista, info in cache.get("artistas", {}).items()
        if isinstance(info, dict) and info.get("generos")
    }


def enriquecer(
    artistas: Iterable[str],
    caminho_cache: Path = CACHE_PADRAO,
    cliente: ClienteMusicBrainz | None = None,
    hoje: date | None = None,
    progresso: Callable[[int, int, str], None] | None = None,
) -> dict:
    """Consulta os artistas que ainda não estão no cache e grava o cache a cada 10 novos.

    Artistas não encontrados também ficam no cache (com lista vazia) para não serem
    consultados de novo; apague a entrada do arquivo para forçar outra tentativa.
    """
    cliente = cliente or ClienteMusicBrainz()
    hoje = hoje or date.today()
    cache = ler_cache(caminho_cache)
    if cache.get("fonte") != "musicbrainz":
        raise ValueError(f"{caminho_cache} não veio do MusicBrainz; use outro --cache.")
    faltando = [a for a in dict.fromkeys(artistas) if precisa_consultar(cache["artistas"].get(a))]
    try:
        for i, artista in enumerate(faltando, start=1):
            entrada: dict = {"mbid": None, "generos": [], "consultado_em": hoje.isoformat()}
            try:
                entrada["mbid"] = cliente.achar_artista(artista)
                if entrada["mbid"]:
                    entrada["generos"] = cliente.generos(entrada["mbid"])
            except urllib.error.HTTPError as erro:
                # 400/404 de um nome específico não podem travar a fila para sempre. Os demais
                # (401, 403, 429, 5xx) dizem respeito ao serviço, não ao artista: interrompem a
                # rodada sem marcar ninguém, e o artista é consultado de novo na próxima.
                if erro.code not in ERROS_DO_ARTISTA:
                    raise
                entrada["erro"] = erro.code
            cache["artistas"][artista] = entrada
            if progresso:
                progresso(i, len(faltando), artista)
            if i % 10 == 0:
                gravar_cache(caminho_cache, cache)
    finally:
        # Ctrl+C ou erro de rede no meio: o que já foi consultado não se perde.
        gravar_cache(caminho_cache, cache)
    return cache


def precisa_consultar(entrada: dict | None) -> bool:
    """Artista fora do cache, ou que ficou com um erro que não é culpa do nome."""
    if entrada is None:
        return True
    erro = entrada.get("erro") if isinstance(entrada, dict) else None
    return erro is not None and erro not in ERROS_DO_ARTISTA


def cache_sintetico(mapa: dict[str, str]) -> dict:
    """Cache no mesmo formato, com os gêneros que o gerador sintético atribuiu."""
    return {
        "fonte": "sintetico",
        "artistas": {a: {"mbid": None, "generos": [g]} for a, g in sorted(mapa.items())},
    }

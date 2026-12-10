"""Comparação com o Wrapped oficial: janela, leitura do arquivo digitado e demonstração.

O Spotify não divulga o corte do Wrapped; conta de 1º de janeiro até "início/meados de
novembro". O padrão aqui é 15 de novembro, inclusive (configurável com `--wrapped-fim`).
O Wrapped oficial de cada ano é digitado pelo usuário em `data/wrapped.toml`.
"""

from __future__ import annotations

import json
import random
import re
import tomllib
import unicodedata
from datetime import date
from pathlib import Path

FIM_PADRAO = "11-15"
ARQUIVO_PADRAO = Path("data/wrapped.toml")
# O cartão do Wrapped mostra 5 itens; aceitamos até 10 para quem copia da playlist
# "Suas músicas favoritas de AAAA" ou de anos em que o Wrapped mostrou mais.
MAX_ITENS = 10
# Até onde procurar um item oficial no ranking recalculado.
LIMITE_BUSCA = 100
CHAVES_ANO = {"minutos", "artistas", "musicas"}
CHAVES_MUSICA = {"faixa", "artista"}
ANO_MIN, ANO_MAX = 2008, 2099  # o Spotify foi lançado em 2008


def validar_fim(texto: str) -> tuple[int, int]:
    """`'MM-DD'` → (mês, dia). Aceita só datas que existem em todo ano (29/02 não)."""
    m = re.fullmatch(r"(\d{2})-(\d{2})", str(texto).strip())
    if not m:
        raise ValueError(f"Fim da janela do Wrapped inválido: {texto!r} (use MM-DD, ex.: 11-15).")
    mes, dia = int(m.group(1)), int(m.group(2))
    try:
        date(2001, mes, dia)  # 2001 não é bissexto
    except ValueError:
        raise ValueError(
            f"Fim da janela do Wrapped inválido: {texto!r} (data inexistente ou 29/02)."
        ) from None
    return mes, dia


def normalizar(nome: str) -> str:
    """Forma de comparação: sem acentos, sem diferença de caixa, espaços colapsados."""
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFKD", nome) if not unicodedata.combining(c)
    )
    return " ".join(sem_acento.casefold().split())


# --- Leitura e validação do arquivo digitado ---------------------------------------------------


def _texto(valor, onde: str) -> str:
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"{onde}: esperava um texto não vazio, veio {valor!r}.")
    return valor.strip()


def _lista(valor, onde: str) -> list:
    if not isinstance(valor, list):
        raise ValueError(f"{onde}: esperava uma lista entre colchetes, veio {valor!r}.")
    if len(valor) > MAX_ITENS:
        raise ValueError(f"{onde}: no máximo {MAX_ITENS} itens (o cartão do Wrapped mostra 5).")
    return valor


def _validar_ano(chave: str, dados, origem: str) -> tuple[int, dict]:
    if not re.fullmatch(r"\d{4}", chave) or not ANO_MIN <= int(chave) <= ANO_MAX:
        raise ValueError(
            f"{origem}: chave de ano inválida [{chave}] (use o ano com 4 dígitos, ex.: [2024])."
        )
    ano = int(chave)
    if not isinstance(dados, dict):
        raise ValueError(
            f"{origem}: [{ano}] precisa ser uma seção com minutos, artistas e musicas."
        )
    sobra = set(dados) - CHAVES_ANO
    if sobra:
        raise ValueError(
            f"{origem}: em [{ano}], chave desconhecida {sorted(sobra)} "
            f"(as aceitas são minutos, artistas e musicas)."
        )

    minutos = dados.get("minutos")
    if minutos is not None and (
        not isinstance(minutos, int) or isinstance(minutos, bool) or minutos < 0
    ):
        raise ValueError(
            f"{origem}: em [{ano}], minutos precisa ser um inteiro ≥ 0 sem aspas "
            f"nem ponto de milhar, veio {minutos!r}."
        )

    artistas = [
        _texto(a, f"{origem}: em [{ano}], artistas[{i}]")
        for i, a in enumerate(_lista(dados.get("artistas", []), f"{origem}: em [{ano}], artistas"))
    ]
    if len({normalizar(a) for a in artistas}) < len(artistas):
        raise ValueError(f"{origem}: em [{ano}], artistas tem nome repetido.")

    musicas = []
    for i, item in enumerate(_lista(dados.get("musicas", []), f"{origem}: em [{ano}], musicas")):
        onde = f"{origem}: em [{ano}], musicas[{i}]"
        if isinstance(item, str):
            musicas.append({"faixa": _texto(item, onde), "artista": None})
        elif isinstance(item, dict):
            sobra = set(item) - CHAVES_MUSICA
            if sobra or "faixa" not in item:
                raise ValueError(
                    f'{onde}: use {{ faixa = "...", artista = "..." }} (artista é opcional).'
                )
            artista = item.get("artista")
            musicas.append(
                {
                    "faixa": _texto(item["faixa"], f"{onde}.faixa"),
                    "artista": None if artista is None else _texto(artista, f"{onde}.artista"),
                }
            )
        else:
            raise ValueError(f"{onde}: esperava um texto ou {{ faixa = ..., artista = ... }}.")
    chaves = [(normalizar(m["faixa"]), normalizar(m["artista"] or "")) for m in musicas]
    if len(set(chaves)) < len(chaves):
        raise ValueError(f"{origem}: em [{ano}], musicas tem item repetido.")

    return ano, {"minutos": minutos, "artistas": artistas, "musicas": musicas}


def validar_wrapped(bruto: dict, origem: str = "wrapped.toml") -> dict:
    """Valida o conteúdo já lido do TOML. Devolve `{fonte, anos: {ano: {...}}}`."""
    sintetico = bruto.get("sintetico", False)
    if not isinstance(sintetico, bool):
        raise ValueError(f"{origem}: sintetico precisa ser true ou false.")
    anos = dict(sorted(_validar_ano(k, v, origem) for k, v in bruto.items() if k != "sintetico"))
    return {"fonte": "sintetico" if sintetico else "arquivo", "anos": anos}


def ler_wrapped(caminho: Path) -> dict:
    """Lê e valida o Wrapped oficial digitado (TOML). Erros viram ValueError com o motivo."""
    try:
        # utf-8-sig: o Bloco de Notas ("UTF-8 com BOM") e o `Out-File` do PowerShell 5 gravam
        # um BOM no início, que o tomllib recusa.
        bruto = tomllib.loads(Path(caminho).read_text("utf-8-sig"))
    except tomllib.TOMLDecodeError as erro:
        raise ValueError(f"{caminho} não é um TOML válido: {erro}") from None
    return validar_wrapped(bruto, str(caminho))


def _toml_texto(s: str) -> str:
    # Strings básicas do TOML aceitam os mesmos escapes do JSON (\" \\ \n \uXXXX).
    return json.dumps(s, ensure_ascii=False)


def para_toml(anos: dict[int, dict], cabecalho: str = "", sintetico: bool = False) -> str:
    """Escreve no formato de `data/wrapped.toml` (o inverso de `ler_wrapped`)."""
    linhas = [f"# {linha}".rstrip() for linha in cabecalho.splitlines()]
    if sintetico:
        linhas.append("sintetico = true")
    for ano, dados in sorted(anos.items()):
        linhas += ["", f"[{ano}]"]
        if dados.get("minutos") is not None:
            linhas.append(f"minutos = {dados['minutos']}")
        if dados.get("artistas"):
            linhas.append(f"artistas = [{', '.join(_toml_texto(a) for a in dados['artistas'])}]")
        if dados.get("musicas"):
            itens = [
                _toml_texto(m["faixa"])
                if m.get("artista") is None
                else f"{{ faixa = {_toml_texto(m['faixa'])}, "
                f"artista = {_toml_texto(m['artista'])} }}"
                for m in dados["musicas"]
            ]
            linhas.append("musicas = [")
            linhas += [f"    {item}," for item in itens]
            linhas.append("]")
    return "\n".join(linhas) + "\n"


# --- Comparação --------------------------------------------------------------------------------


def comparar_rankings(anos: dict[int, dict], ranking: list[dict]) -> list[dict]:
    """Posição de cada item do Wrapped oficial no ranking recalculado da janela do mesmo ano.

    `ranking` tem linhas `{ano, tipo, posicao, nome, artista}` (até `LIMITE_BUSCA`).
    Para música com artista informado, o artista também precisa bater; sem artista, vale a
    melhor posição de uma faixa com aquele nome.
    """
    melhores: dict[tuple, int] = {}
    for r in ranking:
        if r["posicao"] > LIMITE_BUSCA:
            continue
        chaves = [(r["ano"], r["tipo"], normalizar(r["nome"]), None)]
        if r["tipo"] == "musica" and r.get("artista"):
            chaves.append((r["ano"], r["tipo"], normalizar(r["nome"]), normalizar(r["artista"])))
        for chave in chaves:
            if chave not in melhores or r["posicao"] < melhores[chave]:
                melhores[chave] = r["posicao"]

    linhas = []
    for ano, dados in sorted(anos.items()):
        for i, nome in enumerate(dados["artistas"], start=1):
            linhas.append(
                {
                    "ano": ano,
                    "tipo": "artista",
                    "posicao_oficial": i,
                    "nome": nome,
                    "artista": None,
                    "posicao_recalculada": melhores.get((ano, "artista", normalizar(nome), None)),
                }
            )
        for i, m in enumerate(dados["musicas"], start=1):
            artista = m["artista"]
            chave = (ano, "musica", normalizar(m["faixa"]), artista and normalizar(artista))
            linhas.append(
                {
                    "ano": ano,
                    "tipo": "musica",
                    "posicao_oficial": i,
                    "nome": m["faixa"],
                    "artista": artista,
                    "posicao_recalculada": melhores.get(chave),
                }
            )
    return linhas


def comparar_minutos(anos: dict[int, dict], minutos: list[dict]) -> list[dict]:
    """Minutos do cartão oficial contra os recalculados na janela (`wrapped_minutos`)."""
    recalculado = {m["ano"]: m["minutos"] for m in minutos}
    linhas = []
    for ano, dados in sorted(anos.items()):
        oficial = dados.get("minutos")
        if oficial is None:
            continue
        nosso = recalculado.get(ano)
        diferenca = None if nosso is None else nosso - oficial
        pct = None if diferenca is None or oficial == 0 else round(diferenca / oficial, 3)
        linhas.append(
            {
                "ano": ano,
                "minutos_oficial": oficial,
                "minutos_recalculado": nosso,
                "diferenca": diferenca,
                "diferenca_pct": pct,
            }
        )
    return linhas


# --- Demonstração: um Wrapped "oficial" sintético ----------------------------------------------


def _perturbar_top(rng: random.Random, itens: list, n: int = 5) -> list:
    """Top `n` com as diferenças típicas do Wrapped real: um intruso do 6º a 9º lugar às vezes
    entra, e uma ou duas posições vizinhas trocam de lugar."""
    top = list(itens[:n])
    reserva = itens[n : n + 4]
    if reserva and len(top) == n and rng.random() < 0.4:
        top[rng.randrange(2, n)] = rng.choice(reserva)
    for _ in range(rng.choice([1, 2])):
        if len(top) >= 2:
            i = rng.randrange(len(top) - 1)
            top[i], top[i + 1] = top[i + 1], top[i]
    return top


def wrapped_sintetico(
    ranking: list[dict], minutos: list[dict], seed: int = 42, n_anos: int = 5
) -> dict[int, dict]:
    """Wrapped "oficial" inventado a partir do ranking recalculado, com perturbações
    determinísticas pela `seed`: minutos ±2 a 6%, trocas de posição e intrusos.

    Usa os últimos `n_anos` anos cuja janela o histórico cobre inteira (`parcial = false`).
    """
    completos = sorted(m["ano"] for m in minutos if not m["parcial"])[-n_anos:]
    por_ano = {m["ano"]: m["minutos"] for m in minutos}
    resultado: dict[int, dict] = {}
    for ano in completos:
        rng = random.Random(seed * 10_000 + ano)
        fator = 1 + rng.choice([-1, 1]) * rng.uniform(0.02, 0.06)
        linhas = sorted((r for r in ranking if r["ano"] == ano), key=lambda r: r["posicao"])
        artistas = [r["nome"] for r in linhas if r["tipo"] == "artista"]
        musicas = [(r["nome"], r["artista"]) for r in linhas if r["tipo"] == "musica"]
        top_musicas = []
        for faixa, artista in _perturbar_top(rng, musicas):
            sorteio = rng.random()
            if sorteio < 0.25:  # só o nome, como muita gente digita
                top_musicas.append({"faixa": faixa, "artista": None})
            elif sorteio < 0.35:  # caixa diferente: a comparação precisa ignorar
                top_musicas.append({"faixa": faixa.lower(), "artista": artista})
            else:
                top_musicas.append({"faixa": faixa, "artista": artista})
        resultado[ano] = {
            "minutos": round(por_ano[ano] * fator),
            "artistas": _perturbar_top(rng, artistas),
            "musicas": top_musicas,
        }
    return resultado


CABECALHO_SINTETICO = """\
Wrapped "oficial" SINTÉTICO, gerado por `retrospectiva demo` (seed {seed}).
Os números saem do ranking recalculado do histórico inventado, com perturbações de propósito
(minutos ±2 a 6%, posições trocadas, um intruso de vez em quando). Não é de ninguém.
Para o seu Wrapped de verdade, veja docs/wrapped.exemplo.toml e grave em data/wrapped.toml."""


def gravar_wrapped_sintetico(destino: Path, anos: dict[int, dict], seed: int = 42) -> Path:
    destino.parent.mkdir(parents=True, exist_ok=True)
    texto = para_toml(anos, CABECALHO_SINTETICO.format(seed=seed), sintetico=True)
    destino.write_text(texto, "utf-8")
    return destino


def resumo_comparacao(comparacao: list[dict], n: int = 5) -> tuple[int, int]:
    """(itens do top `n` oficial que estão no top `n` recalculado, total de itens no top `n`)."""
    top = [c for c in comparacao if c["posicao_oficial"] <= n]
    batem = sum(
        1 for c in top if c["posicao_recalculada"] is not None and c["posicao_recalculada"] <= n
    )
    return batem, len(top)

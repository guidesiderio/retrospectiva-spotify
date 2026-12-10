from pathlib import Path

import pytest

from retrospectiva.wrapped import (
    MAX_ITENS,
    _perturbar_top,
    comparar_minutos,
    comparar_rankings,
    gravar_wrapped_sintetico,
    ler_wrapped,
    normalizar,
    para_toml,
    resumo_comparacao,
    validar_fim,
    wrapped_sintetico,
)

EXEMPLO = Path(__file__).parents[1] / "docs" / "wrapped.exemplo.toml"


def test_validar_fim():
    assert validar_fim("11-15") == (11, 15)
    assert validar_fim(" 12-31 ") == (12, 31)
    for invalido in ["1115", "11/15", "13-01", "02-30", "02-29", "11-5", ""]:
        with pytest.raises(ValueError, match="Wrapped"):
            validar_fim(invalido)


def test_normalizar_ignora_acento_caixa_e_espacos():
    assert normalizar("  Alceu   VALENÇA ") == "alceu valenca"
    assert normalizar("Gal Costa") == normalizar("gál  costa")
    assert normalizar("Anunciação") == normalizar("ANUNCIACAO")
    assert normalizar("Straße") == normalizar("STRASSE")


def test_exemplo_da_documentacao_e_valido():
    wrapped = ler_wrapped(EXEMPLO)
    assert wrapped["fonte"] == "arquivo"
    assert list(wrapped["anos"]) == [2023, 2024]  # ordenado
    ano = wrapped["anos"][2024]
    assert ano["minutos"] == 41234
    assert ano["artistas"][0] == "Djavan"
    assert ano["musicas"][:2] == [
        {"faixa": "Oceano", "artista": None},
        {"faixa": "Sozinho", "artista": "Caetano Veloso"},
    ]
    assert wrapped["anos"][2023]["musicas"] == []


def _escrever(tmp_path, texto: str) -> Path:
    caminho = tmp_path / "wrapped.toml"
    caminho.write_text(texto, "utf-8")
    return caminho


@pytest.mark.parametrize(
    ("texto", "trecho"),
    [
        ("[24]\nminutos = 1", "chave de ano inválida"),
        ("[1999]\nminutos = 1", "chave de ano inválida"),
        ("[ano2024]\nminutos = 1", "chave de ano inválida"),
        ("2024 = 5", "precisa ser uma seção"),
        ('[2024]\nminutos = "41.234"', "minutos precisa ser um inteiro"),
        ("[2024]\nminutos = -1", "minutos precisa ser um inteiro"),
        ("[2024]\nminutos = 1.5", "minutos precisa ser um inteiro"),
        ("[2024]\nminutos = true", "minutos precisa ser um inteiro"),
        ('[2024]\nartistas = "Djavan"', "esperava uma lista"),
        ("[2024]\nartistas = [1]", "artistas[0]"),
        ('[2024]\nartistas = [""]', "texto não vazio"),
        ('[2024]\nartistas = ["Djavan", "djavan "]', "repetido"),
        ("[2024]\nmusicas = [3]", "musicas[0]"),
        ('[2024]\nmusicas = [{ artista = "X" }]', "faixa"),
        ('[2024]\nmusicas = [{ faixa = "A", album = "B" }]', "faixa"),
        ('[2024]\nmusicas = [{ faixa = "A", artista = 2 }]', "musicas[0].artista"),
        ('[2024]\nmusica = ["A"]', "chave desconhecida"),
        ('sintetico = "sim"', "sintetico"),
        ("[2024\nminutos = 1", "não é um TOML válido"),
    ],
)
def test_ler_wrapped_invalido(tmp_path, texto, trecho):
    with pytest.raises(ValueError, match=trecho.replace("[", r"\[").replace("]", r"\]")):
        ler_wrapped(_escrever(tmp_path, texto))


def test_limite_de_itens(tmp_path):
    nomes = [f'"Artista {i}"' for i in range(MAX_ITENS)]
    ok = ler_wrapped(_escrever(tmp_path, f"[2024]\nartistas = [{', '.join(nomes)}]"))
    assert len(ok["anos"][2024]["artistas"]) == MAX_ITENS
    nomes.append('"Um a mais"')
    with pytest.raises(ValueError, match=f"no máximo {MAX_ITENS}"):
        ler_wrapped(_escrever(tmp_path, f"[2024]\nartistas = [{', '.join(nomes)}]"))


def test_arquivo_vazio_nao_tem_anos(tmp_path):
    assert ler_wrapped(_escrever(tmp_path, "# nada ainda\n")) == {"fonte": "arquivo", "anos": {}}


def test_para_toml_ida_e_volta(tmp_path):
    anos = {
        2025: {
            "minutos": 12,
            "artistas": ['Banda "Aspas"', "Ção\\Barra"],
            "musicas": [
                {"faixa": "Só o nome", "artista": None},
                {"faixa": "Com artista", "artista": "Zé"},
            ],
        },
        2024: {"minutos": None, "artistas": ["X"], "musicas": []},
    }
    texto = para_toml(anos, "linha 1\nlinha 2", sintetico=True)
    assert texto.startswith("# linha 1\n# linha 2\nsintetico = true\n")
    lido = ler_wrapped(_escrever(tmp_path, texto))
    assert lido == {"fonte": "sintetico", "anos": {2024: anos[2024], 2025: anos[2025]}}


RANKING = [
    {"ano": 2024, "tipo": "artista", "posicao": 1, "nome": "Djavan", "artista": None},
    {"ano": 2024, "tipo": "artista", "posicao": 2, "nome": "Alceu Valença", "artista": None},
    {"ano": 2024, "tipo": "musica", "posicao": 1, "nome": "Oceano", "artista": "Djavan"},
    {"ano": 2024, "tipo": "musica", "posicao": 2, "nome": "Sozinho", "artista": "Peninha"},
    {"ano": 2024, "tipo": "musica", "posicao": 3, "nome": "Sozinho", "artista": "Caetano Veloso"},
    {"ano": 2024, "tipo": "musica", "posicao": 101, "nome": "Lá Longe", "artista": "X"},
    {"ano": 2023, "tipo": "artista", "posicao": 1, "nome": "Belchior", "artista": None},
]


def _oficial(artistas=(), musicas=(), minutos=None, ano=2024):
    return {ano: {"minutos": minutos, "artistas": list(artistas), "musicas": list(musicas)}}


def test_comparar_artistas_sem_acento_e_caixa():
    linhas = comparar_rankings(_oficial(["ALCEU VALENCA", "  djavan", "Belchior"]), RANKING)
    assert [(c["nome"], c["posicao_oficial"], c["posicao_recalculada"]) for c in linhas] == [
        ("ALCEU VALENCA", 1, 2),  # o nome sai como o usuário escreveu
        ("  djavan", 2, 1),
        ("Belchior", 3, None),  # Belchior é top de 2023, não de 2024
    ]
    assert all(c["tipo"] == "artista" and c["artista"] is None for c in linhas)


def test_comparar_musicas_com_e_sem_artista():
    musicas = [
        {"faixa": "sozinho", "artista": "caetano veloso"},
        {"faixa": "Sozinho", "artista": None},  # sem artista: a melhor posição com esse nome
        {"faixa": "Oceano", "artista": "Caetano Veloso"},  # artista errado: não acha
        {"faixa": "Lá Longe", "artista": None},  # só existe depois da posição 100
    ]
    linhas = comparar_rankings(_oficial(musicas=musicas), RANKING)
    assert [c["posicao_recalculada"] for c in linhas] == [3, 2, None, None]
    assert linhas[0] == {
        "ano": 2024,
        "tipo": "musica",
        "posicao_oficial": 1,
        "nome": "sozinho",
        "artista": "caetano veloso",
        "posicao_recalculada": 3,
    }


def test_comparar_ordena_por_ano_e_tipo():
    oficial = {
        **_oficial(["Djavan"], [{"faixa": "Oceano", "artista": None}]),
        **_oficial(["Belchior"], ano=2023),
    }
    linhas = comparar_rankings(oficial, RANKING)
    assert [(c["ano"], c["tipo"]) for c in linhas] == [
        (2023, "artista"),
        (2024, "artista"),
        (2024, "musica"),
    ]


def test_comparar_minutos():
    recalculado = [{"ano": 2024, "minutos": 40_000}, {"ano": 2022, "minutos": 5}]
    oficial = {
        **_oficial(minutos=41_234),
        **_oficial(minutos=None, ano=2022),  # sem minutos: fica de fora
        **_oficial(minutos=100, ano=2019),  # ano sem dados no histórico
        **_oficial(minutos=0, ano=2021),
    }
    linhas = {c["ano"]: c for c in comparar_minutos(oficial, recalculado)}
    assert list(linhas) == [2019, 2021, 2024]
    assert linhas[2024]["diferenca"] == -1234
    assert linhas[2024]["diferenca_pct"] == round(-1234 / 41_234, 3) == -0.03
    assert linhas[2019]["minutos_recalculado"] is None and linhas[2019]["diferenca_pct"] is None
    assert linhas[2021]["diferenca_pct"] is None  # não divide por zero


def test_resumo_comparacao():
    linhas = [
        {"posicao_oficial": 1, "posicao_recalculada": 1},
        {"posicao_oficial": 2, "posicao_recalculada": 7},
        {"posicao_oficial": 3, "posicao_recalculada": None},
        {"posicao_oficial": 6, "posicao_recalculada": 1},  # fora do top 5 oficial
    ]
    assert resumo_comparacao(linhas) == (1, 3)


# --- Wrapped "oficial" sintético da demonstração --------------------------------------------


def _ranking_sintetico(anos):
    linhas = []
    for ano in anos:
        for i in range(1, 11):
            linhas.append(
                {
                    "ano": ano,
                    "tipo": "artista",
                    "posicao": i,
                    "nome": f"Art{ano}-{i}",
                    "artista": None,
                }
            )
            linhas.append(
                {
                    "ano": ano,
                    "tipo": "musica",
                    "posicao": i,
                    "nome": f"Faixa{ano}-{i}",
                    "artista": f"Art{ano}-{i}",
                }
            )
    return linhas


ANOS = list(range(2016, 2027))
MINUTOS = [{"ano": a, "minutos": 100_000, "parcial": a in (2016, 2026)} for a in ANOS]


def test_wrapped_sintetico_deterministico():
    ranking = _ranking_sintetico(ANOS)
    a = wrapped_sintetico(ranking, MINUTOS, seed=42)
    assert a == wrapped_sintetico(ranking, MINUTOS, seed=42)
    assert a != wrapped_sintetico(ranking, MINUTOS, seed=43)
    # Últimos 5 anos com a janela inteira (2026 é parcial aqui).
    assert list(a) == [2021, 2022, 2023, 2024, 2025]


def test_wrapped_sintetico_perturbacoes_dentro_do_combinado():
    ranking = _ranking_sintetico(ANOS)
    intrusos = trocas = 0
    for seed in range(40):
        for ano, dados in wrapped_sintetico(ranking, MINUTOS, seed=seed).items():
            assert 0.0199 <= abs(dados["minutos"] / 100_000 - 1) <= 0.0601
            posicoes = [int(nome.split("-")[1]) for nome in dados["artistas"]]
            assert len(posicoes) == 5 == len(set(posicoes))
            assert max(posicoes) <= 9  # intruso só do 6º ao 9º
            intrusos += max(posicoes) > 5
            trocas += posicoes != sorted(posicoes)
            for m in dados["musicas"]:
                assert normalizar(m["faixa"]).startswith(f"faixa{ano}-")
                assert m["artista"] in (None, f"Art{ano}-{m['faixa'].split('-')[1]}")
    assert intrusos > 0 and trocas > 0


def test_perturbar_top_com_poucos_itens():
    import random

    assert sorted(_perturbar_top(random.Random(1), ["a", "b", "c"])) == ["a", "b", "c"]
    assert _perturbar_top(random.Random(1), ["a"]) == ["a"]
    assert _perturbar_top(random.Random(1), []) == []


def test_gravar_wrapped_sintetico_marca_a_fonte(tmp_path):
    ranking = _ranking_sintetico(ANOS)
    anos = wrapped_sintetico(ranking, MINUTOS, seed=1)
    destino = gravar_wrapped_sintetico(tmp_path / "exemplo" / "wrapped.toml", anos, seed=1)
    texto = destino.read_text("utf-8")
    assert texto.startswith('# Wrapped "oficial" SINTÉTICO')
    lido = ler_wrapped(destino)
    assert lido == {"fonte": "sintetico", "anos": anos}
    # Comparado com o próprio ranking, cada item oficial é achado.
    comparacao = comparar_rankings(lido["anos"], ranking)
    assert all(c["posicao_recalculada"] is not None for c in comparacao)

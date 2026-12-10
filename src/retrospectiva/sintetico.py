"""Gerador de histórico de streaming estendido sintético, fiel ao formato do Spotify.

Simula uma pessoa estudante em Teresina (fuso America/Fortaleza) ouvindo de 2016 a 2026:
gostos que mudam com as fases da vida, artistas que somem e voltam anos depois, músicas
"nostálgicas", padrão de horário de estudante, férias com mais escuta, podcasts crescendo
com o tempo e troca de plataformas. Todos os artistas, faixas e podcasts são inventados.
"""

from __future__ import annotations

import json
import math
import random
import string
import zipfile
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from retrospectiva import FUSO_PADRAO

PASTA_ZIP = "Spotify Extended Streaming History"
REGISTROS_POR_ARQUIVO = 16_000
# Média empírica de registros por sessão (faixas que interrompem a sessão e podcasts reduzem).
FAIXAS_POR_SESSAO_EFETIVAS = 8.6

# Fases da vida: (nome, início, fim). Os artistas de cada fase têm pico dentro dela.
FASES = [
    ("Ensino médio", date(2016, 1, 1), date(2018, 12, 31)),
    ("Cursinho e pandemia", date(2019, 1, 1), date(2021, 12, 31)),
    ("Faculdade", date(2022, 1, 1), date(2026, 12, 31)),
]

# (artista, gênero, ano do pico, largura da curva em anos, peso, volta_em)
# volta_em: ano em que o artista "volta" com um segundo pico menor (ou None).
ARTISTAS: list[tuple[str, str, float, float, float, float | None]] = [
    # Ensino médio
    ("Banda Cajuína Elétrica", "pop rock", 2016.8, 1.0, 9.0, 2024.5),
    ("MC Parnaíba", "funk", 2017.0, 0.8, 7.0, None),
    ("Luna Vermelha", "pop", 2017.4, 1.1, 8.0, None),
    ("Os Poti Velho", "rock", 2016.5, 1.4, 5.0, 2023.2),
    ("DJ Ladeira", "eletrônica", 2017.9, 0.7, 4.5, None),
    ("Júlia Carnaúba", "pop", 2018.2, 0.9, 6.0, None),
    ("Trio Babaçu", "forró", 2016.9, 1.8, 3.5, 2025.4),
    ("Ventania FM", "pop rock", 2018.0, 1.0, 4.0, None),
    ("Rafa Sertão", "sertanejo", 2017.5, 1.2, 3.0, None),
    ("Neon Caju", "pop", 2016.3, 0.8, 3.0, None),
    # Cursinho e pandemia
    ("Lo-fi do Rio Parnaíba", "lo-fi", 2020.3, 1.0, 10.0, None),
    ("Quarto 302", "indie", 2020.0, 1.2, 8.0, 2025.9),
    ("Marina Lençóis", "mpb", 2019.6, 1.3, 6.5, None),
    ("Concentra Beats", "lo-fi", 2020.8, 0.9, 7.0, None),
    ("Céu de Teresina", "indie", 2021.2, 1.0, 5.5, None),
    ("Garoa Sintética", "synthpop", 2019.9, 0.8, 4.0, None),
    ("Pedro Cocais", "mpb", 2021.0, 1.4, 4.5, None),
    ("A Ponte Estaiada", "rock alternativo", 2019.3, 1.0, 3.5, None),
    ("Estudo Profundo", "clássica", 2020.5, 1.1, 4.0, 2024.9),
    ("Bia Mandacaru", "pop", 2021.5, 0.8, 4.0, None),
    # Faculdade
    ("Codinome Bit", "rap", 2022.8, 1.0, 9.0, None),
    ("Aurora Nordeste", "mpb", 2023.4, 1.3, 7.5, None),
    ("Os Compiladores", "rock alternativo", 2024.0, 1.1, 6.0, None),
    ("Kika Delta", "pop", 2024.8, 0.9, 7.0, None),
    ("Sintaxe", "eletrônica", 2025.3, 0.9, 6.5, None),
    ("Zé do Piauí", "forró", 2023.0, 1.5, 4.0, None),
    ("Moinho Lunar", "indie", 2025.8, 0.7, 6.0, None),
    ("Rima Quente", "rap", 2023.9, 1.0, 5.0, None),
    ("Vozes do Sertão", "mpb", 2022.3, 1.2, 4.0, None),
    ("Fim de Período", "lo-fi", 2024.4, 1.6, 4.5, None),
    ("Cris Barragem", "pop", 2026.4, 0.6, 5.0, None),
    ("Algoritmo Afetivo", "synthpop", 2025.0, 1.0, 4.0, None),
]

# Artistas de fundo: tocam pouco o tempo todo (cauda longa).
PREFIXOS = ["Os", "As", "Banda", "Coletivo", "Trio", "DJ", "MC", "Grupo", "Orquestra"]
NUCLEOS = [
    "Areia",
    "Babaçu",
    "Carnaúba",
    "Delta",
    "Estio",
    "Farol",
    "Garapa",
    "Horizonte",
    "Ipê",
    "Jenipapo",
    "Lagoa",
    "Maré",
    "Norte",
    "Oeste",
    "Pequi",
    "Quintal",
    "Rede",
    "Sereno",
    "Tamarindo",
    "Umbu",
    "Varanda",
    "Xique-Xique",
    "Zabumba",
    "Brisa",
    "Calango",
    "Duna",
]
GENEROS_FUNDO = ["pop", "mpb", "rock", "indie", "rap", "forró", "eletrônica", "samba", "jazz"]

PALAVRAS_FAIXA = [
    "Saudade",
    "Calor",
    "Chuva",
    "Madrugada",
    "Ônibus",
    "Prova",
    "Rede",
    "Varanda",
    "Luar",
    "Estrada",
    "Mar",
    "Sol",
    "Cidade",
    "Domingo",
    "Segredo",
    "Caminho",
    "Janela",
    "Ventilador",
    "Feriado",
    "Silêncio",
    "Fogo",
    "Sonho",
    "Rio",
    "Pôr do Sol",
    "Lua",
    "Tempo",
    "Coração",
    "Distância",
    "Viagem",
    "Festa",
    "Inverno",
    "Agosto",
    "Dezembro",
    "Sexta",
    "Areia",
    "Neon",
]
MODIFICADORES = [
    "de Verão",
    "em Teresina",
    "Azul",
    "Sem Fim",
    "no Escuro",
    "Acústico",
    "(Ao Vivo)",
    "da Meia-Noite",
    "Pra Você",
    "Outra Vez",
    "de Novo",
    "Lento",
    "Elétrico",
    "do Norte",
    "",
]

PODCASTS = [
    # (nome, peso, ano em que começa a ouvir)
    ("Café com Código", 5.0, 2021.0),
    ("Dados & Tal", 4.0, 2022.5),
    ("Papo de Concurseiro", 3.5, 2023.0),
    ("História Sem Pressa", 2.5, 2020.0),
    ("Teresina em Pauta", 2.0, 2019.5),
    ("Ciência Rápida", 2.5, 2022.0),
]

# Distribuição de horas (início das sessões) em dias de semana e fins de semana.
HORAS_SEMANA = [
    0.6,
    0.3,
    0.1,
    0.05,
    0.05,
    0.2,
    1.6,
    2.2,
    1.2,
    0.8,
    0.9,
    1.1,
    1.3,
    1.6,
    2.0,
    2.1,
    1.9,
    1.8,
    2.0,
    2.3,
    2.6,
    2.7,
    2.2,
    1.3,
]
HORAS_FIM_DE_SEMANA = [
    1.2,
    0.8,
    0.4,
    0.15,
    0.05,
    0.05,
    0.1,
    0.2,
    0.5,
    1.0,
    1.6,
    2.0,
    2.0,
    1.8,
    1.8,
    1.9,
    2.0,
    2.2,
    2.4,
    2.6,
    2.8,
    2.6,
    2.2,
    1.7,
]
# Mais escuta em férias (jan, jul, dez) e menos em fim de semestre.
FATOR_MES = [1.35, 1.1, 0.95, 0.9, 0.95, 0.85, 1.3, 1.05, 0.95, 0.95, 0.9, 1.25]
# Seg..Dom (date.weekday()).
FATOR_DIA_SEMANA = [1.0, 0.95, 1.0, 0.95, 1.1, 1.15, 1.05]

REASON_END_PULO = ["fwdbtn"] * 8 + ["backbtn"]
REASON_END_INTERROMPE = ["endplay", "logout", "unexpected-exit", "unexpected-exit-while-paused"]


@dataclass
class Faixa:
    nome: str
    artista: str
    album: str
    uri: str
    duracao_ms: int
    nostalgica: bool = False


@dataclass
class Artista:
    nome: str
    genero: str
    pico: float
    largura: float
    peso: float
    volta_em: float | None
    taxa_pulo: float
    faixas: list[Faixa] = field(default_factory=list)

    def popularidade(self, t: float) -> float:
        """Peso do artista no instante t (ano fracionário)."""
        base = self.peso * math.exp(-0.5 * ((t - self.pico) / self.largura) ** 2)
        if self.volta_em is not None:
            base += 0.55 * self.peso * math.exp(-0.5 * ((t - self.volta_em) / 0.35) ** 2)
        return base


@dataclass
class Episodio:
    nome: str
    podcast: str
    uri: str
    duracao_ms: int


def _uri(rng: random.Random, tipo: str) -> str:
    alfabeto = string.ascii_letters + string.digits
    return f"spotify:{tipo}:" + "".join(rng.choice(alfabeto) for _ in range(22))


def _nome_faixa(rng: random.Random, usados: set[str]) -> str:
    for _ in range(50):
        nome = f"{rng.choice(PALAVRAS_FAIXA)} {rng.choice(MODIFICADORES)}".strip()
        if nome not in usados:
            usados.add(nome)
            return nome
    nome = f"{rng.choice(PALAVRAS_FAIXA)} nº {len(usados)}"
    usados.add(nome)
    return nome


def _criar_catalogo(rng: random.Random) -> tuple[list[Artista], list[Episodio]]:
    artistas: list[Artista] = []
    for nome, genero, pico, largura, peso, volta in ARTISTAS:
        artistas.append(
            Artista(nome, genero, pico, largura, peso, volta, taxa_pulo=rng.uniform(0.06, 0.3))
        )
    nomes_fundo: set[str] = set()
    while len(nomes_fundo) < 90:
        nomes_fundo.add(f"{rng.choice(PREFIXOS)} {rng.choice(NUCLEOS)}")
    for nome in sorted(nomes_fundo):
        artistas.append(
            Artista(
                nome,
                rng.choice(GENEROS_FUNDO),
                pico=rng.uniform(2016, 2026.9),
                largura=rng.uniform(1.5, 5.0),
                peso=rng.uniform(0.15, 0.8),
                volta_em=None,
                taxa_pulo=rng.uniform(0.15, 0.45),
            )
        )

    for artista in artistas:
        usados: set[str] = set()
        n_albuns = rng.randint(1, 3)
        for i in range(n_albuns):
            album = f"{rng.choice(PALAVRAS_FAIXA)} {rng.choice(['Vol. ' + str(i + 1), 'EP', ''])}"
            for _ in range(rng.randint(4, 10)):
                artista.faixas.append(
                    Faixa(
                        nome=_nome_faixa(rng, usados),
                        artista=artista.nome,
                        album=album.strip(),
                        uri=_uri(rng, "track"),
                        duracao_ms=rng.randint(130_000, 330_000),
                    )
                )
        # Algumas faixas dos artistas principais são "nostálgicas": voltam anos depois.
        if artista.peso >= 4 and artista.pico < 2022:
            for faixa in rng.sample(artista.faixas, k=min(2, len(artista.faixas))):
                faixa.nostalgica = True

    episodios: list[Episodio] = []
    for nome, _peso, _inicio in PODCASTS:
        for n in range(1, 160):
            episodios.append(
                Episodio(
                    nome=f"#{n} {rng.choice(PALAVRAS_FAIXA)} {rng.choice(MODIFICADORES)}".strip(),
                    podcast=nome,
                    uri=_uri(rng, "episode"),
                    duracao_ms=rng.randint(15, 75) * 60_000,
                )
            )
    return artistas, episodios


def _ano_fracionario(d: date) -> float:
    inicio = date(d.year, 1, 1)
    dias_no_ano = (date(d.year + 1, 1, 1) - inicio).days
    return d.year + (d - inicio).days / dias_no_ano


def _plataforma(rng: random.Random, t: float, hora: int) -> str:
    """Plataforma no formato antigo (até 2021) ou novo, com troca de celular no meio."""
    no_computador = 8 <= hora <= 23 and rng.random() < (0.15 if t < 2019 else 0.38)
    if t < 2019.5:
        if no_computador:
            return "Windows 10 (10.0.17134; x64)"
        return "Android OS 7.0 API 24 (Motorola, Moto G (5))"
    if t < 2022:
        if no_computador:
            return "Windows 10 (10.0.19041; x64)"
        if rng.random() < 0.03:
            return "Partner google cast_tv Chromecast"
        return "Android OS 10 API 29 (samsung, SM-A305GT)"
    if no_computador:
        return rng.choice(["windows", "windows", "linux", "web_player"])
    if rng.random() < 0.04:
        return "android_tv"
    return "android"


def _poisson(rng: random.Random, lam: float) -> int:
    """Amostra de Poisson pelo método de Knuth (lam pequeno, alguns por dia)."""
    limite, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= limite:
            return k
        k += 1


def _escolher_ponderado(rng: random.Random, itens: list, pesos: list[float]):
    return rng.choices(itens, weights=pesos, k=1)[0]


def gerar_registros(
    seed: int = 42,
    inicio: date = date(2016, 3, 1),
    fim: date = date(2026, 11, 30),
    alvo: int = 100_000,
    fuso: str = FUSO_PADRAO,
) -> list[dict]:
    """Gera registros no formato do histórico estendido, ordenados por `ts`."""
    rng = random.Random(seed)
    tz = ZoneInfo(fuso)
    artistas, episodios = _criar_catalogo(rng)
    episodios_por_podcast: dict[str, list[Episodio]] = {}
    for ep in episodios:
        episodios_por_podcast.setdefault(ep.podcast, []).append(ep)

    nostalgicas = [f for a in artistas for f in a.faixas if f.nostalgica]
    dias = [inicio + timedelta(days=i) for i in range((fim - inicio).days + 1)]

    # Peso de cada dia: crescimento com os anos, sazonalidade e dia da semana.
    def peso_dia(d: date) -> float:
        t = _ano_fracionario(d)
        crescimento = 0.55 + 0.12 * (t - 2016)
        pandemia = 1.25 if date(2020, 3, 15) <= d <= date(2021, 8, 1) else 1.0
        return crescimento * pandemia * FATOR_MES[d.month - 1] * FATOR_DIA_SEMANA[d.weekday()]

    pesos_dias = [peso_dia(d) for d in dias]
    fator = alvo / sum(pesos_dias)

    registros: list[dict] = []
    ultimo_fim_utc = datetime(2000, 1, 1, tzinfo=UTC)
    tamanho_medio_sessao = 11

    for d, p in zip(dias, pesos_dias, strict=True):
        t = _ano_fracionario(d)
        esperado = p * fator
        # Alguns dias sem nada (viagem, celular sem bateria...).
        if rng.random() < 0.04:
            continue
        n_sessoes = _poisson(rng, esperado / FAIXAS_POR_SESSAO_EFETIVAS)
        if n_sessoes == 0:
            continue
        horas = HORAS_FIM_DE_SEMANA if d.weekday() >= 5 else HORAS_SEMANA
        inicios = sorted(
            _escolher_ponderado(rng, list(range(24)), horas) * 60 + rng.randint(0, 59)
            for _ in range(n_sessoes)
        )

        pesos_artistas = [a.popularidade(t) for a in artistas]
        podcasts_ativos = [(nome, peso) for nome, peso, ano in PODCASTS if t >= ano]
        prob_podcast = 0.0 if not podcasts_ativos else min(0.2, 0.04 + 0.03 * (t - 2019))

        for minuto_inicio in inicios:
            local = datetime(d.year, d.month, d.day, tzinfo=tz) + timedelta(minutes=minuto_inicio)
            atual_utc = local.astimezone(UTC)
            if atual_utc < ultimo_fim_utc:
                atual_utc = ultimo_fim_utc + timedelta(minutes=rng.randint(5, 40))
            hora = local.hour
            plataforma = _plataforma(rng, t, hora)
            shuffle = rng.random() < (0.65 if t < 2021 else 0.45)
            offline = rng.random() < 0.06
            incognito = rng.random() < 0.01
            reason_start = rng.choice(["clickrow", "playbtn", "appload", "clickrow"])

            if podcasts_ativos and rng.random() < prob_podcast:
                nome_pod = _escolher_ponderado(
                    rng, [n for n, _ in podcasts_ativos], [w for _, w in podcasts_ativos]
                )
                ep = rng.choice(episodios_por_podcast[nome_pod])
                fracao = rng.choice([1.0, 1.0, rng.uniform(0.2, 0.95)])
                ms = int(ep.duracao_ms * fracao)
                atual_utc += timedelta(milliseconds=ms)
                registros.append(
                    _registro(
                        atual_utc,
                        plataforma,
                        ms,
                        None,
                        ep,
                        reason_start,
                        "trackdone" if fracao == 1.0 else "endplay",
                        False,
                        False,
                        offline,
                        incognito,
                        t,
                        rng,
                    )
                )
                ultimo_fim_utc = atual_utc
                continue

            n_faixas = max(1, int(rng.expovariate(1 / tamanho_medio_sessao)))
            artista_atual = _escolher_ponderado(rng, artistas, pesos_artistas)
            for i in range(n_faixas):
                # Ouvir o álbum/artista em sequência é comum; senão sorteia outro.
                if i > 0 and rng.random() > (0.35 if shuffle else 0.6):
                    artista_atual = _escolher_ponderado(rng, artistas, pesos_artistas)
                faixa = _escolher_faixa(rng, artista_atual, t)
                # De vez em quando bate a nostalgia e volta uma música de anos atrás.
                if nostalgicas and t > 2022 and rng.random() < 0.006:
                    faixa = rng.choice(nostalgicas)
                pulou = rng.random() < artista_atual.taxa_pulo * (1.3 if shuffle else 1.0)
                interrompeu = not pulou and i == n_faixas - 1 and rng.random() < 0.5
                if pulou:
                    ms = (
                        int(rng.uniform(1_500, 28_000))
                        if rng.random() < 0.85
                        else int(faixa.duracao_ms * rng.uniform(0.2, 0.7))
                    )
                    reason_end = rng.choice(REASON_END_PULO)
                elif interrompeu:
                    ms = int(faixa.duracao_ms * rng.uniform(0.05, 0.9))
                    reason_end = rng.choice(REASON_END_INTERROMPE)
                else:
                    ms = faixa.duracao_ms
                    reason_end = "trackdone"
                atual_utc += timedelta(milliseconds=ms + rng.randint(0, 1500))
                registros.append(
                    _registro(
                        atual_utc,
                        plataforma,
                        ms,
                        faixa,
                        None,
                        reason_start,
                        reason_end,
                        shuffle,
                        pulou,
                        offline,
                        incognito,
                        t,
                        rng,
                    )
                )
                reason_start = {"fwdbtn": "fwdbtn", "backbtn": "backbtn"}.get(
                    reason_end, "trackdone"
                )
                if reason_end in REASON_END_INTERROMPE:
                    break
            ultimo_fim_utc = atual_utc

    registros.sort(key=lambda r: r["ts"])
    return registros


def _escolher_faixa(rng: random.Random, artista: Artista, t: float) -> Faixa:
    # Faixas nostálgicas ganham peso extra quando o artista "volta" e em retornos aleatórios.
    pesos = []
    for i, faixa in enumerate(artista.faixas):
        peso = 1.0 / (1 + 0.25 * i)  # as primeiras faixas são os "hits"
        if faixa.nostalgica:
            peso *= 2.5
        pesos.append(peso)
    return _escolher_ponderado(rng, artista.faixas, pesos)


def _registro(
    fim_utc: datetime,
    plataforma: str,
    ms: int,
    faixa: Faixa | None,
    ep: Episodio | None,
    reason_start: str,
    reason_end: str,
    shuffle: bool,
    pulou: bool,
    offline: bool,
    incognito: bool,
    t: float,
    rng: random.Random,
) -> dict:
    # Até 2019 o campo `skipped` costuma vir nulo nos arquivos reais.
    skipped: bool | None = None if t < 2019 else pulou
    epoch = int(fim_utc.timestamp())
    offline_ts = epoch if t < 2023 else epoch * 1000
    return {
        "ts": fim_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "platform": plataforma,
        "ms_played": ms,
        "conn_country": "BR",
        "ip_addr": f"192.0.2.{rng.randint(1, 254)}",
        "master_metadata_track_name": faixa.nome if faixa else None,
        "master_metadata_album_artist_name": faixa.artista if faixa else None,
        "master_metadata_album_album_name": faixa.album if faixa else None,
        "spotify_track_uri": faixa.uri if faixa else None,
        "episode_name": ep.nome if ep else None,
        "episode_show_name": ep.podcast if ep else None,
        "spotify_episode_uri": ep.uri if ep else None,
        "audiobook_title": None,
        "audiobook_uri": None,
        "audiobook_chapter_uri": None,
        "audiobook_chapter_title": None,
        "reason_start": reason_start,
        "reason_end": reason_end,
        "shuffle": shuffle,
        "skipped": skipped,
        "offline": offline,
        "offline_timestamp": offline_ts if offline else 0,
        "incognito_mode": incognito,
    }


def _agrupar_em_arquivos(registros: list[dict], prefixo: str) -> list[tuple[str, list[dict]]]:
    arquivos = []
    for i in range(0, len(registros), REGISTROS_POR_ARQUIVO):
        lote = registros[i : i + REGISTROS_POR_ARQUIVO]
        ano_ini, ano_fim = lote[0]["ts"][:4], lote[-1]["ts"][:4]
        anos = ano_ini if ano_ini == ano_fim else f"{ano_ini}-{ano_fim}"
        arquivos.append((f"{prefixo}_{anos}_{i // REGISTROS_POR_ARQUIVO}.json", lote))
    return arquivos


def escrever_zip(registros: list[dict], destino: Path, video: list[dict] | None = None) -> Path:
    """Grava os registros num zip com a mesma estrutura da exportação do Spotify."""
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    arquivos = _agrupar_em_arquivos(registros, "Streaming_History_Audio")
    if video:
        ano_ini, ano_fim = video[0]["ts"][:4], video[-1]["ts"][:4]
        arquivos.append((f"Streaming_History_Video_{ano_ini}-{ano_fim}.json", video))
    with zipfile.ZipFile(destino, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for nome, lote in arquivos:
            zf.writestr(f"{PASTA_ZIP}/{nome}", json.dumps(lote, ensure_ascii=False, indent=1))
        zf.writestr(
            f"{PASTA_ZIP}/LEIA-ME-SINTETICO.txt",
            "Dados sintéticos gerados por retrospectiva.sintetico. Nenhum dado real.\n",
        )
    return destino


def _registros_video(rng: random.Random, registros: list[dict]) -> list[dict]:
    """Alguns videocasts: copia o formato de episódios com URI própria."""
    episodios = [r for r in registros if r["spotify_episode_uri"]]
    escolhidos = rng.sample(episodios, k=min(40, len(episodios)))
    video = []
    for r in escolhidos:
        novo = dict(r)
        novo["ts"] = (
            datetime.strptime(r["ts"], "%Y-%m-%dT%H:%M:%SZ") + timedelta(seconds=7)
        ).strftime("%Y-%m-%dT%H:%M:%SZ")
        novo["spotify_episode_uri"] = _uri(rng, "episode")
        novo["episode_name"] = f"{r['episode_name']} (vídeo)"
        video.append(novo)
    video.sort(key=lambda r: r["ts"])
    return video


def generos_sinteticos(seed: int = 42) -> dict[str, str]:
    """Gênero de cada artista inventado, igual ao que `gerar_registros(seed)` usa."""
    artistas, _ = _criar_catalogo(random.Random(seed))
    return {a.nome: a.genero for a in artistas}


def gerar_zip(destino: Path, seed: int = 42, alvo: int = 100_000) -> Path:
    """Gera o histórico sintético completo e grava em `destino` (zip)."""
    registros = gerar_registros(seed=seed, alvo=alvo)
    video = _registros_video(random.Random(seed + 1), registros)
    return escrever_zip(registros, destino, video=video)

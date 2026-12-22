import { useEffect, useMemo, useState } from 'react'
import { AbrirArquivo } from './components/AbrirArquivo'
import { AnoAAno } from './components/AnoAAno'
import { Capa } from './components/Capa'
import { Cartoes } from './components/Cartoes'
import { ProvedorDica } from './components/Dica'
import { Faixa, Ranking } from './components/Faixa'
import { Fases } from './components/Fases'
import {
  Estacoes,
  Generos,
  Maratonas,
  Plataformas,
  Podcasts,
  PrimeiroEncontro,
  Pulos,
  Voltaram,
} from './components/LadoB'
import { LinhaDoTempo } from './components/LinhaDoTempo'
import { MapaCalor } from './components/MapaCalor'
import { Protecao } from './components/Protecao'
import { BotaoTema } from './components/Tema'
import { VoceWrapped } from './components/Wrapped'
import {
  anosDisponiveis,
  fmtData,
  fmtHoras,
  fmtInteiro,
  fraseJanela,
  textosWrapped,
  validarRetrospectiva,
} from './lib/dados'
import type { Retrospectiva } from './lib/tipos'

const URL_DADOS = `${import.meta.env.BASE_URL}dados/retrospectiva.json`

export default function App() {
  const [ret, setRetBruto] = useState<Retrospectiva | null>(null)
  const [aberturas, setAberturas] = useState(0)
  const [erro, setErro] = useState('')
  // Cada arquivo aberto remonta o encarte do zero (ano e cartão escolhidos voltam ao padrão).
  const setRet = (r: Retrospectiva) => {
    setRetBruto(r)
    setAberturas((n) => n + 1)
  }

  useEffect(() => {
    fetch(URL_DADOS)
      .then((r) => {
        if (!r.ok) throw new Error(`Não achei ${URL_DADOS} (HTTP ${r.status}).`)
        return r.json()
      })
      .then((j) => setRetBruto(validarRetrospectiva(j)))
      .catch((e: Error) => setErro(e.message))
  }, [])

  if (erro && !ret) {
    return (
      <main className="miolo" style={{ padding: '64px 16px' }}>
        <h1 className="carregando" style={{ minHeight: 0 }}>
          Sem disco na vitrola
        </h1>
        <p className="erro">{erro}</p>
        <p>
          Gere os dados com <code>uv run retrospectiva demo</code> ou abra o seu JSON:
        </p>
        <AbrirArquivo aoAbrir={setRet} />
      </main>
    )
  }
  if (!ret) {
    return (
      <div className="carregando" role="status">
        Colocando o disco…
      </div>
    )
  }
  return (
    <ProvedorDica>
      <Protecao aoReiniciar={() => window.location.reload()}>
        <Encarte ret={ret} aoAbrir={setRet} key={aberturas} focarCapa={aberturas > 0} />
      </Protecao>
    </ProvedorDica>
  )
}

function Encarte({
  ret,
  aoAbrir,
  focarCapa,
}: {
  ret: Retrospectiva
  aoAbrir: (r: Retrospectiva) => void
  focarCapa: boolean
}) {
  // Depois de abrir um arquivo o encarte é remontado; o foco vai para o título da capa.
  useEffect(() => {
    if (focarCapa) document.getElementById('titulo-capa')?.focus()
  }, [focarCapa])
  const titular = ret.meta.titular
  const textosWr = textosWrapped(titular)
  useEffect(() => {
    document.title = titular
      ? `Retrospectiva de ${titular} · todos os anos`
      : 'Retrospectiva · todos os anos'
  }, [titular])
  const a = ret.analises
  const anos = useMemo(() => anosDisponiveis(a), [a])
  const [anoEscolhido, setAno] = useState(anos.at(-1) ?? 0)
  const ano = anos.includes(anoEscolhido) ? anoEscolhido : (anos.at(-1) ?? 0)
  const g = a.resumo_geral[0]
  // Gêneros são opcionais: sem eles a faixa 6 some e as seguintes sobem um número.
  const temGeneros = a.generos_por_ano.length > 0
  const antes = temGeneros ? 6 : 5

  return (
    <>
      <a href="#conteudo" className="pular-link">
        Pular para o conteúdo
      </a>
      <nav className="barra" aria-label="Topo">
        <div className="miolo">
          <a className="barra-marca" href="#topo">
            <img src={`${import.meta.env.BASE_URL}disco.svg`} alt="" width="22" height="22" />
            <span>Retrospectiva</span>
          </a>
          <div className="barra-acoes">
            <a className="botao" href="#cartoes">
              Cartões
            </a>
            <a className="botao" href="#abrir">
              Meus dados
            </a>
            <BotaoTema />
          </div>
        </div>
      </nav>
      {ret.meta.demonstracao && (
        <div className="aviso-demo" role="note">
          <div className="miolo">
            <strong>DEMONSTRAÇÃO</strong>
            Tudo aqui é sintético: artistas, músicas e horários foram inventados por um gerador que
            imita o formato do Spotify. Nenhum dado pessoal real.
          </div>
        </div>
      )}

      <div id="topo" />
      <Capa ret={ret} />

      <main id="conteudo">
        <div className="lado miolo">
          <h2 className="lado-titulo">Lado A</h2>
        </div>

        <Faixa
          numero={1}
          id="tamanho"
          titulo="O tamanho de cada ano"
          sub="Horas ouvidas mês a mês. Clique numa barra para abrir o ano."
        >
          <LinhaDoTempo analises={a} ano={ano} aoEscolherAno={setAno} />
        </Faixa>

        <Faixa numero={2} id="ano-a-ano" titulo="Ano a ano" sub="Quem tocou, o que tocou e quem chegou.">
          <AnoAAno analises={a} anos={anos} ano={ano} aoEscolherAno={setAno} />
        </Faixa>

        <Faixa
          numero={3}
          id="quando"
          titulo="Quando você ouve"
          sub="Cada quadrado é uma hora de um dia da semana; quanto mais laranja, mais minutos."
        >
          <MapaCalor celulas={a.mapa_calor} ano={ano} fuso={ret.meta.fuso} />
        </Faixa>

        <Faixa
          numero={4}
          id="fases"
          titulo="As fases"
          sub="O artista que liderou cada semestre. Semestres seguidos com o mesmo líder viram uma fase; a porcentagem é a fatia dele no período."
        >
          <Fases fases={a.fases} ano={ano} />
        </Faixa>

        <Faixa numero={5} id="da-vida" titulo="Os da vida inteira">
          <div className="grade-2">
            <Ranking
              titulo="Artistas"
              extra="horas"
              itens={a.top_artistas_geral.slice(0, 10).map((r) => ({
                chave: r.artista,
                nome: r.artista,
                detalhe: `${r.primeiro_ano}–${r.ultimo_ano} · ${r.faixas_diferentes} músicas diferentes`,
                valor: r.horas,
                rotulo: fmtHoras(r.horas),
              }))}
            />
            <Ranking
              titulo="Músicas"
              extra="escutas"
              itens={a.top_musicas_geral.slice(0, 10).map((r) => ({
                chave: `${r.faixa}-${r.artista}`,
                nome: r.faixa,
                detalhe: `${r.artista} · de ${fmtData(r.primeira_vez, true)} a ${fmtData(r.ultima_vez, true)}`,
                valor: r.escutas,
                rotulo: fmtInteiro(r.escutas),
              }))}
            />
          </div>
        </Faixa>

        {temGeneros && (
          <Faixa
            numero={6}
            id="generos"
            titulo="Os gêneros"
            sub="Parte das horas de música de cada ano por gênero do artista."
          >
            <Generos
              porAno={a.generos_por_ano}
              geral={a.generos_geral}
              coberturaAnos={a.cobertura_generos}
              fonte={ret.meta.generos?.fonte ?? null}
            />
          </Faixa>
        )}

        <Faixa
          numero={antes + 1}
          id="wrapped"
          titulo={textosWr.titulo}
          sub={`${textosWr.oSeuWrapped} refeito com o histórico inteiro: artistas por tempo ouvido, músicas por escutas. ${fraseJanela(ret.meta.wrapped_fim)}`}
        >
          <VoceWrapped analises={a} meta={ret.meta} ano={ano} aoEscolherAno={setAno} />
        </Faixa>

        <div className="lado miolo">
          <h2 className="lado-titulo">Lado B</h2>
        </div>

        <Faixa
          numero={antes + 2}
          id="voltaram"
          titulo="Músicas que voltaram"
          sub="Ficaram mais de um ano sem tocar e, um dia, voltaram."
        >
          <Voltaram musicas={a.musicas_que_voltaram} demonstracao={ret.meta.demonstracao} />
        </Faixa>

        <Faixa
          numero={antes + 3}
          id="primeiro-encontro"
          titulo="Primeiro encontro"
          sub="O dia, a hora e a música em que cada favorito apareceu pela primeira vez."
        >
          <PrimeiroEncontro itens={a.primeira_vez_favoritos} />
        </Faixa>

        <Faixa
          numero={antes + 4}
          id="estacoes"
          titulo="Quatro estações"
          sub="Somando todos os anos. Em Teresina o “verão” de verdade é o B-R-O-Bró, mas o calendário manda."
        >
          <Estacoes linhas={a.estacoes} />
        </Faixa>

        <Faixa
          numero={antes + 5}
          id="pulos"
          titulo="Pula ou fica"
          sub="Entre os artistas com pelo menos 100 reproduções: quem mais leva skip e quem toca até o fim."
        >
          <Pulos linhas={a.taxa_pulo_artista} />
        </Faixa>

        <Faixa numero={antes + 6} id="maratonas" titulo="Maratonas" sub="Uma sessão acaba depois de 30 minutos sem nada tocando.">
          <Maratonas sessoes={a.maiores_sessoes} porAno={a.sessoes_por_ano} />
        </Faixa>

        <Faixa numero={antes + 7} id="onde" titulo="Onde você ouve" sub="Parte das horas de cada ano por tipo de aparelho.">
          <Plataformas linhas={a.plataformas} />
        </Faixa>

        <Faixa
          numero={antes + 8}
          id="podcasts"
          titulo="Podcasts"
          sub={g.horas_podcast > 0 ? `${fmtHoras(g.horas_podcast)} de conversa, no total.` : undefined}
        >
          <Podcasts podcasts={a.podcasts} />
        </Faixa>

        <Faixa numero={antes + 9} id="cartoes" titulo="Cartões para compartilhar">
          <Cartoes ret={ret} anos={anos} anoInicial={ano} />
        </Faixa>

        <section className="faixa" id="abrir" aria-labelledby="abrir-titulo">
          <div className="miolo">
            <h2 id="abrir-titulo" className="lado-titulo" style={{ fontSize: '2rem', marginBottom: 20 }}>
              Toque o seu disco
            </h2>
            {titular && (
              <p className="abrir-convite">
                Você está ouvindo a retrospectiva de {titular}. Para ver a sua: peça ao Spotify o
                “Histórico de streaming estendido” (Conta → Privacidade), gere o{' '}
                <code>retrospectiva.json</code> com{' '}
                <a href="https://github.com/guidesiderio/retrospectiva-spotify#como-rodar-do-zero">
                  este projeto
                </a>{' '}
                e abra aqui embaixo.
              </p>
            )}
            <AbrirArquivo aoAbrir={aoAbrir} />
          </div>
        </section>
      </main>

      <footer className="rodape">
        <div className="miolo">
          <div>
            <h2>O que é</h2>
            <p>
              Uma retrospectiva de todos os anos feita a partir do “Histórico de streaming
              estendido” que o Spotify entrega a pedido. As contas rodam em DuckDB, no computador
              de quem gera o arquivo.
            </p>
          </div>
          <div>
            <h2>Réguas</h2>
            <p>
              Uma escuta conta a partir de 30 segundos. Horas somam tudo que tocou. Hora e dia vêm
              do início da reprodução, no fuso {ret.meta.fuso}.
            </p>
          </div>
          <div>
            <h2>Este arquivo</h2>
            <p>
              {fmtInteiro(g.escutas)} escutas de {fmtData(g.primeiro_dia)} a {fmtData(g.ultimo_dia)}.
              {ret.meta.gerado_em
                ? `Gerado em ${fmtData(ret.meta.gerado_em)} pela versão ${ret.meta.versao}.`
                : `Versão ${ret.meta.versao}.`}
              {ret.meta.demonstracao && ' Dados sintéticos de demonstração.'}
            </p>
          </div>
        </div>
      </footer>
    </>
  )
}

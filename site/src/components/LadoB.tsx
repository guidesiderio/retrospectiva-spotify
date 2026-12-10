import { useMemo, useRef, useState } from 'react'
import {
  ARQUIVO_PLAYLIST,
  extremosPulo,
  fmtData,
  fmtDecimal,
  fmtHora,
  fmtHoras,
  fmtInteiro,
  fmtPct,
  coberturaTotal,
  fatiasComCobertura,
  generosComOutros,
  linksPlaylist,
  OUTROS,
  SEM_GENERO,
  ordemPlataformas,
  plural,
  textoPlaylist,
} from '../lib/dados'
import type { FatiaAno } from '../lib/dados'
import type {
  ArtistaEstacao,
  CoberturaGenero,
  GeneroAno,
  GeneroGeral,
  MaiorSessao,
  MusicaQueVoltou,
  PlataformaAno,
  Podcast,
  PrimeiraVez,
  PuloArtista,
  SessoesAno,
} from '../lib/tipos'
import { Ranking } from './Faixa'
import { useDica } from './usarDica'

/** Copiar ou baixar os links de todas as músicas que voltaram, para montar uma playlist. */
function Playlist({ musicas, demonstracao }: { musicas: MusicaQueVoltou[]; demonstracao: boolean }) {
  const links = useMemo(() => linksPlaylist(musicas), [musicas])
  const [aviso, setAviso] = useState('')
  const [manual, setManual] = useState(false)
  const caixa = useRef<HTMLTextAreaElement>(null)
  if (links.length === 0) return null
  const texto = textoPlaylist(links)
  const quantos = plural(links.length, 'link')

  async function copiar() {
    try {
      if (!navigator.clipboard?.writeText) throw new Error('sem clipboard')
      await navigator.clipboard.writeText(texto)
      setManual(false)
      setAviso(`${quantos} ${links.length === 1 ? 'copiado' : 'copiados'}.`)
    } catch {
      // Sem permissão (ou fora de HTTPS): mostra os links selecionados para copiar à mão.
      setManual(true)
      setAviso('Não consegui copiar sozinho. Os links estão selecionados abaixo: copie com Ctrl+C.')
      requestAnimationFrame(() => caixa.current?.select())
    }
  }

  function baixar() {
    const url = URL.createObjectURL(new Blob([texto], { type: 'text/plain;charset=utf-8' }))
    const a = document.createElement('a')
    a.href = url
    a.download = ARQUIVO_PLAYLIST
    document.body.append(a)
    a.click()
    a.remove()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
    setAviso(`Arquivo ${ARQUIVO_PLAYLIST} baixado com ${quantos}.`)
  }

  return (
    <div className="playlist">
      <div className="playlist-texto">
        <p className="playlist-titulo">Vire playlist</p>
        <p>
          {links.length === musicas.length
            ? `Os links de todas as ${fmtInteiro(musicas.length)} músicas da lista.`
            : `Os links de ${fmtInteiro(links.length)} das ${fmtInteiro(musicas.length)} músicas da lista (as outras vieram sem identificador no histórico).`}{' '}
          No Spotify para computador, crie uma playlist, clique nela e cole (Ctrl+V).
        </p>
        {demonstracao && (
          <p className="playlist-demo">
            <strong>Demonstração</strong> Os links destas músicas são inventados e não abrem nada no
            Spotify.
          </p>
        )}
      </div>
      <div className="playlist-acoes">
        <button type="button" className="botao botao-cheio" onClick={copiar}>
          Copiar links da playlist
        </button>
        <button type="button" className="botao" onClick={baixar}>
          Baixar .txt
        </button>
      </div>
      <p className="nota playlist-aviso" role="status" aria-live="polite">
        {aviso}
      </p>
      {manual && (
        <textarea
          ref={caixa}
          className="playlist-manual"
          readOnly
          rows={Math.min(8, links.length)}
          value={texto}
          aria-label="Links da playlist, um por linha"
          onFocus={(e) => e.currentTarget.select()}
        />
      )}
    </div>
  )
}

export function Voltaram({
  musicas,
  demonstracao = false,
}: {
  musicas: MusicaQueVoltou[]
  demonstracao?: boolean
}) {
  if (musicas.length === 0) return <p className="nota">Nenhuma música sumiu por mais de um ano e voltou.</p>
  return (
    <>
    <Playlist musicas={musicas} demonstracao={demonstracao} />
    <ul className="voltaram">
      {musicas.slice(0, 12).map((m) => (
        <li key={`${m.faixa}-${m.artista}`} className="voltou">
          <div className="voltou-anos">
            {fmtDecimal(m.anos_sumida)}
            <small>{m.anos_sumida === 1 ? 'ano' : 'anos'} sumida</small>
          </div>
          <h4>{m.faixa}</h4>
          <p>{m.artista}</p>
          <div className="voltou-linha">
            <span>{fmtData(m.sumiu_em, true)}</span>
            <i aria-hidden="true" />
            <span>{fmtData(m.voltou_em, true)}</span>
          </div>
          <div className="voltou-linha" style={{ marginTop: 4 }}>
            <span>{plural(m.escutas_antes, 'escuta')} antes</span>
            <i aria-hidden="true" style={{ border: 0 }} />
            <span>{fmtInteiro(m.escutas_depois)} depois</span>
          </div>
        </li>
      ))}
    </ul>
    </>
  )
}

export function PrimeiroEncontro({ itens }: { itens: PrimeiraVez[] }) {
  if (itens.length === 0) return <p className="nota">Sem dados de primeiras escutas.</p>
  const ordenados = [...itens].sort((a, b) => a.primeira_escuta.localeCompare(b.primeira_escuta))
  return (
    <ol className="primeira">
      {ordenados.map((p) => (
        <li key={p.artista}>
          <span className="ano">{p.primeira_escuta.slice(0, 4)}</span>
          <div>
            <b>{p.artista}</b>
            <span>
              Primeira escuta em {fmtData(p.primeira_escuta)}, às {fmtHora(p.primeira_escuta)}, com
              “{p.primeira_faixa}”. Pico em {p.ano_pico}; {fmtHoras(p.horas)} no total.
            </span>
          </div>
        </li>
      ))}
    </ol>
  )
}

const ESTACOES: { nome: string; meses: string }[] = [
  { nome: 'verão', meses: 'dez · jan · fev' },
  { nome: 'outono', meses: 'mar · abr · mai' },
  { nome: 'inverno', meses: 'jun · jul · ago' },
  { nome: 'primavera', meses: 'set · out · nov' },
]

export function Estacoes({ linhas }: { linhas: ArtistaEstacao[] }) {
  if (linhas.length === 0) return <p className="nota">Sem dados de estações.</p>
  return (
    <div className="grade-4">
      {ESTACOES.map((e) => {
        const top = linhas.filter((l) => l.estacao === e.nome).sort((a, b) => a.posicao - b.posicao)
        return (
          <div className="estacao" key={e.nome}>
            <h3>{e.nome}</h3>
            <span className="meses">{e.meses}</span>
            <ol>
              {top.map((l) => (
                <li key={l.artista}>
                  {l.artista} <span className="nota">· {fmtHoras(l.horas)}</span>
                </li>
              ))}
            </ol>
          </div>
        )
      })}
    </div>
  )
}

function ListaPulo({ itens, classe }: { itens: PuloArtista[]; classe: string }) {
  return (
    <div>
      {itens.map((l) => (
        <div className="pulo-linha" key={l.artista}>
          <span className="nome">{l.artista}</span>
          <span className="pct">{fmtPct(l.taxa_pulo)}</span>
          <span className={`pulo-trilho ${classe}`} aria-hidden="true">
            <i style={{ width: `${l.taxa_pulo * 100}%` }} />
          </span>
        </div>
      ))}
    </div>
  )
}

export function Pulos({ linhas }: { linhas: PuloArtista[] }) {
  const { mais, menos } = useMemo(() => extremosPulo(linhas, 100, 6), [linhas])
  if (mais.length + menos.length === 0) {
    return <p className="nota">Nenhum artista com 100 reproduções ou mais para comparar.</p>
  }
  return (
    <div className="grade-2">
      <div className="bloco">
        <h3>
          <span>Mais pulados</span>
          <span>% das reproduções</span>
        </h3>
        {mais.length > 0 ? (
          <ListaPulo itens={mais} classe="mais" />
        ) : (
          <p className="nota">Poucos artistas para separar os dois grupos.</p>
        )}
      </div>
      <div className="bloco">
        <h3>
          <span>Ouvidos até o fim</span>
          <span>% das reproduções</span>
        </h3>
        <ListaPulo itens={menos} classe="menos" />
      </div>
    </div>
  )
}

export function Maratonas({ sessoes, porAno }: { sessoes: MaiorSessao[]; porAno: SessoesAno[] }) {
  return (
    <div className="grade-2">
      <div className="bloco">
        <h3>
          <span>As maiores sessões</span>
          <span>horas sem parar</span>
        </h3>
        {sessoes.length === 0 && <p className="nota">Sem dados de sessões.</p>}
        {sessoes.slice(0, 6).map((s) => (
          <div className="maratona" key={s.inicio}>
            <b>{fmtHoras(s.horas)}</b>
            <span>
              {fmtData(s.inicio)}, das {fmtHora(s.inicio)} às {fmtHora(s.fim)} ·{' '}
              {plural(s.reproducoes, 'reprodução', 'reproduções')}, mais de {s.artista_principal}
            </span>
          </div>
        ))}
      </div>
      <div className="bloco">
        <h3>
          <span>Sessões por ano</span>
        </h3>
        <div className="tabela-rolagem">
          <table className="tabela">
            <thead>
              <tr>
                <th>Ano</th>
                <th className="num">Sessões</th>
                <th className="num">Mediana</th>
                <th className="num">Maior</th>
              </tr>
            </thead>
            <tbody>
              {porAno.map((r) => (
                <tr key={r.ano}>
                  <td>{r.ano}</td>
                  <td className="num">{fmtInteiro(r.sessoes)}</td>
                  <td className="num">{fmtHoras(r.duracao_mediana_min / 60)}</td>
                  <td className="num">{fmtHoras(r.maior_sessao_min / 60)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

interface PropsBarras {
  fatias: FatiaAno[]
  ordem: string[]
  /** Nome da coluna e do resumo da tabela ("plataforma", "gênero"). */
  rotulo: string
  /** Nome do grupo cinza que junta o que não ganhou cor. */
  outros: string
  /** Fatias com este nome saem tracejadas, sem cor (ex.: horas sem gênero conhecido). */
  vazio?: string
}

/** Uma barra por ano dividida em fatias; até 6 cores fixas, o resto em cinza. */
function BarrasPorAno({ fatias, ordem, rotulo, outros, vazio }: PropsBarras) {
  const dica = useDica()
  const coloridos = ordem.filter((n) => n !== OUTROS && n !== vazio).slice(0, 6)
  const temCinza = ordem.some((n) => !coloridos.includes(n) && n !== vazio)
  const temVazio = vazio !== undefined && fatias.some((f) => f.nome === vazio)
  // Nunca uma cor gerada: o que passa de 6 (ou "outros") fica cinza.
  const cor = (n: string) => {
    const i = coloridos.indexOf(n)
    return i >= 0 ? `var(--serie-${i + 1})` : 'var(--tinta-3)'
  }
  const nomeVisivel = (n: string) => (n === OUTROS ? outros : n)
  // A fatia vazia vai sempre para o fim da barra.
  const posicao = (n: string) => (n === vazio ? ordem.length + 1 : ordem.indexOf(n))
  const anos = [...new Set(fatias.map((l) => l.ano))].sort((a, b) => a - b)
  return (
    <div>
      <div className="legenda">
        {coloridos.map((p) => (
          <span key={p}>
            <i style={{ background: cor(p) }} />
            {p}
          </span>
        ))}
        {temCinza && (
          <span>
            <i style={{ background: 'var(--tinta-3)' }} />
            {outros}
          </span>
        )}
        {temVazio && (
          <span>
            <i className="fatia-vazia" />
            {vazio}
          </span>
        )}
      </div>
      {anos.map((ano) => {
        const doAno = fatias
          .filter((l) => l.ano === ano)
          .sort((a, b) => posicao(a.nome) - posicao(b.nome))
        return (
          <div className="plat-linha" key={ano}>
            <span>{ano}</span>
            <div className="plat-barra">
              {doAno.map((l) => (
                <i
                  key={l.nome}
                  className={l.nome === vazio ? 'fatia-vazia' : undefined}
                  style={{
                    width: `${l.participacao * 100}%`,
                    background: l.nome === vazio ? undefined : cor(l.nome),
                  }}
                  {...dica(`${nomeVisivel(l.nome)} em ${ano}`, [
                    `${fmtPct(l.participacao)} do ano`,
                    fmtHoras(l.horas),
                  ])}
                />
              ))}
            </div>
          </div>
        )
      })}
      <details className="ver-tabela">
        <summary>Ver tabela de {rotulo}s</summary>
        <div className="tabela-rolagem">
          <table className="tabela">
            <thead>
              <tr>
                <th>Ano</th>
                <th>{rotulo[0].toUpperCase() + rotulo.slice(1)}</th>
                <th className="num">Horas</th>
                <th className="num">Parte do ano</th>
              </tr>
            </thead>
            <tbody>
              {fatias.map((l) => (
                <tr key={`${l.ano}-${l.nome}`}>
                  <td>{l.ano}</td>
                  <td>{nomeVisivel(l.nome)}</td>
                  <td className="num">{fmtDecimal(l.horas)}</td>
                  <td className="num">{fmtPct(l.participacao)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </div>
  )
}

export function Plataformas({ linhas }: { linhas: PlataformaAno[] }) {
  const ordem = useMemo(() => ordemPlataformas(linhas), [linhas])
  const fatias = useMemo(
    () => linhas.map((l) => ({ ano: l.ano, nome: l.plataforma, horas: l.horas, participacao: l.participacao })),
    [linhas],
  )
  return <BarrasPorAno fatias={fatias} ordem={ordem} rotulo="plataforma" outros="Outras" />
}

export function Generos({
  porAno,
  geral,
  coberturaAnos,
  fonte,
}: {
  porAno: GeneroAno[]
  geral: GeneroGeral[]
  coberturaAnos: CoberturaGenero[]
  fonte: string | null
}) {
  const { ordem, fatias } = useMemo(() => {
    const g = generosComOutros(porAno)
    return { ordem: g.ordem, fatias: fatiasComCobertura(g.fatias, coberturaAnos) }
  }, [porAno, coberturaAnos])
  if (porAno.length === 0 && fonte !== null && fonte !== 'sintetico') {
    return (
      <p className="nota">
        O comando <code>retrospectiva generos</code> já rodou, mas nenhum dos artistas consultados
        foi encontrado no MusicBrainz (gênero conhecido em 0% das horas). A busca exige o nome
        idêntico ao do MusicBrainz; aumentar <code>--limite</code> pode ajudar.
      </p>
    )
  }
  if (porAno.length === 0) {
    return (
      <p className="nota">
        Este arquivo não tem gêneros: o histórico do Spotify não traz essa informação. Para
        incluir, rode <code>retrospectiva generos --entrada my_spotify_data.zip</code> (consulta o
        MusicBrainz só com o nome de cada artista) e gere o arquivo de novo.
      </p>
    )
  }
  // Arquivos de versões antigas não trazem a cobertura: nesse caso a frase é omitida.
  const total = coberturaAnos.length > 0 ? coberturaTotal(coberturaAnos) : null
  return (
    <>
      <div className="grade-2">
        <BarrasPorAno
          fatias={fatias}
          ordem={ordem}
          rotulo="gênero"
          outros="outros gêneros"
          vazio={SEM_GENERO}
        />
        <Ranking
          titulo="Gêneros da vida inteira"
          extra="horas"
          itens={geral.slice(0, 8).map((g) => ({
            chave: g.genero,
            nome: g.genero,
            detalhe: `${plural(g.artistas, 'artista', 'artistas')} · puxado por ${g.artista_principal}`,
            valor: g.horas,
            rotulo: fmtHoras(g.horas),
          }))}
        />
      </div>
      <p className="nota">
        {fonte === 'sintetico'
          ? 'Gêneros inventados pelo gerador, como o resto da demonstração.'
          : `Gêneros do MusicBrainz, votados pela comunidade; cada artista conta só no seu gênero principal.${total === null ? '' : ` Gênero conhecido em ${fmtPct(total)} das horas de música.`}`}
      </p>
    </>
  )
}

export function Podcasts({ podcasts }: { podcasts: Podcast[] }) {
  if (podcasts.length === 0) return <p className="nota">Nenhum podcast no histórico.</p>
  return (
    <div className="tabela-rolagem">
      <table className="tabela">
        <thead>
          <tr>
            <th>Podcast</th>
            <th className="num">Horas</th>
            <th className="num">Episódios</th>
            <th>Período</th>
          </tr>
        </thead>
        <tbody>
          {podcasts.map((p) => (
            <tr key={p.podcast}>
              <td>
                <b>{p.podcast}</b>
              </td>
              <td className="num">{fmtHoras(p.horas)}</td>
              <td className="num">{fmtInteiro(p.episodios)}</td>
              <td>
                {p.primeira_vez.slice(0, 4)}–{p.ultima_vez.slice(0, 4)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

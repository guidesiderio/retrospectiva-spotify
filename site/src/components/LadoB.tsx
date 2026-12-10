import { useMemo } from 'react'
import {
  extremosPulo,
  fmtData,
  fmtDecimal,
  fmtHora,
  fmtHoras,
  fmtInteiro,
  fmtPct,
  ordemPlataformas,
  plural,
} from '../lib/dados'
import type {
  ArtistaEstacao,
  MaiorSessao,
  MusicaQueVoltou,
  PlataformaAno,
  Podcast,
  PrimeiraVez,
  PuloArtista,
  SessoesAno,
} from '../lib/tipos'
import { useDica } from './usarDica'

export function Voltaram({ musicas }: { musicas: MusicaQueVoltou[] }) {
  if (musicas.length === 0) return <p className="nota">Nenhuma música sumiu por mais de um ano e voltou.</p>
  return (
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
  )
}

export function PrimeiroEncontro({ itens }: { itens: PrimeiraVez[] }) {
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

export function Plataformas({ linhas }: { linhas: PlataformaAno[] }) {
  const dica = useDica()
  const ordem = useMemo(() => ordemPlataformas(linhas), [linhas])
  // Até 6 cores fixas; o que passar disso vira "Outras" em cinza (nunca uma cor gerada).
  const cor = (p: string) => {
    const i = ordem.indexOf(p)
    return i >= 0 && i < 6 ? `var(--serie-${i + 1})` : 'var(--tinta-3)'
  }
  const anos = [...new Set(linhas.map((l) => l.ano))].sort((a, b) => a - b)
  return (
    <div>
      <div className="legenda">
        {ordem.slice(0, 6).map((p) => (
          <span key={p}>
            <i style={{ background: cor(p) }} />
            {p}
          </span>
        ))}
        {ordem.length > 6 && (
          <span>
            <i style={{ background: 'var(--tinta-3)' }} />
            Outras
          </span>
        )}
      </div>
      {anos.map((ano) => {
        const doAno = linhas
          .filter((l) => l.ano === ano)
          .sort((a, b) => ordem.indexOf(a.plataforma) - ordem.indexOf(b.plataforma))
        return (
          <div className="plat-linha" key={ano}>
            <span>{ano}</span>
            <div className="plat-barra">
              {doAno.map((l) => (
                <i
                  key={l.plataforma}
                  style={{ width: `${l.participacao * 100}%`, background: cor(l.plataforma) }}
                  {...dica(`${l.plataforma} em ${ano}`, [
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
        <summary>Ver tabela de plataformas</summary>
        <div className="tabela-rolagem">
          <table className="tabela">
            <thead>
              <tr>
                <th>Ano</th>
                <th>Plataforma</th>
                <th className="num">Horas</th>
                <th className="num">Parte do ano</th>
              </tr>
            </thead>
            <tbody>
              {linhas.map((l) => (
                <tr key={`${l.ano}-${l.plataforma}`}>
                  <td>{l.ano}</td>
                  <td>{l.plataforma}</td>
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

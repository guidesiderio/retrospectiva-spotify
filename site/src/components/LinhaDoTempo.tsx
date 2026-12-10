import { useMemo } from 'react'
import { MESES, fmtDecimal, fmtHoras, fmtInteiro, serieMensal } from '../lib/dados'
import type { Analises } from '../lib/tipos'
import { useDica } from './usarDica'

/** Arredonda o topo do eixo para um número redondo (10, 20, 25, 50...). */
function topoRedondo(v: number): number {
  if (v <= 0) return 1
  const base = 10 ** Math.floor(Math.log10(v))
  const passo = [1, 2, 2.5, 5, 10].find((p) => p * base >= v) ?? 10
  return passo * base
}

interface Props {
  analises: Analises
  ano: number
  aoEscolherAno: (ano: number) => void
}

export function LinhaDoTempo({ analises, ano, aoEscolherAno }: Props) {
  const dica = useDica()
  const serie = useMemo(() => serieMensal(analises.horas_por_mes), [analises.horas_por_mes])
  if (serie.length === 0) return <p className="nota">Sem dados mensais neste arquivo.</p>
  const maximo = Math.max(...serie.map((s) => s.horas))
  const topo = topoRedondo(maximo)
  const pico = serie.reduce((a, b) => (b.horas > a.horas ? b : a), serie[0])

  // Quantos meses cada ano ocupa no eixo (o primeiro e o último podem ser parciais).
  const anos: { ano: number; meses: number }[] = []
  for (const s of serie) {
    const ultimo = anos.at(-1)
    if (ultimo && ultimo.ano === s.ano) ultimo.meses += 1
    else anos.push({ ano: s.ano, meses: 1 })
  }
  const colunas = `repeat(${serie.length}, minmax(0, 1fr))`

  return (
    <div className="mensal">
      {/* As colunas são atalhos de mouse (o teclado usa os botões de ano logo abaixo); por isso
          ficam escondidas do leitor de tela, que recebe o resumo em texto. Um role="img" em volta
          de botões seria controle aninhado (regra nested-interactive do axe). */}
      <p className="sr-only">
        Horas de escuta por mês. O mês com mais escuta foi {MESES[pico.mes - 1]} de {pico.ano}, com{' '}
        {fmtHoras(pico.horas)}.
      </p>
      <div className="mensal-barras" style={{ gridTemplateColumns: colunas }}>
        <div className="mensal-grade" aria-hidden="true">
          {[0.5, 1].map((f) => (
            <div key={f} style={{ bottom: `${f * 100}%` }}>
              <span>{fmtInteiro(topo * f)} h</span>
            </div>
          ))}
        </div>
        {serie.map((s) => (
          <button
            type="button"
            key={`${s.ano}-${s.mes}`}
            className={`mensal-coluna${s.ano === ano ? ' no-ano' : ''}`}
            onClick={() => aoEscolherAno(s.ano)}
            tabIndex={-1}
            aria-hidden="true"
            {...dica(`${MESES[s.mes - 1]} de ${s.ano}`, [
              `${fmtHoras(s.horas)} no total`,
              s.horas_podcast > 0 ? `${fmtHoras(s.horas_podcast)} de podcast` : 'só música',
            ])}
          >
            <i style={{ height: `${(s.horas / topo) * 100}%` }} />
          </button>
        ))}
      </div>
      <div className="mensal-anos" style={{ gridTemplateColumns: colunas }}>
        {anos.map((a) => (
          <button
            type="button"
            key={a.ano}
            style={{ gridColumn: `span ${a.meses}` }}
            className={a.ano === ano ? 'ativo' : ''}
            aria-pressed={a.ano === ano}
            onClick={() => aoEscolherAno(a.ano)}
            aria-label={`Ver o ano de ${a.ano}`}
          >
            <span className="ano-longo">{a.meses >= 4 ? a.ano : `’${String(a.ano).slice(2)}`}</span>
            <span className="ano-curto">’{String(a.ano).slice(2)}</span>
          </button>
        ))}
      </div>
      <div className="totais-anos">
        {analises.resumo_por_ano.map((r) => (
          <span key={r.ano}>
            {r.ano} <b>{fmtInteiro(Math.round(r.horas))} h</b>
          </span>
        ))}
      </div>
      <details className="ver-tabela">
        <summary>Ver tabela mês a mês</summary>
        <div className="tabela-rolagem">
          <table className="tabela">
            <thead>
              <tr>
                <th>Mês</th>
                <th className="num">Horas</th>
                <th className="num">Música</th>
                <th className="num">Podcast</th>
              </tr>
            </thead>
            <tbody>
              {serie.map((s) => (
                <tr key={`${s.ano}-${s.mes}`}>
                  <td>
                    {MESES[s.mes - 1]} de {s.ano}
                  </td>
                  <td className="num">{fmtDecimal(s.horas)}</td>
                  <td className="num">{fmtDecimal(s.horas_musica)}</td>
                  <td className="num">{fmtDecimal(s.horas_podcast)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </div>
  )
}

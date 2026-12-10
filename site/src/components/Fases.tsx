import { anosDoEixo, fmtHoras, fmtPct, fmtSemestre, indiceSemestre, limitesFases } from '../lib/dados'
import type { Fase } from '../lib/tipos'
import { useDica } from './usarDica'

export function Fases({ fases, ano }: { fases: Fase[]; ano: number }) {
  const dica = useDica()
  const { anoBase, totalSemestres } = limitesFases(fases)
  if (fases.length === 0) return <p className="nota">Sem dados de fases.</p>
  const anos = anosDoEixo(anoBase, totalSemestres)
  const colunas = `repeat(${totalSemestres}, minmax(0, 1fr))`
  const trilho = { gridTemplateColumns: colunas, '--semestres': totalSemestres } as React.CSSProperties

  return (
    <div className="fases">
      <div className="fases-eixo" aria-hidden="true">
        <span />
        <div className="fases-anos" style={{ gridTemplateColumns: colunas }}>
          {anos.map(({ ano: a, span }) => (
            <span key={a} style={{ gridColumn: `span ${span}` }}>
              {a}
            </span>
          ))}
        </div>
      </div>
      <ol style={{ listStyle: 'none', margin: 0, padding: 0 }}>
        {fases.map((f) => {
          const inicio = indiceSemestre(f.ano_inicio, f.semestre_inicio, anoBase)
          const fim = indiceSemestre(f.ano_fim, f.semestre_fim, anoBase)
          const noAno = ano >= f.ano_inicio && ano <= f.ano_fim
          const periodo =
            inicio === fim
              ? fmtSemestre(f.ano_inicio, f.semestre_inicio)
              : `${fmtSemestre(f.ano_inicio, f.semestre_inicio)} a ${fmtSemestre(f.ano_fim, f.semestre_fim)}`
          return (
            <li key={`${f.artista}-${inicio}`} className={`fase-linha${noAno ? ' no-ano' : ''}`}>
              <span className="fase-nome">
                {f.artista}
                <small>
                  {periodo} · {f.semestres} {f.semestres === 1 ? 'semestre' : 'semestres'}
                  <span className="fase-pct"> · {fmtPct(f.participacao)}</span>
                </small>
              </span>
              <div className="fase-trilho" style={trilho}>
                <span
                  className="fase-bloco"
                  tabIndex={0}
                  aria-label={`${f.artista}: ${periodo}, ${fmtHoras(f.horas)}, ${fmtPct(f.participacao)} de tudo que tocou`}
                  style={{ gridColumn: `${inicio + 1} / ${fim + 2}` }}
                  {...dica(f.artista, [
                    periodo,
                    `${fmtHoras(f.horas)} no período`,
                    `${fmtPct(f.participacao)} de tudo que tocou`,
                  ])}
                >
                  {fmtPct(f.participacao)}
                </span>
              </div>
            </li>
          )
        })}
      </ol>
    </div>
  )
}

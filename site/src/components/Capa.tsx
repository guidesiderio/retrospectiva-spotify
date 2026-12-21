import { fmtData, fmtDecimal, fmtInteiro, fmtIntervaloAnos, plural } from '../lib/dados'
import type { Retrospectiva } from '../lib/tipos'

export function Capa({ ret }: { ret: Retrospectiva }) {
  const g = ret.analises.resumo_geral[0]
  const intervalo = fmtIntervaloAnos(g.primeiro_dia, g.ultimo_dia)
  const dias = g.horas / 24
  const topo = ret.analises.top_artistas_geral[0]

  return (
    <header className="capa">
      <div className="miolo">
        <div>
          <div className="capa-sobretitulo mono">
            {ret.meta.titular && <span>retrospectiva de {ret.meta.titular}</span>}
            <span>{intervalo}</span>
            <span>{plural(g.anos, 'ano')}</span>
            <span>{ret.meta.demonstracao ? 'dados de exemplo' : 'histórico estendido'}</span>
          </div>
          <h1 id="titulo-capa" tabIndex={-1}>
            <span className="numero">{fmtInteiro(Math.round(g.horas))}</span>
            horas <span className="contorno">de</span> escuta
          </h1>
          <p className="capa-lede">
            Do dia {fmtData(g.primeiro_dia)} até {fmtData(g.ultimo_dia)}: o equivalente a{' '}
            <em>{fmtDecimal(dias)} dias seguidos</em> de música e podcast, sem parar para dormir.
            {topo && (
              <>
                {' '}
                Quem mais tocou foi <em>{topo.artista}</em>.
              </>
            )}
          </p>
          <div className="capa-numeros">
            <div>
              <b>{fmtInteiro(g.escutas)}</b>
              <span className="mono">escutas</span>
            </div>
            <div>
              <b>{fmtInteiro(g.artistas)}</b>
              <span className="mono">artistas</span>
            </div>
            <div>
              <b>{fmtInteiro(g.faixas)}</b>
              <span className="mono">músicas</span>
            </div>
          </div>
        </div>
        <div className="disco-wrap" aria-hidden="true">
          <Disco intervalo={intervalo} />
          <div className="disco-capa">
            Lado A
            <br />
            Lado B
          </div>
        </div>
      </div>
    </header>
  )
}

function Disco({ intervalo }: { intervalo: string }) {
  const sulcos = Array.from({ length: 14 }, (_, i) => 96 - i * 4.2)
  return (
    <svg className="disco" viewBox="0 0 200 200">
      <defs>
        <path id="arco-etiqueta" d="M 100 100 m -27 0 a 27 27 0 1 1 54 0 a 27 27 0 1 1 -54 0" />
      </defs>
      <circle cx="100" cy="100" r="98" fill="#1c1915" />
      {sulcos.map((r) => (
        <circle key={r} cx="100" cy="100" r={r} fill="none" stroke="#3b362e" strokeWidth="0.6" />
      ))}
      <path d="M 40 40 A 85 85 0 0 1 120 17" stroke="#efe6d4" strokeOpacity="0.18" strokeWidth="5" fill="none" strokeLinecap="round" />
      <circle cx="100" cy="100" r="38" fill="var(--laranja)" />
      <circle cx="100" cy="100" r="38" fill="none" stroke="#1c1915" strokeWidth="1" />
      <text fontSize="7" fill="#1c1915" className="disco-etiqueta" letterSpacing="1.1">
        <textPath href="#arco-etiqueta">
          Retrospectiva · {intervalo} · lado A ·
        </textPath>
      </text>
      <circle cx="100" cy="100" r="4" fill="var(--papel)" />
    </svg>
  )
}

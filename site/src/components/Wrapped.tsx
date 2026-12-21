import { useMemo } from 'react'
import {
  anosWrapped,
  compararWrapped,
  diferencaMinutos,
  fmtData,
  fmtMinutosWrapped,
  plural,
  resumoComparacao,
  textosWrapped,
} from '../lib/dados'
import type { ComparacaoTipo, LinhaOficial, LinhaRecalculada } from '../lib/dados'
import type { Analises, Meta } from '../lib/tipos'
import { SeletorAnos } from './AnoAAno'

interface Props {
  analises: Analises
  meta: Meta
  ano: number
  aoEscolherAno: (ano: number) => void
}

const TITULOS = { artista: 'Top artistas', musica: 'Top músicas' } as const

// O ícone repete o texto: "bateu/não bateu" nunca depende só da cor.
const ICONES_OFICIAL: Record<LinhaOficial['situacao'], string> = {
  bateu: '✓',
  subiu: '▲',
  desceu: '▼',
  fora: '✕',
}
const ICONES_RECALCULADO: Record<NonNullable<LinhaRecalculada['situacao']>, string> = {
  bateu: '✓',
  outra: '↕',
  fora: '○',
}

export function VoceWrapped({ analises, meta, ano, aoEscolherAno }: Props) {
  const anos = useMemo(() => anosWrapped(analises), [analises])
  if (anos.length === 0) {
    return (
      <p className="nota">
        Este arquivo não traz o Wrapped recalculado (foi gerado por uma versão anterior).
        {!meta.titular && (
          <>
            {' '}
            Rode <code>uv run retrospectiva gerar --entrada …</code> de novo para incluir esta faixa.
          </>
        )}
      </p>
    )
  }
  const anoVisto = anos.includes(ano) ? ano : (anos.at(-1) ?? ano)
  const artistas = compararWrapped(analises, anoVisto, 'artista')
  const musicas = compararWrapped(analises, anoVisto, 'musica')
  const janela = analises.wrapped_minutos.find((r) => r.ano === anoVisto)
  const minOficial = analises.comparacao_wrapped_minutos.find((r) => r.ano === anoVisto)
  const temOficial = artistas.oficial.length + musicas.oficial.length > 0 || minOficial !== undefined
  const sintetico = meta.wrapped?.fonte === 'sintetico'
  const minRecalculado = minOficial?.minutos_recalculado ?? janela?.minutos ?? null
  const dif = minOficial ? diferencaMinutos(minOficial.minutos_oficial, minRecalculado) : null
  const t = textosWrapped(meta.titular)

  return (
    <>
      <SeletorAnos anos={anos} ano={anoVisto} aoEscolherAno={aoEscolherAno} rotulo="Ano do Wrapped" />
      <p className="sr-only" aria-live="polite">
        Mostrando o Wrapped de {anoVisto}.
      </p>
      {anoVisto !== ano && (
        <p className="nota">
          Sem Wrapped recalculado para {ano}; mostrando {anoVisto}.
        </p>
      )}
      {sintetico && (
        <p className="wr-aviso" role="note">
          <strong>Oficial inventado</strong>
          Na demonstração, o “Wrapped oficial” também é sintético: foi criado pelo gerador só para
          mostrar a comparação.
        </p>
      )}

      <article className="wr" key={anoVisto} aria-label={`Wrapped de ${anoVisto}`}>
        <div className="kpis wr-minutos">
          {minOficial && (
            <div className="kpi">
              <b>{fmtMinutosWrapped(minOficial.minutos_oficial)}</b>
              <small>Wrapped oficial</small>
            </div>
          )}
          {minRecalculado !== null && (
            <div className="kpi">
              <b>{fmtMinutosWrapped(minRecalculado)}</b>
              <small>Recalculado aqui</small>
            </div>
          )}
          {minOficial && (
            <div className="kpi">
              <b>{dif ? dif.pct : '—'}</b>
              <small>{dif ? `diferença · ${dif.texto} no recálculo` : 'diferença'}</small>
            </div>
          )}
          {!minOficial && janela && (
            <>
              <div className="kpi">
                <b>{fmtMinutosWrapped(janela.minutos_musica)}</b>
                <small>de música</small>
              </div>
              <div className="kpi">
                <b>{fmtMinutosWrapped(janela.minutos_podcast)}</b>
                <small>de podcast</small>
              </div>
            </>
          )}
        </div>
        {janela && (
          <p className="wr-periodo">
            Período contado: {fmtData(janela.inicio, true)} a {fmtData(janela.fim, true)}
          </p>
        )}
        {janela?.parcial && (
          <p className="wr-parcial" role="note">
            <span aria-hidden="true">!</span>
            <span>
              <b>Ano incompleto.</b> {t.oHistorico} não cobre a janela inteira deste ano, então os
              números daqui ficam menores que os do Wrapped de verdade.
            </span>
          </p>
        )}

        {temOficial && <Placar comparacoes={[artistas, musicas]} />}

        <div className={temOficial ? 'wr-colunas' : 'wr-colunas wr-sem-oficial'}>
          {temOficial && (
            <>
              <section className="bloco wr-coluna wr-oficial" aria-labelledby="wr-oficial-titulo">
                <h3 id="wr-oficial-titulo">
                  <span>Wrapped oficial</span>
                  <span>{sintetico ? 'sintético' : t.anotadoPor}</span>
                </h3>
                <ListaOficial c={artistas} ano={anoVisto} />
                <ListaOficial c={musicas} ano={anoVisto} />
              </section>
              <div className="wr-versus" aria-hidden="true">
                ×
              </div>
            </>
          )}
          <section className="bloco wr-coluna" aria-labelledby="wr-recalculado-titulo">
            <h3 id="wr-recalculado-titulo">
              <span>Recalculado aqui</span>
              <span>{t.doHistorico}</span>
            </h3>
            <ListaRecalculada c={artistas} />
            <ListaRecalculada c={musicas} />
          </section>
          {!temOficial && (
            <aside className="wr-como" aria-label="Como comparar com o oficial">
              <p className="wr-como-titulo">Sem o oficial de {anoVisto}</p>
              {meta.titular ? (
                <p>
                  O Wrapped oficial deste ano não foi anotado, então aqui aparece só o recálculo a
                  partir do histórico de {meta.titular}.
                </p>
              ) : (
                <p>
                  Para comparar com o seu Wrapped de verdade, anote o top 5 de artistas, o top 5 de
                  músicas e os minutos em <code>data/wrapped.toml</code> (o modelo comentado está em{' '}
                  <code>docs/wrapped.exemplo.toml</code>) e rode{' '}
                  <code>uv run retrospectiva gerar --entrada …</code> de novo.
                </p>
              )}
            </aside>
          )}
        </div>
      </article>
    </>
  )
}

/** "2/5" grande + a frase do resumo, para artistas e músicas. */
function Placar({ comparacoes }: { comparacoes: ComparacaoTipo[] }) {
  const linhas = comparacoes.filter((c) => c.oficial.length > 0)
  if (linhas.length === 0) return null
  return (
    <ul className="wr-placar">
      {linhas.map((c) => (
        <li key={c.tipo}>
          <b aria-hidden="true">
            {c.oficial.filter((l) => l.situacao === 'bateu').length}/{c.oficial.length}
          </b>
          <span>{resumoComparacao(c)}</span>
        </li>
      ))}
    </ul>
  )
}

function ListaOficial({ c, ano }: { c: ComparacaoTipo; ano: number }) {
  return (
    <div className="wr-lista">
      <h4>{TITULOS[c.tipo]}</h4>
      {c.oficial.length === 0 ? (
        <p className="nota">
          {c.tipo === 'artista' ? 'Sem artistas anotados' : 'Sem músicas anotadas'} para {ano}.
        </p>
      ) : (
        <ol className="wr-itens">
            {c.oficial.map((l) => (
              <li key={`${l.posicao}-${l.nome}`}>
                <span className="wr-pos">{l.posicao}</span>
                <span className="wr-nome">
                  {l.nome}
                  {l.artista && <small>{l.artista}</small>}
                </span>
                <span className={`selo selo-${l.situacao}`}>
                  <span aria-hidden="true">{ICONES_OFICIAL[l.situacao]}</span> {l.rotulo}
                </span>
              </li>
          ))}
        </ol>
      )}
    </div>
  )
}

function ListaRecalculada({ c }: { c: ComparacaoTipo }) {
  return (
    <div className="wr-lista">
      <h4>
        {TITULOS[c.tipo]}
        <span>{c.tipo === 'artista' ? 'por tempo' : 'por escutas'}</span>
      </h4>
      {c.recalculado.length === 0 ? (
        <p className="nota">Nada tocou dentro da janela.</p>
      ) : (
        <ol className="wr-itens">
          {c.recalculado.map((l) => (
            <li key={`${l.posicao}-${l.nome}`}>
              <span className="wr-pos">{l.posicao}</span>
              <span className="wr-nome">
                {l.nome}
                <small>
                  {l.artista ? `${l.artista} · ` : ''}
                  {c.tipo === 'artista' ? fmtMinutosWrapped(l.minutos) : plural(l.escutas, 'escuta')}
                </small>
              </span>
              {l.situacao && (
                <span className={`selo selo-${l.situacao}`}>
                  <span aria-hidden="true">{ICONES_RECALCULADO[l.situacao]}</span> {l.rotulo}
                </span>
              )}
            </li>
          ))}
        </ol>
      )}
    </div>
  )
}

import {
  filtrarAno,
  fmtData,
  fmtHoras,
  fmtInteiro,
  fmtMinutos,
  fmtPct,
  fraseDoAno,
  plural,
} from '../lib/dados'
import type { Analises } from '../lib/tipos'
import { Ranking } from './Faixa'

interface Props {
  analises: Analises
  anos: number[]
  ano: number
  aoEscolherAno: (ano: number) => void
}

export function SeletorAnos({
  anos,
  ano,
  aoEscolherAno,
  rotulo = 'Escolha o ano',
}: Omit<Props, 'analises'> & { rotulo?: string }) {
  return (
    <div className="seletor-anos" role="group" aria-label={rotulo}>
      {anos.map((a) => (
        <button
          type="button"
          key={a}
          aria-pressed={a === ano}
          onClick={() => aoEscolherAno(a)}
        >
          {a}
        </button>
      ))}
    </div>
  )
}

export function AnoAAno({ analises, anos, ano, aoEscolherAno }: Props) {
  const resumo = analises.resumo_por_ano.find((r) => r.ano === ano)
  const sessoes = analises.sessoes_por_ano.find((r) => r.ano === ano)
  const artistas = filtrarAno(analises.top_artistas_ano, ano).sort((a, b) => a.posicao - b.posicao)
  const musicas = filtrarAno(analises.top_musicas_ano, ano).sort((a, b) => a.posicao - b.posicao)
  const descobertas = filtrarAno(analises.descobertas, ano).sort((a, b) => a.posicao - b.posicao)

  return (
    <>
      <SeletorAnos anos={anos} ano={ano} aoEscolherAno={aoEscolherAno} />
      <p className="sr-only" aria-live="polite">
        Mostrando {ano}.
      </p>
      <article className="capitulo" key={ano}>
        <div className="capitulo-abertura">
          <div className="capitulo-ano" aria-hidden="true">
            {ano}
          </div>
          <p className="capitulo-frase">{fraseDoAno(analises, ano)}</p>
        </div>

        {resumo && (
          <div className="kpis">
            <Kpi valor={fmtInteiro(Math.round(resumo.horas))} rotulo="horas" />
            <Kpi valor={fmtInteiro(resumo.escutas)} rotulo="escutas" />
            <Kpi valor={fmtInteiro(resumo.dias_com_escuta)} rotulo="dias com play" />
            <Kpi valor={fmtMinutos(resumo.minutos_por_dia_ativo)} rotulo="por dia com play" />
            <Kpi valor={fmtPct(resumo.taxa_pulo)} rotulo="músicas puladas" />
            {sessoes && (
              <Kpi valor={fmtMinutos(sessoes.maior_sessao_min)} rotulo="maior sessão" />
            )}
          </div>
        )}

        <Ranking
          titulo="Artistas do ano"
          extra="horas"
          itens={artistas.map((r) => ({
            chave: r.artista,
            nome: r.artista,
            detalhe: plural(r.escutas, 'escuta'),
            valor: r.horas,
            rotulo: fmtHoras(r.horas),
          }))}
        />
        <Ranking
          titulo="Músicas do ano"
          extra="escutas"
          itens={musicas.map((r) => ({
            chave: `${r.faixa}-${r.artista}`,
            nome: r.faixa,
            detalhe: r.artista,
            valor: r.escutas,
            rotulo: fmtInteiro(r.escutas),
          }))}
        />
        {descobertas.length > 0 && (
          <Ranking
            titulo="Descobertas do ano"
            extra="horas no ano"
            itens={descobertas.map((r) => ({
              chave: r.artista,
              nome: r.artista,
              detalhe: `primeira escuta em ${fmtData(r.primeira_escuta)}`,
              valor: r.horas_no_ano,
              rotulo: fmtHoras(r.horas_no_ano),
            }))}
          />
        )}
        {sessoes && resumo && (
          <div className="bloco">
            <h3>
              <span>Como foram as sessões</span>
            </h3>
            <p>
              {fmtInteiro(sessoes.sessoes)} sessões de escuta (uma sessão termina depois de 30
              minutos de silêncio). A sessão típica durou{' '}
              <b>{fmtMinutos(sessoes.duracao_mediana_min)}</b> e teve cerca de{' '}
              {fmtInteiro(Math.round(sessoes.reproducoes_por_sessao))} reproduções.{' '}
              {fmtPct(resumo.taxa_aleatorio)} das músicas tocaram no modo aleatório.
              {resumo.horas_podcast > 0 && (
                <> Podcasts ocuparam {fmtHoras(resumo.horas_podcast)} do ano.</>
              )}
            </p>
          </div>
        )}
      </article>
    </>
  )
}

function Kpi({ valor, rotulo }: { valor: string; rotulo: string }) {
  return (
    <div className="kpi">
      <b>{valor}</b>
      <small>{rotulo}</small>
    </div>
  )
}

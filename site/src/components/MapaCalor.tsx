import { useMemo, useState } from 'react'
import {
  DIAS_SEMANA,
  DIAS_SEMANA_LONGOS,
  fmtInteiro,
  fmtMinutos,
  fmtPct,
  matrizCalor,
  picoCalor,
} from '../lib/dados'
import type { CelulaCalor } from '../lib/tipos'
import { useDica } from './usarDica'

const HORAS = Array.from({ length: 24 }, (_, h) => h)

/** Período do dia de uma hora, para o texto de destaque. */
function periodo(hora: number): string {
  if (hora < 6) return 'de madrugada'
  if (hora < 12) return 'de manhã'
  if (hora < 18) return 'à tarde'
  return 'à noite'
}

export function MapaCalor({
  celulas,
  ano,
  fuso,
}: {
  celulas: CelulaCalor[]
  ano: number
  fuso: string
}) {
  const dica = useDica()
  const [vidaInteira, setVidaInteira] = useState(false)
  const alvo = vidaInteira ? null : ano
  const { matriz, maximo, total } = useMemo(() => matrizCalor(celulas, alvo), [celulas, alvo])
  const pico = picoCalor(matriz)
  const fimDeSemana = matriz.slice(5).flat().reduce((s, v) => s + v, 0)
  const madrugada = matriz.reduce((s, linha) => s + linha.slice(0, 6).reduce((a, b) => a + b, 0), 0)
  const rotuloAlvo = vidaInteira ? 'na vida inteira' : `em ${ano}`

  return (
    <div>
      <div className="calor-controles">
        <div className="alternar" role="group" aria-label="Período do mapa">
          <button type="button" aria-pressed={!vidaInteira} onClick={() => setVidaInteira(false)}>
            {ano}
          </button>
          <button type="button" aria-pressed={vidaInteira} onClick={() => setVidaInteira(true)}>
            Vida inteira
          </button>
        </div>
        <span className="nota">Hora em que cada reprodução começou, no fuso {fuso}.</span>
      </div>
      <div className="calor-rolagem">
        <div
          className="calor"
          role="img"
          aria-label={`Minutos ouvidos por dia da semana e hora ${rotuloAlvo}.${
            pico.dia >= 0 ? ` Pico: ${DIAS_SEMANA_LONGOS[pico.dia]} às ${pico.hora} h.` : ''
          } A tabela completa está logo abaixo.`}
        >
          <span />
          {HORAS.map((h) => (
            <span key={h} className="calor-hora" aria-hidden="true">
              {h % 3 === 0 ? h : ''}
            </span>
          ))}
          {matriz.map((linha, d) => (
            <Linha key={DIAS_SEMANA[d]} d={d} linha={linha} maximo={maximo} pico={pico} dica={dica} />
          ))}
        </div>
      </div>
      <div className="calor-legenda" aria-hidden="true">
        <span>menos</span>
        <span className="rampa" />
        <span>mais</span>
        <span style={{ marginLeft: 12 }}>□ contorno = pico</span>
      </div>
      <details className="ver-tabela">
        <summary>Ver tabela do mapa (minutos)</summary>
        <div className="tabela-rolagem">
          <table className="tabela">
            <thead>
              <tr>
                <th>Hora</th>
                {DIAS_SEMANA.map((d) => (
                  <th key={d} className="num">
                    {d}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {HORAS.map((h) => (
                <tr key={h}>
                  <td>{h} h</td>
                  {matriz.map((linha, d) => (
                    <td key={DIAS_SEMANA[d]} className="num">
                      {fmtInteiro(Math.round(linha[h]))}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
      {total > 0 && pico.dia >= 0 && (
        <p className="destaque-texto">
          O horário nobre {rotuloAlvo} foi <b>{DIAS_SEMANA_LONGOS[pico.dia]}</b>, às{' '}
          <b>{pico.hora} h</b> ({periodo(pico.hora)}). O fim de semana levou{' '}
          {fmtPct(fimDeSemana / total)} da escuta, e a madrugada (0 h às 6 h),{' '}
          {fmtPct(madrugada / total)}.
        </p>
      )}
    </div>
  )
}

function Linha({
  d,
  linha,
  maximo,
  pico,
  dica,
}: {
  d: number
  linha: number[]
  maximo: number
  pico: { dia: number; hora: number }
  dica: ReturnType<typeof useDica>
}) {
  return (
    <>
      <span className="calor-rotulo">{DIAS_SEMANA[d]}</span>
      {linha.map((minutos, h) => {
        // Escala linear: a cor só fica forte onde a escuta realmente se concentra.
        const intensidade = maximo > 0 ? minutos / maximo : 0
        const ehPico = d === pico.dia && h === pico.hora
        return (
          <span
            key={h}
            className={`calor-celula${ehPico ? ' pico' : ''}`}
            {...dica(`${DIAS_SEMANA_LONGOS[d]}, ${h} h`, [fmtMinutos(minutos)])}
          >
            <i style={{ opacity: minutos > 0 ? 0.04 + intensidade * 0.96 : 0 }} />
          </span>
        )
      })}
    </>
  )
}

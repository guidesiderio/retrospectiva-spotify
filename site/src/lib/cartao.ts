// Desenha o cartão compartilhável (1080 × 1350, formato de story/feed) num canvas.
import { quebrarLinhas, type DadosCartao } from './dados'

export const LARGURA_CARTAO = 1080
export const ALTURA_CARTAO = 1350

const PAPEL = '#f2ebdd'
const TINTA = '#1c1915'
const TINTA_2 = '#5a5247'
const LARANJA = '#e8461e'
const AZUL = '#1f4fbf'
const AMARELO = '#f5c400'

const DISPLAY = '"Big Shoulders Display", "Arial Narrow", sans-serif'
const MONO = '"Martian Mono", ui-monospace, monospace'
const TEXTO = 'Newsreader, Georgia, serif'

/** Garante que as fontes da web estejam prontas antes de desenhar (senão o canvas usa a reserva). */
export async function carregarFontesCartao(): Promise<void> {
  if (!('fonts' in document)) return
  await Promise.allSettled([
    document.fonts.load(`900 100px ${DISPLAY}`),
    document.fonts.load(`800 100px ${DISPLAY}`),
    document.fonts.load(`400 20px ${MONO}`),
    document.fonts.load(`600 20px ${MONO}`),
    document.fonts.load(`italic 400 20px ${TEXTO}`),
  ])
}

export function desenharCartao(canvas: HTMLCanvasElement, d: DadosCartao): void {
  canvas.width = LARGURA_CARTAO
  canvas.height = ALTURA_CARTAO
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  const M = 72 // margem

  ctx.fillStyle = PAPEL
  ctx.fillRect(0, 0, LARGURA_CARTAO, ALTURA_CARTAO)

  // disco saindo pela borda direita
  const cx = LARGURA_CARTAO - 60
  const cy = 330
  ctx.fillStyle = AZUL
  ctx.beginPath()
  ctx.arc(cx + 18, cy + 22, 300, 0, Math.PI * 2)
  ctx.fill()
  ctx.fillStyle = TINTA
  ctx.beginPath()
  ctx.arc(cx, cy, 300, 0, Math.PI * 2)
  ctx.fill()
  ctx.strokeStyle = '#3b362e'
  ctx.lineWidth = 2
  for (let r = 290; r > 120; r -= 14) {
    ctx.beginPath()
    ctx.arc(cx, cy, r, 0, Math.PI * 2)
    ctx.stroke()
  }
  ctx.fillStyle = LARANJA
  ctx.beginPath()
  ctx.arc(cx, cy, 110, 0, Math.PI * 2)
  ctx.fill()
  ctx.fillStyle = PAPEL
  ctx.beginPath()
  ctx.arc(cx, cy, 12, 0, Math.PI * 2)
  ctx.fill()

  // cabeçalho
  ctx.fillStyle = TINTA
  ctx.textBaseline = 'alphabetic'
  ctx.font = `600 26px ${MONO}`
  ctx.fillText('RETROSPECTIVA', M, M + 26)
  ctx.font = `400 22px ${MONO}`
  ctx.fillStyle = TINTA_2
  ctx.fillText(d.subtitulo.toUpperCase(), M, M + 62)

  // título (ano ou "a vida inteira")
  ctx.fillStyle = TINTA
  const tituloLongo = d.titulo.length > 6
  ctx.font = `900 ${tituloLongo ? 130 : 300}px ${DISPLAY}`
  const linhasTitulo = tituloLongo
    ? quebrarLinhas(d.titulo.toUpperCase(), 640, (s) => ctx.measureText(s).width, 2)
    : [d.titulo]
  let y = tituloLongo ? 280 : 400
  for (const linha of linhasTitulo) {
    ctx.fillText(linha, M - 6, y)
    y += 120
  }
  if (!tituloLongo) y = 420

  // número grande
  y += 150
  ctx.fillStyle = LARANJA
  ctx.font = `900 190px ${DISPLAY}`
  ctx.fillText(d.numero, M - 4, y)
  const larguraNumero = ctx.measureText(d.numero).width
  ctx.fillStyle = TINTA
  ctx.font = `800 46px ${DISPLAY}`
  const rotulo = quebrarLinhas(d.rotuloNumero.toUpperCase(), 260, (s) => ctx.measureText(s).width, 2)
  rotulo.forEach((l, i) => ctx.fillText(l, M + larguraNumero + 24, y - 60 + i * 48))

  // linha divisória
  y += 44
  ctx.fillRect(M, y, LARGURA_CARTAO - 2 * M, 4)

  // coluna esquerda: destaques; coluna direita: lista
  const colunaEsq = M
  const colunaDir = 590
  const larguraEsq = colunaDir - colunaEsq - 40
  let ye = y + 64
  for (const dest of d.destaques) {
    ctx.fillStyle = TINTA_2
    ctx.font = `400 20px ${MONO}`
    ctx.fillText(dest.rotulo.toUpperCase(), colunaEsq, ye)
    ctx.fillStyle = TINTA
    ctx.font = `800 52px ${DISPLAY}`
    const linhas = quebrarLinhas(dest.valor, larguraEsq, (s) => ctx.measureText(s).width, 2)
    linhas.forEach((l, i) => ctx.fillText(l, colunaEsq, ye + 54 + i * 50))
    ye += 54 + linhas.length * 50 + 52
  }

  let yd = y + 64
  ctx.fillStyle = TINTA_2
  ctx.font = `400 20px ${MONO}`
  ctx.fillText(d.lista.rotulo.toUpperCase(), colunaDir, yd)
  yd += 16
  d.lista.itens.forEach((item, i) => {
    yd += 78
    ctx.fillStyle = i === 0 ? LARANJA : TINTA_2
    ctx.font = `600 24px ${MONO}`
    ctx.fillText(String(i + 1).padStart(2, '0'), colunaDir, yd)
    ctx.fillStyle = TINTA
    ctx.font = `${i === 0 ? 900 : 800} 46px ${DISPLAY}`
    const [linha] = quebrarLinhas(item, LARGURA_CARTAO - M - colunaDir - 60, (s) => ctx.measureText(s).width, 1)
    ctx.fillText(linha ?? '', colunaDir + 56, yd)
  })

  // rodapé
  const yRodape = ALTURA_CARTAO - 96
  if (d.demonstracao) {
    ctx.fillStyle = AMARELO
    ctx.fillRect(0, yRodape, LARGURA_CARTAO, 96)
    ctx.fillStyle = TINTA
    ctx.font = `600 24px ${MONO}`
    ctx.fillText('DEMONSTRAÇÃO · DADOS SINTÉTICOS, NÃO SÃO REAIS', M, yRodape + 58)
  } else {
    ctx.fillStyle = TINTA
    ctx.fillRect(M, yRodape, LARGURA_CARTAO - 2 * M, 3)
    ctx.font = `italic 400 30px ${TEXTO}`
    ctx.fillText('feito a partir do histórico estendido do Spotify', M, yRodape + 56)
  }
}

export function nomeArquivoCartao(d: DadosCartao): string {
  const base = d.titulo
    .toLowerCase()
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '')
  return `retrospectiva-${base}.png`
}

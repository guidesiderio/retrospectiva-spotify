// Lógica pura do site: validação do JSON, formatação em pt-BR e derivações para os gráficos.
import type {
  Analises,
  CelulaCalor,
  CoberturaGenero,
  ComparacaoWrapped,
  Fase,
  GeneroAno,
  HorasMes,
  PlataformaAno,
  MusicaQueVoltou,
  PuloArtista,
  Retrospectiva,
  TipoWrapped,
  WrappedRecalculado,
} from './tipos'

const ANALISES_OBRIGATORIAS: (keyof Analises)[] = [
  'resumo_geral',
  'resumo_por_ano',
  'horas_por_mes',
  'top_artistas_ano',
  'top_musicas_ano',
  'mapa_calor',
]

/** Confere o mínimo do formato e devolve a retrospectiva tipada (ou lança erro em português). */
export function validarRetrospectiva(bruto: unknown): Retrospectiva {
  if (typeof bruto !== 'object' || bruto === null) {
    throw new Error('O arquivo não é um JSON de objeto.')
  }
  const obj = bruto as Record<string, unknown>
  const analises = obj.analises as Record<string, unknown> | undefined
  if (
    typeof obj.meta !== 'object' ||
    obj.meta === null ||
    typeof analises !== 'object' ||
    analises === null ||
    Array.isArray(analises)
  ) {
    throw new Error('Faltam as chaves "meta" e "analises": gere o arquivo com `retrospectiva gerar`.')
  }
  const faltando = ANALISES_OBRIGATORIAS.filter((k) => !Array.isArray(analises[k]))
  if (faltando.length > 0) {
    throw new Error(`Faltam análises no arquivo: ${faltando.join(', ')}.`)
  }
  const geral = (analises.resumo_geral as Record<string, unknown>[])[0]
  if (!geral || typeof geral.primeiro_dia !== 'string' || typeof geral.ultimo_dia !== 'string') {
    throw new Error('O arquivo não tem nenhuma escuta.')
  }
  if ((analises.resumo_por_ano as unknown[]).length === 0) {
    throw new Error('O arquivo não tem nenhum ano com escutas.')
  }
  const numericos = ['horas', 'escutas', 'artistas', 'anos'].filter((k) => !Number.isFinite(geral[k]))
  if (numericos.length > 0) {
    throw new Error(`O resumo geral do arquivo tem valores inválidos em: ${numericos.join(', ')}.`)
  }
  // Análises opcionais ausentes viram listas vazias, para o site não quebrar com versões antigas.
  const chaves: (keyof Analises)[] = [
    ...ANALISES_OBRIGATORIAS,
    'top_artistas_geral',
    'top_musicas_geral',
    'musicas_que_voltaram',
    'fases',
    'taxa_pulo_artista',
    'primeira_vez_favoritos',
    'sessoes_por_ano',
    'maiores_sessoes',
    'plataformas',
    'podcasts',
    'estacoes',
    'descobertas',
    'generos_por_ano',
    'generos_geral',
    'cobertura_generos',
    'wrapped_recalculado',
    'wrapped_minutos',
    'comparacao_wrapped',
    'comparacao_wrapped_minutos',
  ]
  const completas = Object.fromEntries(
    chaves.map((k) => [k, Array.isArray(analises[k]) ? analises[k] : []]),
  ) as unknown as Analises
  // Campos novos dentro de análises antigas: a URI da faixa pode faltar.
  completas.musicas_que_voltaram = completas.musicas_que_voltaram.map((m) => ({
    ...m,
    faixa_uri: typeof m.faixa_uri === 'string' ? m.faixa_uri : null,
  }))
  const ehTipo = (t: unknown) => t === 'artista' || t === 'musica'
  completas.wrapped_recalculado = completas.wrapped_recalculado.filter(
    (r) => Number.isFinite(r.ano) && Number.isFinite(r.posicao) && ehTipo(r.tipo),
  )
  completas.comparacao_wrapped = completas.comparacao_wrapped
    .filter((r) => Number.isFinite(r.ano) && Number.isFinite(r.posicao_oficial) && ehTipo(r.tipo))
    .map((r) => ({
      ...r,
      posicao_recalculada: Number.isFinite(r.posicao_recalculada) ? r.posicao_recalculada : null,
    }))
  const m = obj.meta as Record<string, unknown>
  const meta: Retrospectiva['meta'] = {
    versao: typeof m.versao === 'string' ? m.versao : '?',
    gerado_em: typeof m.gerado_em === 'string' ? m.gerado_em : '',
    fuso: typeof m.fuso === 'string' ? m.fuso : 'America/Fortaleza',
    demonstracao: m.demonstracao === true,
    titular: typeof m.titular === 'string' && m.titular.trim() ? m.titular.trim().slice(0, 60) : null,
    generos: lerMetaGeneros(m.generos),
    wrapped: lerMetaWrapped(m.wrapped),
    wrapped_fim: ehDiaMes(m.wrapped_fim) ? m.wrapped_fim : FIM_WRAPPED_PADRAO,
  }
  return { meta, analises: completas }
}

/** Fim padrão da janela do Wrapped recalculado (o Spotify não divulga o corte). */
export const FIM_WRAPPED_PADRAO = '11-15'

const ehDiaMes = (v: unknown): v is string => typeof v === 'string' && /^\d{2}-\d{2}$/.test(v)

function lerMetaWrapped(bruto: unknown): Retrospectiva['meta']['wrapped'] {
  if (typeof bruto !== 'object' || bruto === null) return null
  const w = bruto as Record<string, unknown>
  return {
    fonte: typeof w.fonte === 'string' ? w.fonte : '?',
    anos: Array.isArray(w.anos) ? w.anos.filter((a): a is number => Number.isFinite(a)) : [],
    fim_janela: ehDiaMes(w.fim_janela) ? w.fim_janela : FIM_WRAPPED_PADRAO,
  }
}

function lerMetaGeneros(bruto: unknown): Retrospectiva['meta']['generos'] {
  if (typeof bruto !== 'object' || bruto === null) return null
  const g = bruto as Record<string, unknown>
  return {
    fonte: typeof g.fonte === 'string' ? g.fonte : '?',
    artistas: typeof g.artistas === 'number' ? g.artistas : 0,
  }
}

// ---------- formatação ----------

const inteiro = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 })
const umaCasa = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 1 })

export const fmtInteiro = (n: number) => inteiro.format(n)
export const fmtDecimal = (n: number) => umaCasa.format(n)
/** Fração em porcentagem; nulo (sem base para calcular) vira travessão. */
export const fmtPct = (fracao: number | null | undefined) =>
  fracao == null || !Number.isFinite(fracao) ? '—' : `${umaCasa.format(fracao * 100)}%`

/** 95.5 → "95 h 30 min"; 0.75 → "45 min"; 1000 → "1.000 h". */
export function fmtHoras(horas: number): string {
  if (horas >= 100) return `${inteiro.format(Math.round(horas))} h`
  const totalMin = Math.round(horas * 60)
  const h = Math.floor(totalMin / 60)
  const m = totalMin % 60
  if (h === 0) return `${m} min`
  if (m === 0) return `${inteiro.format(h)} h`
  return `${h} h ${String(m).padStart(2, '0')} min`
}

/** Minutos (ex.: 83.4) → "1 h 23 min". */
export const fmtMinutos = (min: number) => fmtHoras(min / 60)

export const MESES = [
  'janeiro',
  'fevereiro',
  'março',
  'abril',
  'maio',
  'junho',
  'julho',
  'agosto',
  'setembro',
  'outubro',
  'novembro',
  'dezembro',
]
export const MESES_CURTOS = MESES.map((m) => m.slice(0, 3))
export const DIAS_SEMANA = ['seg', 'ter', 'qua', 'qui', 'sex', 'sáb', 'dom']
export const DIAS_SEMANA_LONGOS = [
  'segunda',
  'terça',
  'quarta',
  'quinta',
  'sexta',
  'sábado',
  'domingo',
]

/** "2016-03-01" ou "2016-03-01T17:34:38" → "1 de março de 2016" (sem conversão de fuso). */
export function fmtData(iso: string, curto = false): string {
  const [a, m, d] = iso.slice(0, 10).split('-').map(Number)
  const mes = curto ? MESES_CURTOS[m - 1] : MESES[m - 1]
  return `${d} de ${mes} de ${a}`
}

/** "2016-03-01T17:34:38" → "17h34". */
export function fmtHora(iso: string): string {
  const hhmm = iso.slice(11, 16)
  return hhmm ? hhmm.replace(':', 'h') : ''
}

export const fmtSemestre = (ano: number, semestre: number) => `${ano}.${semestre}`

/** "2016–2026", ou só "2026" quando o histórico cabe num ano. */
export function fmtIntervaloAnos(primeiroDia: string, ultimoDia: string): string {
  const ini = primeiroDia.slice(0, 4)
  const fim = ultimoDia.slice(0, 4)
  return ini === fim ? ini : `${ini}–${fim}`
}

/** Plural simples: plural(1, 'artista') → "1 artista"; plural(3, 'artista') → "3 artistas". */
export function plural(n: number, singular: string, pluralForma = `${singular}s`): string {
  return `${fmtInteiro(n)} ${n === 1 ? singular : pluralForma}`
}

// ---------- derivações ----------

export function filtrarAno<T extends { ano: number }>(linhas: T[], ano: number): T[] {
  return linhas.filter((l) => l.ano === ano)
}

export function anosDisponiveis(analises: Analises): number[] {
  return [...new Set(analises.resumo_por_ano.map((r) => r.ano))].sort((a, b) => a - b)
}

/** Matriz 7×24 (segunda a domingo × 0 a 23 h) com os minutos; `ano = null` soma a vida inteira. */
export function matrizCalor(
  celulas: CelulaCalor[],
  ano: number | null,
): { matriz: number[][]; maximo: number; total: number } {
  const matriz = Array.from({ length: 7 }, () => new Array<number>(24).fill(0))
  let maximo = 0
  let total = 0
  for (const c of celulas) {
    if (c.ano !== ano) continue
    const linha = matriz[c.dia_semana - 1]
    if (!linha || c.hora < 0 || c.hora > 23) continue
    linha[c.hora] += c.minutos
  }
  for (const linha of matriz) {
    for (const v of linha) {
      maximo = Math.max(maximo, v)
      total += v
    }
  }
  return { matriz, maximo, total }
}

/** O pico do mapa de calor: dia e hora com mais minutos (dia = -1 se não houver escuta). */
export function picoCalor(matriz: number[][]): { dia: number; hora: number; minutos: number } {
  let pico = { dia: -1, hora: -1, minutos: 0 }
  matriz.forEach((linha, dia) =>
    linha.forEach((minutos, hora) => {
      if (minutos > pico.minutos) pico = { dia, hora, minutos }
    }),
  )
  return pico
}

/** Meses em sequência, preenchendo com zero os meses sem escuta entre o primeiro e o último. */
export function serieMensal(linhas: HorasMes[]): HorasMes[] {
  if (linhas.length === 0) return []
  const chave = (a: number, m: number) => a * 12 + (m - 1)
  const mapa = new Map(linhas.map((l) => [chave(l.ano, l.mes), l]))
  const chaves = [...mapa.keys()]
  const inicio = Math.min(...chaves)
  const fim = Math.max(...chaves)
  const serie: HorasMes[] = []
  for (let k = inicio; k <= fim; k++) {
    const ano = Math.floor(k / 12)
    const mes = (k % 12) + 1
    serie.push(mapa.get(k) ?? { ano, mes, horas: 0, horas_musica: 0, horas_podcast: 0 })
  }
  return serie
}

/** Índice do semestre na linha do tempo das fases (0 = primeiro semestre do primeiro ano). */
export function indiceSemestre(ano: number, semestre: number, anoBase: number): number {
  return (ano - anoBase) * 2 + (semestre - 1)
}

/** Rótulos do eixo das fases: cada ano ocupa 2 semestres, menos o último se a grade for ímpar. */
export function anosDoEixo(anoBase: number, totalSemestres: number): { ano: number; span: number }[] {
  return Array.from({ length: Math.ceil(totalSemestres / 2) }, (_, i) => ({
    ano: anoBase + i,
    span: Math.min(2, totalSemestres - i * 2),
  }))
}

export function limitesFases(fases: Fase[]): { anoBase: number; totalSemestres: number } {
  if (fases.length === 0) return { anoBase: 0, totalSemestres: 0 }
  const anoBase = Math.min(...fases.map((f) => f.ano_inicio))
  const ultimo = Math.max(...fases.map((f) => indiceSemestre(f.ano_fim, f.semestre_fim, anoBase)))
  return { anoBase, totalSemestres: ultimo + 1 }
}

/** Nomes na ordem de horas totais (a cor segue o nome, não a posição no ano). */
export function ordemPorHoras<T extends { horas: number }>(linhas: T[], nome: (l: T) => string): string[] {
  const total = new Map<string, number>()
  for (const l of linhas) total.set(nome(l), (total.get(nome(l)) ?? 0) + l.horas)
  return [...total.entries()]
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
    .map(([p]) => p)
}

export const ordemPlataformas = (linhas: PlataformaAno[]) => ordemPorHoras(linhas, (l) => l.plataforma)

export const OUTROS = 'outros'

export interface FatiaAno {
  ano: number
  nome: string
  horas: number
  participacao: number
}

/**
 * Gêneros de cada ano com os `max` mais ouvidos no total separados e o resto somado em "outros"
 * (gêneros reais do MusicBrainz passam fácil de 30; mais de 6 cores não se distinguem).
 */
export function generosComOutros(linhas: GeneroAno[], max = 6): { ordem: string[]; fatias: FatiaAno[] } {
  const principais = ordemPorHoras(linhas, (l) => l.genero).slice(0, max)
  const fatias: FatiaAno[] = []
  const anos = [...new Set(linhas.map((l) => l.ano))].sort((a, b) => a - b)
  let temOutros = false
  for (const ano of anos) {
    const resto = { ano, nome: OUTROS, horas: 0, participacao: 0 }
    for (const l of linhas.filter((x) => x.ano === ano)) {
      if (principais.includes(l.genero)) {
        fatias.push({ ano, nome: l.genero, horas: l.horas, participacao: l.participacao })
      } else {
        resto.horas += l.horas
        resto.participacao += l.participacao
      }
    }
    if (resto.horas > 0) {
      temOutros = true
      resto.horas = Math.round(resto.horas * 10) / 10
      resto.participacao = Math.round(resto.participacao * 1000) / 1000
      fatias.push(resto)
    }
  }
  return { ordem: temOutros ? [...principais, OUTROS] : principais, fatias }
}

export const SEM_GENERO = 'sem gênero conhecido'

/**
 * Reescala as fatias de cada ano para a parte das horas de música (e não só das horas com gênero)
 * e acrescenta a fatia "sem gênero conhecido", para a cobertura baixa ficar visível na barra.
 */
export function fatiasComCobertura(fatias: FatiaAno[], cobertura: CoberturaGenero[]): FatiaAno[] {
  const porAno = new Map(cobertura.map((c) => [c.ano, c]))
  const saida: FatiaAno[] = []
  const anos = [...new Set([...cobertura.map((c) => c.ano), ...fatias.map((f) => f.ano)])].sort(
    (a, b) => a - b,
  )
  for (const ano of anos) {
    const c = porAno.get(ano)
    const fator = c ? c.cobertura : 1
    for (const f of fatias.filter((x) => x.ano === ano)) {
      saida.push({ ...f, participacao: Math.round(f.participacao * fator * 1000) / 1000 })
    }
    if (c && c.cobertura < 0.995) {
      saida.push({
        ano,
        nome: SEM_GENERO,
        horas: Math.round((c.horas_musica - c.horas_com_genero) * 10) / 10,
        participacao: Math.round((1 - c.cobertura) * 1000) / 1000,
      })
    }
  }
  return saida
}

/** Parte das horas de música com gênero conhecido, somando todos os anos (inclusive os sem gênero). */
export function coberturaTotal(linhas: CoberturaGenero[]): number {
  const total = linhas.reduce((s, l) => s + l.horas_musica, 0)
  const conhecidas = linhas.reduce((s, l) => s + l.horas_com_genero, 0)
  return total > 0 ? Math.min(1, conhecidas / total) : 0
}

/** Artistas que mais e menos pulam, só entre quem tem reproduções suficientes. */
export function extremosPulo(
  linhas: PuloArtista[],
  minimo = 100,
  n = 5,
): { mais: PuloArtista[]; menos: PuloArtista[] } {
  const elegiveis = linhas.filter((l) => l.reproducoes >= minimo)
  const ordenados = [...elegiveis].sort(
    (a, b) => b.taxa_pulo - a.taxa_pulo || a.artista.localeCompare(b.artista),
  )
  const menos = ordenados.slice(-n).reverse()
  const mais = ordenados.slice(0, Math.min(n, Math.max(0, ordenados.length - menos.length)))
  return { mais, menos }
}

/** Variação percentual entre dois valores; null se não houver base. */
export function variacao(atual: number, anterior: number | undefined): number | null {
  if (anterior === undefined || anterior <= 0) return null
  return atual / anterior - 1
}

/** O parágrafo que abre o capítulo de cada ano. */
export function fraseDoAno(analises: Analises, ano: number): string {
  const resumo = analises.resumo_por_ano.find((r) => r.ano === ano)
  if (!resumo) return `Nenhuma escuta registrada em ${ano}.`
  const anterior = analises.resumo_por_ano.find((r) => r.ano === ano - 1)
  const artista = analises.top_artistas_ano.find((r) => r.ano === ano && r.posicao === 1)
  const musica = analises.top_musicas_ano.find((r) => r.ano === ano && r.posicao === 1)

  const partes: string[] = []
  let abertura = `Em ${ano} foram ${fmtHoras(resumo.horas)} de escuta`
  const v = variacao(resumo.horas, anterior?.horas)
  if (v !== null && Math.abs(v) >= 0.05) {
    abertura += `, ${fmtPct(Math.abs(v))} ${v > 0 ? 'a mais' : 'a menos'} que em ${ano - 1}`
  }
  partes.push(`${abertura}.`)
  if (artista) {
    partes.push(
      `${artista.artista} foi quem mais tocou, com ${plural(artista.escutas, 'escuta')}.`,
    )
  }
  if (musica) {
    partes.push(`A música do ano foi “${musica.faixa}”, de ${musica.artista}.`)
  }
  if (resumo.artistas_novos > 0) {
    partes.push(
      `${plural(resumo.artistas_novos, 'artista novo', 'artistas novos')} ${
        resumo.artistas_novos === 1 ? 'apareceu' : 'apareceram'
      } pela primeira vez.`,
    )
  }
  return partes.join(' ')
}

/** Dados do cartão compartilhável de um ano (ou da vida inteira, com `ano = null`). */
export interface DadosCartao {
  titulo: string
  subtitulo: string
  numero: string
  rotuloNumero: string
  destaques: { rotulo: string; valor: string }[]
  lista: { rotulo: string; itens: string[] }
  demonstracao: boolean
}

export function dadosCartao(ret: Retrospectiva, ano: number | null): DadosCartao {
  const a = ret.analises
  const demonstracao = ret.meta.demonstracao
  if (ano === null) {
    const g = a.resumo_geral[0]
    const musica = a.top_musicas_geral[0]
    return {
      titulo: 'A vida inteira',
      subtitulo: fmtIntervaloAnos(g.primeiro_dia, g.ultimo_dia),
      numero: fmtInteiro(Math.round(g.horas)),
      rotuloNumero: 'horas de escuta',
      destaques: [
        { rotulo: 'Escutas', valor: fmtInteiro(g.escutas) },
        { rotulo: 'Artistas', valor: fmtInteiro(g.artistas) },
        { rotulo: 'Música mais tocada', valor: musica ? musica.faixa : '—' },
      ],
      lista: {
        rotulo: 'Artistas da vida',
        itens: a.top_artistas_geral.slice(0, 5).map((r) => r.artista),
      },
      demonstracao,
    }
  }
  const resumo = a.resumo_por_ano.find((r) => r.ano === ano)
  const musica = a.top_musicas_ano.find((r) => r.ano === ano && r.posicao === 1)
  const descoberta = a.descobertas.find((r) => r.ano === ano && r.posicao === 1)
  return {
    titulo: String(ano),
    subtitulo: 'o ano em música',
    numero: fmtInteiro(Math.round(resumo?.horas ?? 0)),
    rotuloNumero: 'horas de escuta',
    destaques: [
      { rotulo: 'Música do ano', valor: musica ? musica.faixa : '—' },
      descoberta
        ? { rotulo: 'Descoberta do ano', valor: descoberta.artista }
        : { rotulo: 'Escutas', valor: fmtInteiro(resumo?.escutas ?? 0) },
      { rotulo: 'Artistas', valor: fmtInteiro(resumo?.artistas ?? 0) },
    ],
    lista: {
      rotulo: 'Mais ouvidos',
      itens: filtrarAno(a.top_artistas_ano, ano)
        .sort((x, y) => x.posicao - y.posicao)
        .slice(0, 5)
        .map((r) => r.artista),
    },
    demonstracao,
  }
}

/** Quebra um texto em linhas que cabem em `largura`, usando a função de medida do canvas. */
export function quebrarLinhas(
  texto: string,
  largura: number,
  medir: (s: string) => number,
  maxLinhas = 2,
): string[] {
  const palavras = texto.split(/\s+/).filter(Boolean)
  const linhas: string[] = []
  let atual = ''
  for (const p of palavras) {
    const tentativa = atual ? `${atual} ${p}` : p
    if (medir(tentativa) <= largura || !atual) {
      atual = tentativa
    } else {
      linhas.push(atual)
      atual = p
    }
  }
  if (atual) linhas.push(atual)
  const cortar = (s: string) => {
    let r = s
    while (r.length > 1 && medir(`${r}…`) > largura) r = r.slice(0, -1).trimEnd()
    return `${r}…`
  }
  // Uma palavra sozinha mais larga que a linha (ex.: título sem espaços) é cortada por caractere.
  const ajustadas = linhas.map((l) => (medir(l) > largura ? cortar(l) : l))
  if (ajustadas.length <= maxLinhas) return ajustadas
  const cortadas = ajustadas.slice(0, maxLinhas)
  const ultima = cortadas[maxLinhas - 1]
  cortadas[maxLinhas - 1] = ultima.endsWith('…') ? ultima : cortar(ultima)
  return cortadas
}


// ---------- você × Wrapped ----------

/** Anos com Wrapped recalculado, em ordem. */
export function anosWrapped(analises: Analises): number[] {
  return [...new Set(analises.wrapped_recalculado.map((r) => r.ano))].sort((a, b) => a - b)
}

/** "11-15" → "15 de novembro"; "01-01" → "1º de janeiro". */
export function fmtDiaMes(mmdd: string): string {
  const [m, d] = mmdd.split('-').map(Number)
  const mes = MESES[m - 1]
  if (!mes || !Number.isFinite(d)) return mmdd
  return `${d === 1 ? '1º' : d} de ${mes}`
}

/** Textos da faixa "Você × Wrapped": falam com quem lê ("o seu") ou, quando o arquivo tem
 * titular, sobre o dono do histórico, para o visitante do site publicado. */
export function textosWrapped(titular: string | null) {
  if (!titular) {
    return {
      titulo: 'Você × Wrapped',
      oSeuWrapped: 'O seu Wrapped',
      doHistorico: 'do seu histórico',
      oHistorico: 'O seu histórico',
      anotadoPor: 'anotado por você',
    }
  }
  return {
    titulo: `${titular} × Wrapped`,
    oSeuWrapped: `O Wrapped de ${titular}`,
    doHistorico: `do histórico de ${titular}`,
    oHistorico: `O histórico de ${titular}`,
    anotadoPor: `anotado por ${titular}`,
  }
}

/** A frase que explica a janela do Wrapped recalculado. */
export function fraseJanela(fim: string): string {
  return `O Spotify não divulga o corte; aqui conta de 1º de janeiro a ${fmtDiaMes(fim)}.`
}

export type SituacaoOficial = 'bateu' | 'subiu' | 'desceu' | 'fora'

export interface LinhaOficial {
  posicao: number
  nome: string
  artista: string | null
  posicaoRecalculada: number | null
  situacao: SituacaoOficial
  /** Quantas posições a entrada andou no recálculo (0 quando bateu ou ficou de fora). */
  passos: number
  rotulo: string
}

export interface LinhaRecalculada {
  posicao: number
  nome: string
  artista: string | null
  escutas: number
  minutos: number
  posicaoOficial: number | null
  /** null quando não há Wrapped oficial deste tipo para comparar. */
  situacao: 'bateu' | 'outra' | 'fora' | null
  rotulo: string | null
}

export interface ComparacaoTipo {
  tipo: TipoWrapped
  oficial: LinhaOficial[]
  recalculado: LinhaRecalculada[]
}

/** Onde a entrada do oficial caiu no recálculo: mesma posição, subiu, desceu ou fora. */
export function situacaoOficial(
  posicaoOficial: number,
  posicaoRecalculada: number | null,
): { situacao: SituacaoOficial; passos: number; rotulo: string } {
  if (posicaoRecalculada === null) {
    return { situacao: 'fora', passos: 0, rotulo: 'fora do seu top 100' }
  }
  const passos = Math.abs(posicaoOficial - posicaoRecalculada)
  if (passos === 0) return { situacao: 'bateu', passos, rotulo: 'mesma posição' }
  const situacao = posicaoRecalculada < posicaoOficial ? 'subiu' : 'desceu'
  return { situacao, passos, rotulo: `${situacao} ${passos} · ${posicaoRecalculada}º aqui` }
}

/** As duas colunas (oficial × recalculado) de um tipo num ano, com quem bate em cada lado. */
export function compararWrapped(
  analises: Analises,
  ano: number,
  tipo: TipoWrapped,
  n = 5,
): ComparacaoTipo {
  const oficiais: ComparacaoWrapped[] = analises.comparacao_wrapped
    .filter((r) => r.ano === ano && r.tipo === tipo)
    .sort((a, b) => a.posicao_oficial - b.posicao_oficial)
  const oficial: LinhaOficial[] = oficiais.map((r) => ({
    posicao: r.posicao_oficial,
    nome: r.nome,
    artista: r.artista,
    posicaoRecalculada: r.posicao_recalculada,
    ...situacaoOficial(r.posicao_oficial, r.posicao_recalculada),
  }))
  const recalculados: WrappedRecalculado[] = analises.wrapped_recalculado
    .filter((r) => r.ano === ano && r.tipo === tipo)
    .sort((a, b) => a.posicao - b.posicao)
    .slice(0, n)
  const recalculado: LinhaRecalculada[] = recalculados.map((r) => {
    const par = oficiais.find((o) => o.posicao_recalculada === r.posicao)
    const base = {
      posicao: r.posicao,
      nome: r.nome,
      artista: r.artista,
      escutas: r.escutas,
      minutos: r.minutos,
      posicaoOficial: par?.posicao_oficial ?? null,
    }
    if (oficiais.length === 0) return { ...base, situacao: null, rotulo: null }
    if (!par) return { ...base, situacao: 'fora', rotulo: 'não está no oficial' }
    if (par.posicao_oficial === r.posicao) return { ...base, situacao: 'bateu', rotulo: 'bate com o oficial' }
    return { ...base, situacao: 'outra', rotulo: `${par.posicao_oficial}º no oficial` }
  })
  return { tipo, oficial, recalculado }
}

const NOMES_TIPO: Record<TipoWrapped, [string, string]> = {
  artista: ['artista', 'artistas'],
  musica: ['música', 'músicas'],
}

/** "3 de 5 artistas batem na mesma posição; 4 de 5 aparecem no top 5 daqui." (null sem oficial) */
export function resumoComparacao(c: ComparacaoTipo, n = 5): string | null {
  const total = c.oficial.length
  if (total === 0) return null
  const nome = NOMES_TIPO[c.tipo][total === 1 ? 0 : 1]
  const bateram = c.oficial.filter((l) => l.situacao === 'bateu').length
  const noTop = c.oficial.filter((l) => l.posicaoRecalculada !== null && l.posicaoRecalculada <= n).length
  return (
    `${bateram} de ${total} ${nome} ${bateram === 1 ? 'bate' : 'batem'} na mesma posição; ` +
    `${noTop} de ${total} ${noTop === 1 ? 'aparece' : 'aparecem'} no top ${n} daqui.`
  )
}

const comSinal = new Intl.NumberFormat('pt-BR', {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
  signDisplay: 'exceptZero',
})
const inteiroComSinal = new Intl.NumberFormat('pt-BR', {
  maximumFractionDigits: 0,
  signDisplay: 'exceptZero',
})

/**
 * Diferença do recalculado para o oficial: "+2,4%" quando o recálculo dá mais minutos.
 * Calculada aqui a partir dos dois totais (null sem recálculo ou sem base).
 */
export function diferencaMinutos(
  oficial: number,
  recalculado: number | null | undefined,
): { minutos: number; fracao: number; pct: string; texto: string } | null {
  if (recalculado == null || !Number.isFinite(recalculado) || !(oficial > 0)) return null
  const minutos = Math.round(recalculado - oficial)
  const fracao = recalculado / oficial - 1
  const pct = `${comSinal.format(Math.round(fracao * 1000) / 10)}%`
  return { minutos, fracao, pct, texto: `${inteiroComSinal.format(minutos)} min` }
}

/** Minutos no estilo do Wrapped: 38512.4 → "38.512 min". */
export const fmtMinutosWrapped = (min: number) => `${fmtInteiro(Math.round(min))} min`

// ---------- playlist das músicas que voltaram ----------

const URI_FAIXA = /^spotify:track:([0-9A-Za-z]{22})$/

/** URIs `spotify:track:ID` → links `https://open.spotify.com/track/ID`, sem nulos, malformados ou repetidos. */
export function linksPlaylist(musicas: Pick<MusicaQueVoltou, 'faixa_uri'>[]): string[] {
  const links: string[] = []
  for (const m of musicas) {
    const id = typeof m.faixa_uri === 'string' ? URI_FAIXA.exec(m.faixa_uri.trim())?.[1] : undefined
    if (!id) continue
    const link = `https://open.spotify.com/track/${id}`
    if (!links.includes(link)) links.push(link)
  }
  return links
}

export const ARQUIVO_PLAYLIST = 'playlist-musicas-que-voltaram.txt'

/** Conteúdo do .txt e da área de transferência: um link por linha. */
export const textoPlaylist = (links: string[]) => (links.length > 0 ? `${links.join('\n')}\n` : '')

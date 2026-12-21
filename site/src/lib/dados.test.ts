import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import {
  anosDoEixo,
  anosWrapped,
  compararWrapped,
  diferencaMinutos,
  fmtDiaMes,
  fraseJanela,
  linksPlaylist,
  resumoComparacao,
  situacaoOficial,
  textoPlaylist,
  dadosCartao,
  extremosPulo,
  fmtData,
  fmtHora,
  fmtHoras,
  fmtIntervaloAnos,
  fmtPct,
  coberturaTotal,
  fatiasComCobertura,
  fraseDoAno,
  generosComOutros,
  limitesFases,
  matrizCalor,
  ordemPlataformas,
  picoCalor,
  plural,
  quebrarLinhas,
  serieMensal,
  validarRetrospectiva,
  variacao,
  textosWrapped,
} from './dados'
import type { Analises, CelulaCalor, Retrospectiva } from './tipos'

const demo = validarRetrospectiva(
  JSON.parse(readFileSync(new URL('../../public/dados/retrospectiva.json', import.meta.url), 'utf-8')),
)

function analisesVazias(): Analises {
  return {
    resumo_geral: [],
    resumo_por_ano: [],
    horas_por_mes: [],
    top_artistas_ano: [],
    top_musicas_ano: [],
    top_artistas_geral: [],
    top_musicas_geral: [],
    mapa_calor: [],
    musicas_que_voltaram: [],
    fases: [],
    taxa_pulo_artista: [],
    primeira_vez_favoritos: [],
    sessoes_por_ano: [],
    maiores_sessoes: [],
    plataformas: [],
    podcasts: [],
    estacoes: [],
    descobertas: [],
    generos_por_ano: [],
    generos_geral: [],
    cobertura_generos: [],
    wrapped_recalculado: [],
    wrapped_minutos: [],
    comparacao_wrapped: [],
    comparacao_wrapped_minutos: [],
  }
}

describe('validarRetrospectiva', () => {
  it('aceita o JSON de demonstração', () => {
    expect(demo.meta.demonstracao).toBe(true)
    expect(demo.analises.resumo_por_ano.length).toBeGreaterThan(5)
  })

  it('recusa objetos sem meta ou análises', () => {
    expect(() => validarRetrospectiva(null)).toThrow(/não é um JSON/)
    expect(() => validarRetrospectiva({ meta: {} })).toThrow(/Faltam as chaves/)
  })

  it('aponta as análises obrigatórias ausentes', () => {
    expect(() => validarRetrospectiva({ meta: {}, analises: { resumo_geral: [] } })).toThrow(
      /resumo_por_ano/,
    )
  })

  it('preenche análises opcionais e meta ausentes', () => {
    const a = analisesVazias() as unknown as Record<string, unknown>
    a.resumo_geral = [
      { horas: 1, escutas: 2, artistas: 1, anos: 1, primeiro_dia: '2020-01-01', ultimo_dia: '2020-12-31' },
    ]
    a.resumo_por_ano = [{ ano: 2020 }]
    delete a.podcasts
    const r = validarRetrospectiva({ meta: {}, analises: a })
    expect(r.analises.podcasts).toEqual([])
    expect(r.meta).toEqual({
      versao: '?',
      gerado_em: '',
      fuso: 'America/Fortaleza',
      demonstracao: false,
      titular: null,
      generos: null,
      wrapped: null,
      wrapped_fim: '11-15',
    })
  })

  it('lê o titular, sem espaços nas pontas, e ignora valores vazios ou que não são texto', () => {
    const a = analisesVazias() as unknown as Record<string, unknown>
    a.resumo_geral = [
      { horas: 1, escutas: 2, artistas: 1, anos: 1, primeiro_dia: '2020-01-01', ultimo_dia: '2020-12-31' },
    ]
    a.resumo_por_ano = [{ ano: 2020 }]
    const ler = (titular: unknown) => validarRetrospectiva({ meta: { titular }, analises: a }).meta.titular
    expect(ler('  Fulana ')).toBe('Fulana')
    expect(ler('   ')).toBeNull()
    expect(ler(42)).toBeNull()
    expect(ler('x'.repeat(100))).toHaveLength(60)
  })

  it('recusa arquivo sem escutas ou sem anos', () => {
    const a = analisesVazias() as unknown as Record<string, unknown>
    expect(() => validarRetrospectiva({ meta: {}, analises: a })).toThrow(/nenhuma escuta/)
    a.resumo_geral = [{ primeiro_dia: '2020-01-01', ultimo_dia: '2020-12-31' }]
    expect(() => validarRetrospectiva({ meta: {}, analises: a })).toThrow(/nenhum ano/)
  })
})

describe('formatação', () => {
  it('horas em h e min', () => {
    expect(fmtHoras(0.75)).toBe('45 min')
    expect(fmtHoras(2)).toBe('2 h')
    expect(fmtHoras(1.5)).toBe('1 h 30 min')
    expect(fmtHoras(1234.4)).toBe('1.234 h')
    expect(fmtHoras(647.6)).toBe('648 h')
  })

  it('datas sem mexer no fuso', () => {
    expect(fmtData('2016-03-01')).toBe('1 de março de 2016')
    expect(fmtData('2024-12-31T23:59:00', true)).toBe('31 de dez de 2024')
    expect(fmtHora('2016-03-01T07:05:00')).toBe('07h05')
  })

  it('plural', () => {
    expect(plural(1, 'escuta')).toBe('1 escuta')
    expect(plural(2000, 'escuta')).toBe('2.000 escutas')
    expect(plural(2, 'artista novo', 'artistas novos')).toBe('2 artistas novos')
  })

  it('variação', () => {
    expect(variacao(150, 100)).toBeCloseTo(0.5)
    expect(variacao(10, undefined)).toBeNull()
    expect(variacao(10, 0)).toBeNull()
  })
})

describe('mapa de calor', () => {
  const celulas: CelulaCalor[] = [
    { ano: null, dia_semana: 1, hora: 8, minutos: 30 },
    { ano: null, dia_semana: 7, hora: 23, minutos: 90 },
    { ano: 2020, dia_semana: 3, hora: 12, minutos: 15 },
  ]

  it('monta a matriz 7×24 da vida inteira', () => {
    const { matriz, maximo, total } = matrizCalor(celulas, null)
    expect(matriz).toHaveLength(7)
    expect(matriz[0]).toHaveLength(24)
    expect(matriz[0][8]).toBe(30)
    expect(matriz[6][23]).toBe(90)
    expect(maximo).toBe(90)
    expect(total).toBe(120)
    expect(picoCalor(matriz)).toEqual({ dia: 6, hora: 23, minutos: 90 })
  })

  it('sem escuta não há pico', () => {
    const { matriz } = matrizCalor(celulas, 1999)
    expect(picoCalor(matriz).dia).toBe(-1)
  })

  it('filtra por ano', () => {
    const { matriz, total } = matrizCalor(celulas, 2020)
    expect(total).toBe(15)
    expect(matriz[2][12]).toBe(15)
  })

  it('a soma de cada ano bate com o total da vida inteira na demonstração', () => {
    const vida = matrizCalor(demo.analises.mapa_calor, null).total
    const anos = demo.analises.resumo_por_ano.reduce(
      (s, r) => s + matrizCalor(demo.analises.mapa_calor, r.ano).total,
      0,
    )
    expect(anos).toBeCloseTo(vida, -1)
  })
})

describe('serieMensal', () => {
  it('preenche meses vazios com zero e atravessa a virada do ano', () => {
    const serie = serieMensal([
      { ano: 2020, mes: 11, horas: 1, horas_musica: 1, horas_podcast: 0 },
      { ano: 2021, mes: 2, horas: 3, horas_musica: 3, horas_podcast: 0 },
    ])
    expect(serie.map((s) => `${s.ano}-${s.mes}:${s.horas}`)).toEqual([
      '2020-11:1',
      '2020-12:0',
      '2021-1:0',
      '2021-2:3',
    ])
  })

  it('lista vazia continua vazia', () => {
    expect(serieMensal([])).toEqual([])
  })
})

describe('fases, plataformas e pulos', () => {
  it('limites das fases em semestres', () => {
    const { anoBase, totalSemestres } = limitesFases(demo.analises.fases)
    expect(anoBase).toBe(2016)
    expect(totalSemestres).toBe(22)
  })

  it('ordem fixa de plataformas por horas totais', () => {
    const ordem = ordemPlataformas([
      { ano: 2020, plataforma: 'Web', horas: 5, participacao: 0.5 },
      { ano: 2020, plataforma: 'Android', horas: 5, participacao: 0.5 },
      { ano: 2021, plataforma: 'Web', horas: 1, participacao: 1 },
    ])
    expect(ordem).toEqual(['Web', 'Android'])
  })

  it('extremos de pulo ignoram artistas com poucas reproduções e não se repetem', () => {
    const linhas = [
      { artista: 'A', reproducoes: 500, pulos: 400, taxa_pulo: 0.8 },
      { artista: 'B', reproducoes: 500, pulos: 50, taxa_pulo: 0.1 },
      { artista: 'C', reproducoes: 10, pulos: 10, taxa_pulo: 1 },
      { artista: 'D', reproducoes: 300, pulos: 90, taxa_pulo: 0.3 },
    ]
    const { mais, menos } = extremosPulo(linhas, 100, 2)
    expect(menos.map((l) => l.artista)).toEqual(['B', 'D'])
    expect(mais.map((l) => l.artista)).toEqual(['A'])
  })
})

describe('textos', () => {
  it('frase do ano cita artista, música e comparação', () => {
    const ano = demo.analises.resumo_por_ano[3].ano
    const frase = fraseDoAno(demo.analises, ano)
    const artista = demo.analises.top_artistas_ano.find((r) => r.ano === ano && r.posicao === 1)
    expect(frase).toContain(`Em ${ano} foram`)
    expect(frase).toContain(artista?.artista ?? '???')
    expect(frase).toMatch(/A música do ano foi “.+”/)
  })

  it('frase de ano sem dados', () => {
    expect(fraseDoAno(analisesVazias(), 1999)).toBe('Nenhuma escuta registrada em 1999.')
  })

  it('cartão do ano e da vida inteira', () => {
    const ano = demo.analises.resumo_por_ano.at(-1)?.ano ?? 0
    const c = dadosCartao(demo, ano)
    expect(c.titulo).toBe(String(ano))
    expect(c.lista.itens).toHaveLength(5)
    expect(c.demonstracao).toBe(true)
    const vida = dadosCartao(demo as Retrospectiva, null)
    expect(vida.titulo).toBe('A vida inteira')
    expect(vida.lista.itens[0]).toBe(demo.analises.top_artistas_geral[0].artista)
  })

  it('quebra linhas com reticências quando passa do limite', () => {
    const medir = (s: string) => s.length
    expect(quebrarLinhas('um dois três', 20, medir)).toEqual(['um dois três'])
    expect(quebrarLinhas('um dois três', 7, medir)).toEqual(['um dois', 'três'])
    const cortado = quebrarLinhas('aaaa bbbb cccc dddd', 4, medir, 2)
    expect(cortado).toEqual(['aaaa', 'bbb…'])
    expect(medir(cortado[1])).toBeLessThanOrEqual(4)
  })

  it('corta por caractere uma palavra sozinha mais larga que a linha', () => {
    const medir = (s: string) => s.length
    const linhas = quebrarLinhas('残酷な天使のテーゼ', 5, medir, 1)
    expect(linhas).toEqual(['残酷な天…'])
    expect(quebrarLinhas('ok supercalifragilístico', 6, medir, 2)).toEqual(['ok', 'super…'])
  })
})

describe('gêneros', () => {
  const linha = (ano: number, genero: string, horas: number, participacao: number, cobertura = 1) => ({
    ano,
    genero,
    horas,
    participacao,
    cobertura,
  })

  it('separa os mais ouvidos e soma o resto em "outros"', () => {
    const { ordem, fatias } = generosComOutros(
      [
        linha(2020, 'mpb', 10, 0.5, 0.8),
        linha(2020, 'rap', 6, 0.3, 0.8),
        linha(2020, 'jazz', 4, 0.2, 0.8),
        linha(2021, 'rap', 9, 0.9),
        linha(2021, 'samba', 1, 0.1),
      ],
      2,
    )
    expect(ordem).toEqual(['rap', 'mpb', 'outros'])
    expect(fatias.filter((f) => f.ano === 2021)).toEqual([
      { ano: 2021, nome: 'rap', horas: 9, participacao: 0.9 },
      { ano: 2021, nome: 'outros', horas: 1, participacao: 0.1 },
    ])
  })

  it('não cria "outros" quando cabem todos', () => {
    const { ordem } = generosComOutros([linha(2020, 'mpb', 1, 1)])
    expect(ordem).toEqual(['mpb'])
  })

  it('cobertura total conta os anos sem nenhum gênero conhecido', () => {
    const c = coberturaTotal([
      { ano: 2015, horas_musica: 1, horas_com_genero: 0, cobertura: 0 },
      { ano: 2016, horas_musica: 2, horas_com_genero: 2, cobertura: 1 },
    ])
    expect(c).toBeCloseTo(2 / 3)
    expect(coberturaTotal([])).toBe(0)
  })

  it('reescala as fatias pela cobertura e mostra a parte sem gênero', () => {
    const fatias = fatiasComCobertura(
      [{ ano: 2016, nome: 'indie', horas: 2, participacao: 1 }],
      [
        { ano: 2015, horas_musica: 3, horas_com_genero: 0, cobertura: 0 },
        { ano: 2016, horas_musica: 10, horas_com_genero: 2, cobertura: 0.2 },
      ],
    )
    expect(fatias).toEqual([
      { ano: 2015, nome: 'sem gênero conhecido', horas: 3, participacao: 1 },
      { ano: 2016, nome: 'indie', horas: 2, participacao: 0.2 },
      { ano: 2016, nome: 'sem gênero conhecido', horas: 8, participacao: 0.8 },
    ])
  })

  it('a demonstração traz gêneros sintéticos com cobertura total', () => {
    expect(demo.meta.generos).toEqual({ fonte: 'sintetico', artistas: 122 })
    expect(demo.analises.generos_geral.length).toBeGreaterThan(5)
    expect(coberturaTotal(demo.analises.cobertura_generos)).toBeCloseTo(1, 2)
  })

  it('arquivos antigos sem gêneros continuam válidos', () => {
    const bruto = JSON.parse(JSON.stringify(demo))
    delete bruto.meta.generos
    delete bruto.analises.generos_por_ano
    const r = validarRetrospectiva(bruto)
    expect(r.meta.generos).toBeNull()
    expect(r.analises.generos_por_ano).toEqual([])
  })
})

describe('revisão: casos de borda', () => {
  it('recusa analises nulas ou resumo com números inválidos, em português', () => {
    expect(() => validarRetrospectiva({ meta: {}, analises: null })).toThrow(/Faltam as chaves/)
    const bruto = JSON.parse(JSON.stringify(demo)) as { analises: { resumo_geral: { horas: unknown }[] } }
    bruto.analises.resumo_geral[0].horas = 'muito'
    expect(() => validarRetrospectiva(bruto)).toThrow(/valores inválidos em: horas/)
  })

  it('eixo das fases com número ímpar de semestres não estoura a grade', () => {
    expect(anosDoEixo(2016, 3)).toEqual([
      { ano: 2016, span: 2 },
      { ano: 2017, span: 1 },
    ])
    const eixo = anosDoEixo(2016, 21)
    expect(eixo.reduce((t, a) => t + a.span, 0)).toBe(21)
    expect(eixo.at(-1)).toEqual({ ano: 2026, span: 1 })
  })

  it('intervalo de um ano só e porcentagem sem base', () => {
    expect(fmtIntervaloAnos('2026-01-02', '2026-11-30')).toBe('2026')
    expect(fmtIntervaloAnos('2016-03-01', '2026-11-30')).toBe('2016–2026')
    expect(fmtPct(null)).toBe('—')
    expect(fmtPct(0.255)).toBe('25,5%')
  })
})

describe('você × Wrapped', () => {
  function analisesWrapped(): Analises {
    const a = analisesVazias()
    const artistas = ['Ana', 'Bia', 'Caio', 'Duda', 'Edu']
    a.wrapped_recalculado = [
      ...artistas.map((nome, i) => ({
        ano: 2024,
        tipo: 'artista' as const,
        posicao: i + 1,
        nome,
        artista: null,
        escutas: 100 - i,
        minutos: 1000 - i * 100,
      })),
      { ano: 2024, tipo: 'musica', posicao: 1, nome: 'Uma', artista: 'Ana', escutas: 50, minutos: 150 },
      { ano: 2023, tipo: 'artista', posicao: 1, nome: 'Ana', artista: null, escutas: 9, minutos: 30 },
      { ano: 2024, tipo: 'artista', posicao: 6, nome: 'Fora', artista: null, escutas: 1, minutos: 1 },
    ]
    // Oficial: Ana 1º (bate), Caio 2º (desceu 1, está em 3º aqui), Bia 3º (subiu 1),
    // Zeca 4º (fora do top 100), Edu 5º (bate).
    a.comparacao_wrapped = [
      { ano: 2024, tipo: 'artista', posicao_oficial: 2, nome: 'Caio', artista: null, posicao_recalculada: 3 },
      { ano: 2024, tipo: 'artista', posicao_oficial: 1, nome: 'Ana', artista: null, posicao_recalculada: 1 },
      { ano: 2024, tipo: 'artista', posicao_oficial: 3, nome: 'Bia', artista: null, posicao_recalculada: 2 },
      { ano: 2024, tipo: 'artista', posicao_oficial: 4, nome: 'Zeca', artista: null, posicao_recalculada: null },
      { ano: 2024, tipo: 'artista', posicao_oficial: 5, nome: 'Edu', artista: null, posicao_recalculada: 5 },
    ]
    return a
  }

  it('anos com Wrapped recalculado, sem repetir', () => {
    expect(anosWrapped(analisesWrapped())).toEqual([2023, 2024])
    expect(anosWrapped(analisesVazias())).toEqual([])
  })

  it('situação de cada entrada do oficial no recálculo', () => {
    expect(situacaoOficial(1, 1)).toEqual({ situacao: 'bateu', passos: 0, rotulo: 'mesma posição' })
    expect(situacaoOficial(3, 1)).toEqual({ situacao: 'subiu', passos: 2, rotulo: 'subiu 2 · 1º aqui' })
    expect(situacaoOficial(2, 7)).toEqual({ situacao: 'desceu', passos: 5, rotulo: 'desceu 5 · 7º aqui' })
    expect(situacaoOficial(4, null)).toEqual({ situacao: 'fora', passos: 0, rotulo: 'fora do seu top 100' })
  })

  it('monta as duas colunas de um ano e marca quem bate', () => {
    const c = compararWrapped(analisesWrapped(), 2024, 'artista')
    expect(c.oficial.map((l) => `${l.posicao} ${l.nome} ${l.situacao}`)).toEqual([
      '1 Ana bateu',
      '2 Caio desceu',
      '3 Bia subiu',
      '4 Zeca fora',
      '5 Edu bateu',
    ])
    expect(c.recalculado).toHaveLength(5)
    expect(c.recalculado.map((l) => l.rotulo)).toEqual([
      'bate com o oficial',
      '3º no oficial',
      '2º no oficial',
      'não está no oficial',
      'bate com o oficial',
    ])
    expect(c.recalculado[3]).toMatchObject({ nome: 'Duda', posicaoOficial: null, situacao: 'fora' })
  })

  it('sem oficial, o recalculado vem sem marcação', () => {
    const c = compararWrapped(analisesWrapped(), 2024, 'musica')
    expect(c.oficial).toEqual([])
    expect(c.recalculado).toEqual([
      {
        posicao: 1,
        nome: 'Uma',
        artista: 'Ana',
        escutas: 50,
        minutos: 150,
        posicaoOficial: null,
        situacao: null,
        rotulo: null,
      },
    ])
    expect(resumoComparacao(c)).toBeNull()
  })

  it('resumo do ano', () => {
    const c = compararWrapped(analisesWrapped(), 2024, 'artista')
    expect(resumoComparacao(c)).toBe(
      '2 de 5 artistas batem na mesma posição; 4 de 5 aparecem no top 5 daqui.',
    )
    const uma = { tipo: 'musica' as const, recalculado: [], oficial: [c.oficial[0]] }
    expect(resumoComparacao(uma)).toBe('1 de 1 música bate na mesma posição; 1 de 1 aparece no top 5 daqui.')
  })

  it('diferença de minutos com sinal, em pt-BR', () => {
    expect(diferencaMinutos(10000, 10240)).toMatchObject({ pct: '+2,4%', texto: '+240 min', minutos: 240 })
    expect(diferencaMinutos(10000, 9000)?.pct).toBe('-10,0%')
    expect(diferencaMinutos(50000, 48765)?.texto).toBe('-1.235 min')
    expect(diferencaMinutos(10000, 10000)?.pct).toBe('0,0%')
    expect(diferencaMinutos(10000, null)).toBeNull()
    expect(diferencaMinutos(0, 10)).toBeNull()
  })

  it('frase da janela', () => {
    expect(fmtDiaMes('11-15')).toBe('15 de novembro')
    expect(fmtDiaMes('12-01')).toBe('1º de dezembro')
    expect(fraseJanela('11-15')).toBe(
      'O Spotify não divulga o corte; aqui conta de 1º de janeiro a 15 de novembro.',
    )
  })

  it('arquivo antigo sem as chaves do Wrapped continua válido', () => {
    const bruto = JSON.parse(JSON.stringify(demo))
    delete bruto.meta.wrapped
    delete bruto.meta.wrapped_fim
    delete bruto.analises.wrapped_recalculado
    delete bruto.analises.comparacao_wrapped
    for (const m of bruto.analises.musicas_que_voltaram) delete m.faixa_uri
    const r = validarRetrospectiva(bruto)
    expect(r.meta.wrapped).toBeNull()
    expect(r.meta.wrapped_fim).toBe('11-15')
    expect(r.analises.wrapped_recalculado).toEqual([])
    expect(r.analises.comparacao_wrapped).toEqual([])
    expect(r.analises.musicas_que_voltaram.every((m) => m.faixa_uri === null)).toBe(true)
    expect(anosWrapped(r.analises)).toEqual([])
    expect(linksPlaylist(r.analises.musicas_que_voltaram)).toEqual([])
  })

  it('lê a meta do Wrapped e descarta linhas sem tipo válido', () => {
    const bruto = JSON.parse(JSON.stringify(demo))
    bruto.meta.wrapped = { fonte: 'sintetico', anos: [2024, 'x'], fim_janela: '11-30' }
    bruto.meta.wrapped_fim = '11-30'
    bruto.analises.wrapped_recalculado = [
      { ano: 2024, tipo: 'album', posicao: 1, nome: 'X', artista: null, escutas: 1, minutos: 1 },
      { ano: 2024, tipo: 'artista', posicao: 1, nome: 'Y', artista: null, escutas: 1, minutos: 1 },
    ]
    bruto.analises.comparacao_wrapped = [
      { ano: 2024, tipo: 'artista', posicao_oficial: 1, nome: 'Y', artista: null },
    ]
    const r = validarRetrospectiva(bruto)
    expect(r.meta.wrapped).toEqual({ fonte: 'sintetico', anos: [2024], fim_janela: '11-30' })
    expect(r.meta.wrapped_fim).toBe('11-30')
    expect(r.analises.wrapped_recalculado.map((l) => l.nome)).toEqual(['Y'])
    expect(r.analises.comparacao_wrapped[0].posicao_recalculada).toBeNull()
  })
})

describe('playlist das músicas que voltaram', () => {
  it('converte URIs em links, ignora nulos e malformados e não repete', () => {
    const links = linksPlaylist([
      { faixa_uri: 'spotify:track:4uLU6hMCjMI75M1A2tKUQC' },
      { faixa_uri: null },
      { faixa_uri: 'spotify:episode:4uLU6hMCjMI75M1A2tKUQC' },
      { faixa_uri: 'spotify:track:curto' },
      { faixa_uri: 'spotify:track:4uLU6hMCjMI75M1A2tKUQC' },
      { faixa_uri: ' spotify:track:7ouMYWpwJ422jRcDASZB7P ' },
    ])
    expect(links).toEqual([
      'https://open.spotify.com/track/4uLU6hMCjMI75M1A2tKUQC',
      'https://open.spotify.com/track/7ouMYWpwJ422jRcDASZB7P',
    ])
    expect(textoPlaylist(links)).toBe(`${links[0]}\n${links[1]}\n`)
    expect(textoPlaylist([])).toBe('')
  })
})

describe('textosWrapped', () => {
  it('fala com quem lê quando não há titular', () => {
    expect(textosWrapped(null)).toEqual({
      titulo: 'Você × Wrapped',
      oSeuWrapped: 'O seu Wrapped',
      doHistorico: 'do seu histórico',
      oHistorico: 'O seu histórico',
      anotadoPor: 'anotado por você',
    })
  })

  it('fala do dono quando há titular', () => {
    const t = textosWrapped('Fulana')
    expect(t.titulo).toBe('Fulana × Wrapped')
    expect(t.oSeuWrapped).toBe('O Wrapped de Fulana')
    expect(t.doHistorico).toBe('do histórico de Fulana')
    expect(t.oHistorico).toBe('O histórico de Fulana')
    expect(t.anotadoPor).toBe('anotado por Fulana')
  })
})

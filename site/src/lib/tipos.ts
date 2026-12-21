// Formato do JSON exportado por `retrospectiva gerar` (ver src/retrospectiva/cli.py).

export interface Meta {
  versao: string
  gerado_em: string
  fuso: string
  demonstracao: boolean
  /** Dono do histórico, mostrado como "retrospectiva de ..." (null quando não informado). */
  titular: string | null
  /** De onde vieram os gêneros (null quando o arquivo foi gerado sem cache de gêneros). */
  generos: { fonte: string; artistas: number } | null
  /** Wrapped oficial informado em `data/wrapped.toml` (null quando não há nenhum). */
  wrapped: MetaWrapped | null
  /** Último dia ('MM-DD') da janela do Wrapped recalculado; '11-15' em arquivos antigos. */
  wrapped_fim: string
}

export interface MetaWrapped {
  /** 'arquivo' (o usuário anotou o oficial) ou 'sintetico' (inventado na demonstração). */
  fonte: string
  anos: number[]
  fim_janela: string
}

export interface ResumoGeral {
  horas: number
  horas_musica: number
  horas_podcast: number
  escutas: number
  artistas: number
  faixas: number
  podcasts: number
  dias_com_escuta: number
  primeiro_dia: string
  ultimo_dia: string
  anos: number
}

export interface ResumoAno {
  ano: number
  horas: number
  horas_musica: number
  horas_podcast: number
  escutas: number
  artistas: number
  faixas: number
  dias_com_escuta: number
  minutos_por_dia_ativo: number
  taxa_pulo: number
  taxa_aleatorio: number
  artistas_novos: number
}

export interface HorasMes {
  ano: number
  mes: number
  horas: number
  horas_musica: number
  horas_podcast: number
}

export interface TopArtistaAno {
  ano: number
  posicao: number
  artista: string
  escutas: number
  horas: number
}

export interface TopMusicaAno {
  ano: number
  posicao: number
  faixa: string
  artista: string
  escutas: number
  horas: number
}

export interface TopArtistaGeral {
  posicao: number
  artista: string
  escutas: number
  horas: number
  faixas_diferentes: number
  primeiro_ano: number
  ultimo_ano: number
}

export interface TopMusicaGeral {
  posicao: number
  faixa: string
  artista: string
  escutas: number
  horas: number
  primeira_vez: string
  ultima_vez: string
}

export interface CelulaCalor {
  ano: number | null
  dia_semana: number
  hora: number
  minutos: number
}

export interface MusicaQueVoltou {
  faixa: string
  artista: string
  sumiu_em: string
  voltou_em: string
  dias_sumida: number
  anos_sumida: number
  escutas_antes: number
  escutas_depois: number
  /** URI da faixa no Spotify (`spotify:track:<id>`); null em arquivos antigos ou sem URI. */
  faixa_uri: string | null
}

export interface Fase {
  artista: string
  ano_inicio: number
  semestre_inicio: number
  ano_fim: number
  semestre_fim: number
  semestres: number
  horas: number
  participacao: number
}

export interface PuloArtista {
  artista: string
  reproducoes: number
  pulos: number
  taxa_pulo: number
}

export interface PrimeiraVez {
  artista: string
  primeira_escuta: string
  primeira_faixa: string
  ano_pico: number
  horas: number
}

export interface SessoesAno {
  ano: number
  sessoes: number
  duracao_media_min: number
  duracao_mediana_min: number
  maior_sessao_min: number
  reproducoes_por_sessao: number
}

export interface MaiorSessao {
  inicio: string
  fim: string
  horas: number
  reproducoes: number
  artista_principal: string
}

export interface PlataformaAno {
  ano: number
  plataforma: string
  horas: number
  participacao: number
}

export interface Podcast {
  podcast: string
  horas: number
  episodios: number
  primeira_vez: string
  ultima_vez: string
}

export interface ArtistaEstacao {
  estacao: string
  posicao: number
  artista: string
  horas: number
  participacao: number
}

export interface Descoberta {
  ano: number
  posicao: number
  artista: string
  primeira_escuta: string
  horas_no_ano: number
  escutas_no_ano: number
}

export interface GeneroAno {
  ano: number
  genero: string
  horas: number
  /** Parte das horas do ano com gênero conhecido. */
  participacao: number
  /** Parte das horas de música do ano cujo artista tem gênero conhecido. */
  cobertura: number
}

export interface GeneroGeral {
  posicao: number
  genero: string
  horas: number
  participacao: number
  artistas: number
  artista_principal: string
  primeiro_ano: number
  ultimo_ano: number
}

export interface CoberturaGenero {
  ano: number
  horas_musica: number
  horas_com_genero: number
  cobertura: number
}

export type TipoWrapped = 'artista' | 'musica'

/** Top 5 do ano refeito com o histórico, só dentro da janela do Wrapped. */
export interface WrappedRecalculado {
  ano: number
  tipo: TipoWrapped
  posicao: number
  /** Nome do artista (tipo 'artista') ou da música (tipo 'musica'). */
  nome: string
  artista: string | null
  escutas: number
  minutos: number
}

export interface WrappedMinutos {
  ano: number
  inicio: string
  fim: string
  minutos: number
  minutos_musica: number
  minutos_podcast: number
  /** Os dados não cobrem a janela inteira. */
  parcial: boolean
}

/** Uma entrada do Wrapped oficial e onde ela caiu no ranking recalculado. */
export interface ComparacaoWrapped {
  ano: number
  tipo: TipoWrapped
  posicao_oficial: number
  nome: string
  artista: string | null
  /** null = fora do top 100 recalculado (ou não encontrada). */
  posicao_recalculada: number | null
}

export interface ComparacaoWrappedMinutos {
  ano: number
  minutos_oficial: number
  minutos_recalculado: number | null
  diferenca: number | null
  diferenca_pct: number | null
}

export interface Analises {
  resumo_geral: ResumoGeral[]
  resumo_por_ano: ResumoAno[]
  horas_por_mes: HorasMes[]
  top_artistas_ano: TopArtistaAno[]
  top_musicas_ano: TopMusicaAno[]
  top_artistas_geral: TopArtistaGeral[]
  top_musicas_geral: TopMusicaGeral[]
  mapa_calor: CelulaCalor[]
  musicas_que_voltaram: MusicaQueVoltou[]
  fases: Fase[]
  taxa_pulo_artista: PuloArtista[]
  primeira_vez_favoritos: PrimeiraVez[]
  sessoes_por_ano: SessoesAno[]
  maiores_sessoes: MaiorSessao[]
  plataformas: PlataformaAno[]
  podcasts: Podcast[]
  estacoes: ArtistaEstacao[]
  descobertas: Descoberta[]
  generos_por_ano: GeneroAno[]
  generos_geral: GeneroGeral[]
  cobertura_generos: CoberturaGenero[]
  wrapped_recalculado: WrappedRecalculado[]
  wrapped_minutos: WrappedMinutos[]
  comparacao_wrapped: ComparacaoWrapped[]
  comparacao_wrapped_minutos: ComparacaoWrappedMinutos[]
}

export interface Retrospectiva {
  meta: Meta
  analises: Analises
}

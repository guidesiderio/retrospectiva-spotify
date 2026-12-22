import { readFileSync } from 'node:fs'
import path from 'node:path'
import { expect, type Page } from '@playwright/test'

/** Caminho do JSON de demonstração que o site carrega por padrão. */
export const CAMINHO_DEMO = path.join(import.meta.dirname, '..', 'public', 'dados', 'retrospectiva.json')

/** Lê o JSON de demonstração como objeto, para os testes montarem variações dele. */
export function lerDemo(): { meta: Record<string, unknown> } & Record<string, unknown> {
  return JSON.parse(readFileSync(CAMINHO_DEMO, 'utf-8'))
}

/** Hosts externos (fontes do Google) cuja falha de rede não é erro do site. */
const HOSTS_EXTERNOS = ['fonts.googleapis.com', 'fonts.gstatic.com']

/**
 * Junta os erros do console e as exceções não tratadas da página.
 * Devolve a lista, que vai sendo preenchida enquanto o teste roda.
 */
export function vigiarErros(page: Page): string[] {
  const erros: string[] = []
  page.on('console', (msg) => {
    if (msg.type() !== 'error') return
    const origem = msg.location().url
    if (HOSTS_EXTERNOS.some((h) => origem.includes(h))) return
    erros.push(`console: ${msg.text()}${origem ? ` (${origem})` : ''}`)
  })
  page.on('pageerror', (e) => erros.push(`exceção: ${e.message}`))
  return erros
}

/** Abre a página inicial e espera o encarte terminar de carregar (a capa aparecer). */
export async function abrirSite(page: Page) {
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1, name: /horas de escuta/ })).toBeVisible()
}

/** Números das faixas na ordem em que aparecem ("Faixa 2: Ano a ano" → 2). */
export async function numerosDasFaixas(page: Page): Promise<number[]> {
  const titulos = await page.getByRole('heading', { level: 2, name: /^Faixa \d+: / }).allTextContents()
  return titulos.map((t) => Number(/^Faixa (\d+)/.exec(t)?.[1]))
}

/** Seção de uma faixa pelo título, sem depender do número dela ("Faixa 2: Ano a ano"). */
export function faixa(page: Page, titulo: string) {
  return page.getByRole('region', { name: new RegExp(`${titulo}$`) })
}

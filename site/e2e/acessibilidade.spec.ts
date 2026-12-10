import AxeBuilder from '@axe-core/playwright'
import { expect, test } from '@playwright/test'
import { abrirSite } from './apoio.ts'

const TAGS_WCAG = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']
const IMPACTOS_GRAVES = new Set(['serious', 'critical'])

type Violacao = Awaited<ReturnType<AxeBuilder['analyze']>>['violations'][number]

/** Uma linha por regra e um item por elemento, para ler a falha direto no terminal. */
function descrever(violacoes: Violacao[]): string {
  return violacoes
    .map((v) => {
      const nos = v.nodes
        .slice(0, 8)
        .map((n) => `    - ${n.target.join(' ')}\n      ${(n.failureSummary ?? '').replace(/\n/g, '\n      ')}`)
        .join('\n')
      const resto = v.nodes.length > 8 ? `\n    (+${v.nodes.length - 8} elementos)` : ''
      return `[${v.impact}] ${v.id}: ${v.help}\n  ${v.helpUrl}\n${nos}${resto}`
    })
    .join('\n\n')
}

for (const [tema, valor, esquema] of [
  ['claro', 'light', 'light'],
  ['escuro', 'dark', 'dark'],
] as const) {
  test(`sem violações graves de acessibilidade (WCAG 2.1 AA) no tema ${tema}`, async ({ page }, testInfo) => {
    // Movimento reduzido: as animações de entrada não deixam texto semitransparente na hora da análise.
    await page.emulateMedia({ colorScheme: esquema, reducedMotion: 'reduce' })
    await page.addInitScript((t) => {
      try {
        localStorage.setItem('tema', t)
      } catch {
        // sem armazenamento, vale o esquema emulado
      }
    }, tema)
    await abrirSite(page)
    await expect(page.locator('html')).toHaveAttribute('data-theme', valor)
    await page.getByRole('contentinfo').scrollIntoViewIfNeeded()
    await page.evaluate(() => window.scrollTo({ top: 0 }))

    const resultado = await new AxeBuilder({ page }).withTags(TAGS_WCAG).analyze()
    await testInfo.attach(`axe-${tema}.json`, {
      body: JSON.stringify(resultado.violations, null, 2),
      contentType: 'application/json',
    })

    const graves = resultado.violations.filter((v) => IMPACTOS_GRAVES.has(v.impact ?? ''))
    const leves = resultado.violations.filter((v) => !IMPACTOS_GRAVES.has(v.impact ?? ''))
    if (leves.length > 0) console.log(`Avisos (impacto menor) no tema ${tema}:\n${descrever(leves)}`)
    expect(graves, `Violações graves no tema ${tema}:\n\n${descrever(graves)}`).toEqual([])
  })
}

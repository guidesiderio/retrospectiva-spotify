import { defineConfig, devices } from '@playwright/test'

// Porta própria (não a 4173 padrão do preview) para não reaproveitar o servidor de outro projeto.
const PORTA = 4791
const URL_BASE = `http://localhost:${PORTA}`
const NO_CI = Boolean(process.env.CI)

/**
 * Testes de ponta a ponta do site (pasta e2e/). O Playwright gera o build de produção e
 * serve com `vite preview`, que é o mais próximo do que vai para a Vercel.
 */
export default defineConfig({
  testDir: './e2e',
  fullyParallel: true,
  forbidOnly: NO_CI,
  retries: NO_CI ? 2 : 0,
  workers: NO_CI ? 1 : undefined,
  globalTimeout: 15 * 60 * 1000,
  reporter: NO_CI ? [['github'], ['html', { open: 'never' }]] : [['list']],
  use: {
    baseURL: URL_BASE,
    locale: 'pt-BR',
    timezoneId: 'America/Fortaleza',
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  webServer: {
    // --bypass-lock: o Vite 8 recusa um segundo `preview` do mesmo projeto; um preview aberto à mão
    // (em outra porta) não deve derrubar os testes.
    command: `npm run build && npm run preview -- --port ${PORTA} --strictPort --bypass-lock`,
    url: URL_BASE,
    reuseExistingServer: !NO_CI,
    timeout: 180 * 1000,
    stdout: 'ignore',
    stderr: 'pipe',
  },
})

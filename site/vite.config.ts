import react from '@vitejs/plugin-react'
import { configDefaults, defineConfig } from 'vitest/config'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  test: {
    // Os testes de ponta a ponta (e2e/) rodam no Playwright, não no Vitest.
    exclude: [...configDefaults.exclude, 'e2e/**'],
  },
})

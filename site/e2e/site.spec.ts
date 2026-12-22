import { expect, test } from '@playwright/test'
import { abrirSite, faixa, lerDemo, numerosDasFaixas, vigiarErros } from './apoio.ts'

/** Títulos de faixas que precisam existir (a ordem e a quantidade podem mudar). */
const FAIXAS_PRINCIPAIS = [
  'O tamanho de cada ano',
  'Ano a ano',
  'Quando você ouve',
  'As fases',
  'Os da vida inteira',
  'Músicas que voltaram',
  'Cartões para compartilhar',
]

test.describe('Demonstração', () => {
  test('a página carrega com capa, aviso de demonstração e faixas principais, sem erros no console', async ({
    page,
  }) => {
    const erros = vigiarErros(page)
    await abrirSite(page)

    await expect(page).toHaveTitle(/Retrospectiva/)
    await expect(page.getByRole('note').getByText('DEMONSTRAÇÃO', { exact: true })).toBeVisible()
    for (const titulo of FAIXAS_PRINCIPAIS) {
      await expect(
        page.getByRole('heading', { level: 2, name: new RegExp(`${titulo}$`) }),
        `faixa "${titulo}"`,
      ).toBeVisible()
    }
    await expect(page.getByRole('heading', { level: 2, name: 'Toque o seu disco' })).toBeVisible()

    // Desce até o fim para montar tudo que depende de rolagem antes de checar o console.
    await page.getByRole('contentinfo').scrollIntoViewIfNeeded()
    expect(erros, erros.join('\n')).toEqual([])
  })

  test('escolher um ano na linha do tempo atualiza a faixa Ano a ano', async ({ page }) => {
    await abrirSite(page)
    const anoAAno = faixa(page, 'Ano a ano')
    const seletor = anoAAno.getByRole('group', { name: 'Escolha o ano' })
    const botoes = seletor.getByRole('button')
    expect(await botoes.count()).toBeGreaterThan(1)

    // Por padrão o último ano vem escolhido; o teste troca para o primeiro.
    const ultimo = (await botoes.last().textContent())!.trim()
    const primeiro = (await botoes.first().textContent())!.trim()
    await expect(seletor.getByRole('button', { name: ultimo })).toHaveAttribute('aria-pressed', 'true')
    await expect(anoAAno.getByText(`Mostrando ${ultimo}.`)).toBeAttached()
    const artistasAntes = await anoAAno.locator('ol').first().innerText()

    await faixa(page, 'O tamanho de cada ano')
      .getByRole('button', { name: `Ver o ano de ${primeiro}` })
      .click()

    await expect(seletor.getByRole('button', { name: primeiro })).toHaveAttribute('aria-pressed', 'true')
    await expect(seletor.getByRole('button', { name: ultimo })).toHaveAttribute('aria-pressed', 'false')
    await expect(anoAAno.getByText(`Mostrando ${primeiro}.`)).toBeAttached()
    await expect(anoAAno.locator('ol').first()).not.toHaveText(artistasAntes)

    // O seletor da própria faixa também troca o ano.
    await seletor.getByRole('button', { name: ultimo }).click()
    await expect(anoAAno.getByText(`Mostrando ${ultimo}.`)).toBeAttached()
  })

  test('o botão de tema alterna claro e escuro e a escolha sobrevive ao recarregar', async ({ page }) => {
    await abrirSite(page)
    const raiz = page.locator('html')
    const botao = page.getByRole('button', { name: /^Tema: / })

    await expect(botao).toHaveAccessibleName(/Tema: auto/)
    await expect(raiz).not.toHaveAttribute('data-theme')

    await botao.click()
    await expect(raiz).toHaveAttribute('data-theme', 'light')
    await expect(botao).toHaveAccessibleName(/Tema: claro/)

    await botao.click()
    await expect(raiz).toHaveAttribute('data-theme', 'dark')
    await expect(botao).toHaveAccessibleName(/Tema: escuro/)

    await page.reload()
    await expect(page.getByRole('heading', { level: 1, name: /horas de escuta/ })).toBeVisible()
    await expect(raiz).toHaveAttribute('data-theme', 'dark')
    await expect(botao).toHaveAccessibleName(/Tema: escuro/)

    // Volta ao automático: o atributo some e a escolha deixa de ser salva.
    await botao.click()
    await expect(raiz).not.toHaveAttribute('data-theme')
    await page.reload()
    await expect(botao).toHaveAccessibleName(/Tema: auto/)
    await expect(raiz).not.toHaveAttribute('data-theme')
  })
})

test.describe('Gêneros', () => {
  const sequencia = (n: number) => Array.from({ length: n }, (_, i) => i + 1)

  test('com gêneros, a faixa aparece e a numeração vai de 1 a 15', async ({ page }) => {
    await abrirSite(page)
    await expect(page.getByRole('heading', { level: 2, name: 'Faixa 6: Os gêneros' })).toBeVisible()
    expect(await numerosDasFaixas(page)).toEqual(sequencia(15))
  })

  test('sem gêneros, a faixa some sem deixar menção nem buraco na numeração', async ({ page }) => {
    const erros = vigiarErros(page)
    const dados = lerDemo()
    dados.meta.generos = null
    Object.assign(dados.analises as object, {
      generos_por_ano: [],
      generos_geral: [],
      cobertura_generos: [],
    })
    await page.route('**/dados/retrospectiva.json', (rota) => rota.fulfill({ json: dados }))
    await abrirSite(page)

    await expect(page.locator('#generos')).toHaveCount(0)
    await expect(page.locator('body')).not.toContainText(/gênero/i)
    expect(await numerosDasFaixas(page)).toEqual(sequencia(14))
    expect(erros, erros.join('\n')).toEqual([])
  })
})

test.describe('Meus dados', () => {
  test('abrir um JSON próprio tira o aviso de demonstração', async ({ page }) => {
    const erros = vigiarErros(page)
    await abrirSite(page)
    await expect(page.getByText('DEMONSTRAÇÃO', { exact: true })).toBeVisible()

    const dados = lerDemo()
    dados.meta.demonstracao = false
    const seletorDeArquivo = page.waitForEvent('filechooser')
    await page.getByRole('button', { name: 'Abrir meu JSON' }).click()
    await (await seletorDeArquivo).setFiles({
      name: 'retrospectiva.json',
      mimeType: 'application/json',
      buffer: Buffer.from(JSON.stringify(dados)),
    })

    await expect(page.getByText('DEMONSTRAÇÃO', { exact: true })).toHaveCount(0)
    await expect(page.getByRole('heading', { level: 1, name: /horas de escuta/ })).toBeFocused()
    await expect(page.getByText('histórico estendido', { exact: true })).toBeVisible()
    await expect(page.getByRole('alert')).toHaveCount(0)
    expect(erros, erros.join('\n')).toEqual([])
  })

  test('um JSON inválido mostra erro e a página continua de pé', async ({ page }) => {
    await abrirSite(page)
    const botao = page.getByRole('button', { name: 'Abrir meu JSON' })

    let seletorDeArquivo = page.waitForEvent('filechooser')
    await botao.click()
    await (await seletorDeArquivo).setFiles({
      name: 'quebrado.json',
      mimeType: 'application/json',
      buffer: Buffer.from('{"meta": {"versao": '),
    })
    await expect(page.getByRole('alert')).toHaveText('O arquivo não é um JSON válido.')

    // JSON bem formado, mas sem o formato da retrospectiva: também vira mensagem.
    seletorDeArquivo = page.waitForEvent('filechooser')
    await botao.click()
    await (await seletorDeArquivo).setFiles({
      name: 'outro.json',
      mimeType: 'application/json',
      buffer: Buffer.from('{"qualquer": "coisa"}'),
    })
    await expect(page.getByRole('alert')).toBeVisible()
    await expect(page.getByRole('alert')).not.toHaveText('O arquivo não é um JSON válido.')

    // O encarte de demonstração segue inteiro.
    await expect(page.getByRole('heading', { level: 1, name: /horas de escuta/ })).toBeVisible()
    await expect(page.getByText('DEMONSTRAÇÃO', { exact: true })).toBeVisible()
    await expect(page.getByRole('heading', { level: 2, name: /Ano a ano$/ })).toBeVisible()
  })
})

test.describe('Celular', () => {
  test.use({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true })

  test('a página não rola para o lado em 390×844', async ({ page }) => {
    await abrirSite(page)
    await page.getByRole('contentinfo').scrollIntoViewIfNeeded()
    const { largura, visivel } = await page.evaluate(() => ({
      largura: document.documentElement.scrollWidth,
      visivel: document.documentElement.clientWidth,
    }))
    expect(largura, `scrollWidth ${largura} > clientWidth ${visivel}`).toBeLessThanOrEqual(visivel)
  })
})

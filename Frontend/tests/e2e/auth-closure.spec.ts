import { test, expect, type Page } from '@playwright/test'

const password = 'ArenaHub-Test-Only-2026'
const stamp = `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`

async function register(page: Page, label = 'Closure') {
  const nickname = `${label.toLowerCase()}_${stamp}`
  await page.goto('/login')
  await page.getByRole('button', { name: 'Cadastrar', exact: true }).click()
  const nick = page.locator('input[placeholder="Seu nick nos jogos"]')
  await nick.nth(0).fill(`Atleta ${label}`)
  await nick.nth(1).fill(nickname)
  await page.locator('input[type="email"]').fill(`${nickname}@e2e.example.com`)
  await page.locator('input[type="password"]').fill(password)
  await page.getByRole('button', { name: 'Concluir Registo' }).click()
  await expect(page).toHaveURL(/\/atleta/)
  return { nickname, email: `${nickname}@e2e.example.com` }
}

async function login(page: Page, email: string) {
  await page.goto('/login')
  await page.locator('input[type="email"]').fill(email)
  await page.locator('input[type="password"]').fill(password)
  await page.getByRole('button', { name: 'Entrar na Arena' }).click()
  await expect(page).toHaveURL(/\/atleta/)
}

test('AUTH-03 login de atleta por conta criada', async ({ page }) => {
  const user = await register(page, 'Login')
  await page.getByTestId('header-logout').click()
  await expect(page).toHaveURL(/\/login/)
  await login(page, user.email)
  await page.goto('/atleta/equipes')
  await expect(page.getByRole('heading', { name: 'Minhas equipes' })).toBeVisible()
})

test('AUTH-09 acesso direto autenticado carrega rota protegida do atleta', async ({ page }) => {
  await register(page, 'Direct')
  await page.goto('/atleta/equipes')
  await expect(page.getByRole('heading', { name: 'Minhas equipes' })).toBeVisible()
  await expect(page).toHaveURL(/\/atleta\/equipes/)
})

test('AUTH-10 sessão ausente redireciona das rotas protegidas e não revela dados', async ({ page }) => {
  await page.goto('/atleta/equipes')
  await expect(page).toHaveURL(/\/login/)
  await expect(page.getByRole('heading', { name: 'Minhas equipes' })).toHaveCount(0)
  await page.goto('/admin')
  await expect(page).toHaveURL(/\/admin\/login/)
  await expect(page.getByRole('heading', { name: 'ArenaHub Dashboard' })).toHaveCount(0)
})

test('AUTH-12 token expirado recebe 401, avisa, redireciona sem loop e permite novo login', async ({ page }) => {
  const user = await register(page, 'Expired')
  const frames: string[] = []
  page.on('framenavigated', (frame) => { if (frame === page.mainFrame()) frames.push(new URL(frame.url()).pathname) })
  const expired = process.env.E2E_EXPIRED_TOKEN
  expect(expired, 'test runner must provide an expired JWT signed by the disposable API').toBeTruthy()
  await page.evaluate((token) => {
    const key = 'arenahub:session'
    const session = JSON.parse(localStorage.getItem(key) || '{}')
    localStorage.setItem(key, JSON.stringify({ ...session, token }))
  }, expired)
  const unauthorized = page.waitForResponse((response) =>
    new URL(response.url()).pathname.endsWith('/api/me/teams') && response.status() === 401,
  )
  await page.goto('/atleta/equipes')
  const response = await unauthorized
  expect(response.status()).toBe(401)
  await expect(page).toHaveURL(/\/login/)
  await expect(page.locator('p[role="status"]')).toContainText('sessão não é mais válida')
  expect(await page.evaluate(() => localStorage.getItem('arenahub:session'))).toBeNull()
  expect(frames.filter((path) => path === '/login').length).toBeLessThanOrEqual(2)
  await login(page, user.email)
  await page.goto('/atleta/equipes')
  await expect(page.getByRole('heading', { name: 'Minhas equipes' })).toBeVisible()
})

test('401 atrasado de token antigo preserva a sessão do login mais recente', async ({ page }) => {
  await register(page, 'OldRequest')
  const oldToken = await page.evaluate(() => JSON.parse(localStorage.getItem('arenahub:session') || '{}').token as string)
  let releaseOldResponse!: () => void
  let signalOldRequest!: () => void
  const oldRequestStarted = new Promise<void>((resolve) => { signalOldRequest = resolve })
  const holdOldResponse = new Promise<void>((resolve) => { releaseOldResponse = resolve })

  await page.route('**/api/me/teams', async (route) => {
    if (route.request().headers().authorization === `Bearer ${oldToken}`) {
      signalOldRequest()
      await holdOldResponse
      await route.fulfill({ status: 401, contentType: 'application/json', body: JSON.stringify({ detail: 'Token antigo recusado.' }) })
      return
    }
    await route.continue()
  })

  await page.goto('/atleta/equipes')
  await oldRequestStarted
  await page.goto('/login')
  await register(page, 'NewSession')
  const newToken = await page.evaluate(() => JSON.parse(localStorage.getItem('arenahub:session') || '{}').token as string)
  expect(newToken).toBeTruthy()
  expect(newToken).not.toBe(oldToken)

  const newSessionRequest = page.waitForResponse((response) =>
    new URL(response.url()).pathname.endsWith('/api/me/teams') && response.request().headers()['authorization'] === `Bearer ${newToken}` && response.status() === 200,
  )
  await page.goto('/atleta/equipes')
  await newSessionRequest
  releaseOldResponse()
  await expect.poll(async () => page.evaluate(() => JSON.parse(localStorage.getItem('arenahub:session') || '{}').token)).toBe(newToken)
  await expect(page).toHaveURL(/\/atleta\/equipes/)
  await expect(page.getByRole('heading', { name: 'Minhas equipes' })).toBeVisible()
})

test('AUTH-13 logout voluntário limpa sessão e impede retorno protegido por reload/back', async ({ page }) => {
  await register(page, 'Logout')
  expect(await page.evaluate(() => Boolean(localStorage.getItem('arenahub:session')))).toBe(true)
  await page.getByTestId('header-logout').click()
  await expect(page).toHaveURL(/\/login/)
  expect(await page.evaluate(() => localStorage.getItem('arenahub:session'))).toBeNull()
  await page.reload()
  await expect(page).toHaveURL(/\/login/)
  await page.goBack()
  await expect(page).not.toHaveURL(/\/atleta/)
  await expect(page.getByRole('heading', { name: /Minhas equipes|Olá,/ })).toHaveCount(0)
})

const injectedCases = [
  { id: 'AUTH-15 HTTP 403', status: 403, detail: 'Ação não autorizada no teste controlado.' },
  { id: 'AUTH-16 HTTP 404', status: 404, detail: 'Recurso de teste não encontrado.' },
  { id: 'AUTH-17 HTTP 409', status: 409, detail: 'Conflito de teste controlado.' },
  { id: 'AUTH-18 HTTP 422', status: 422, detail: 'Dados de teste inválidos.' },
  { id: 'AUTH-19 HTTP 500', status: 500, detail: 'Falha de servidor injetada apenas neste teste.' },
] as const

for (const testCase of injectedCases) {
  test(`${testCase.id} é tratado por httpApi/componente e mantém uso autenticado`, async ({ page }) => {
    await register(page, `Http${testCase.status}`)
    await page.route('**/api/teams', async (route) => {
      if (route.request().method() === 'POST') {
        await route.fulfill({ status: testCase.status, contentType: 'application/json', body: JSON.stringify({ detail: testCase.detail }) })
      } else await route.continue()
    })
    await page.goto('/atleta/equipes')
    const failedResponse = page.waitForResponse((response) =>
      new URL(response.url()).pathname.endsWith('/api/teams') && response.request().method() === 'POST',
    )
    await page.getByPlaceholder('Nome da equipe').fill(`Rejeitada ${testCase.status} ${stamp}`)
    await page.getByRole('button', { name: 'Criar equipe e assumir capitania' }).click()
    const response = await failedResponse
    expect(response.status()).toBe(testCase.status)
    await expect(page.locator('p[role="alert"]')).toContainText(testCase.detail)
    expect(await page.evaluate(() => Boolean(localStorage.getItem('arenahub:session')))).toBe(true)
    await page.unroute('**/api/teams')
    const recovered = page.waitForResponse((r) => new URL(r.url()).pathname.endsWith('/api/me/teams') && r.status() === 200)
    await page.goto('/atleta/equipes')
    expect((await recovered).status()).toBe(200)
    await expect(page.getByRole('heading', { name: 'Minhas equipes' })).toBeVisible()
    await expect(page.locator('p[role="alert"]')).toHaveCount(0)
  })
}

test('AUTH-20 backend indisponível passa pelo cliente real, preserva navegação e recupera', async ({ page }) => {
  await register(page, 'Offline')
  let failedRequest = false
  page.on('requestfailed', (request) => {
    if (new URL(request.url()).pathname.endsWith('/api/teams') && request.method() === 'POST') failedRequest = true
  })
  await page.route('**/api/teams', async (route) => {
    if (route.request().method() === 'POST') await route.abort('failed')
    else await route.continue()
  })
  await page.goto('/atleta/equipes')
  await page.getByPlaceholder('Nome da equipe').fill(`Offline ${stamp}`)
  await page.getByRole('button', { name: 'Criar equipe e assumir capitania' }).click()
  await expect(page.locator('p[role="alert"]')).toContainText('conectar ao servidor')
  expect(failedRequest).toBe(true)
  expect(await page.evaluate(() => Boolean(localStorage.getItem('arenahub:session')))).toBe(true)
  await page.unroute('**/api/teams')
  const recovered = page.waitForResponse((r) => new URL(r.url()).pathname.endsWith('/api/me/teams') && r.status() === 200)
  await page.goto('/atleta/equipes')
  expect((await recovered).status()).toBe(200)
  await expect(page.getByRole('heading', { name: 'Minhas equipes' })).toBeVisible()
})

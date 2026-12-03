import { test, expect, type Page } from '@playwright/test'

const athletePassword = 'ArenaHub-Test-Only-2026'
const organizerEmail = 'organizer@e2e.example.com'
const organizerPassword = 'ArenaHub-E2E-Only-2026'
const suffix = `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 7)}`

async function registerAthlete(page: Page, label: string) {
  const nickname = `${label.toLowerCase()}_${suffix}`
  const email = `${nickname}@e2e.example.com`
  const apiUrl = process.env.API_URL
  expect(apiUrl, 'test runner must provide the local disposable API URL').toBeTruthy()
  const created = await page.request.post(`${apiUrl}/users`, {
    data: { nome: `Atleta ${label}`, nickname, email, senha: athletePassword },
  })
  expect(created.status(), await created.text()).toBe(201)
  await page.goto('/login')
  await page.locator('input[type="email"]').fill(email)
  await page.locator('input[type="password"]').fill(athletePassword)
  await page.getByRole('button', { name: 'Entrar na Arena' }).click()
  await expect(page).toHaveURL(/\/atleta/)
  return email
}

async function loginOrganizer(page: Page) {
  await page.goto('/admin/login')
  await page.locator('input[type="email"]').fill(organizerEmail)
  await page.locator('input[type="password"]').fill(organizerPassword)
  await page.getByRole('button', { name: 'Entrar na arena' }).click()
  await expect(page).toHaveURL(/\/admin\/?$/)
}

async function createTeam(page: Page, name: string) {
  await page.goto('/atleta/equipes')
  await page.getByPlaceholder('Nome da equipe').fill(name)
  await page.getByRole('button', { name: 'Criar equipe e assumir capitania' }).click()
  await expect(page.getByText(name, { exact: false }).first()).toBeVisible()
}

test('HEADER-01 visitante na home não vê Hub do Jogador', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByTestId('header-athlete-hub')).toHaveCount(0)
  await expect(page.getByTestId('header-login')).toBeVisible()
  await expect(page.getByTestId('header-signup')).toBeVisible()
  await page.screenshot({ path: '../docs/evidence/screenshots/header-visitante.png', fullPage: false })
})

test('HEADER-02 visitante em campeonatos públicos não vê Hub do Jogador', async ({ page }) => {
  await page.goto('/campeonatos')
  await expect(page.getByTestId('header-athlete-hub')).toHaveCount(0)
  await expect(page.getByTestId('header-login')).toBeVisible()
})

test('HEADER-03 visitante na rota antiga /hub é redirecionado ao login sem conteúdo privado', async ({ page }) => {
  await page.goto('/hub')
  await expect(page).toHaveURL(/\/login/)
  await expect(page.getByText('Shadow Gaming', { exact: true })).toHaveCount(0)
  await expect(page.getByText('Apex Red', { exact: true })).toHaveCount(0)
})

test('HEADER-04 visitante em /atleta vai para login sem renderizar o dashboard', async ({ page }) => {
  await page.goto('/atleta')
  await expect(page).toHaveURL(/\/login/)
  await expect(page.getByRole('heading', { name: /Olá,/ })).toHaveCount(0)
  await expect(page.getByText('Suas equipes, inscrições e próximas partidas em um só lugar.')).toHaveCount(0)
})

test('HEADER-05 login de atleta mostra Hub do Jogador no header', async ({ page }) => {
  await registerAthlete(page, 'HeaderLogin')
  await expect(page.getByTestId('header-athlete-hub')).toBeVisible()
  await expect(page.getByTestId('header-logout')).toBeVisible()
  await expect(page.getByTestId('header-organizer-panel')).toHaveCount(0)
})

test('HEADER-06 link Hub do Jogador abre o dashboard real em /atleta', async ({ page }) => {
  await registerAthlete(page, 'HeaderLink')
  await page.goto('/')
  await page.getByTestId('header-athlete-hub').click()
  await expect(page).toHaveURL(/\/atleta$/)
  await expect(page.getByRole('heading', { name: /Olá,/ })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Suas equipes' })).toBeVisible()
  await page.screenshot({ path: '../docs/evidence/screenshots/header-atleta.png', fullPage: false })
})

test('HEADER-07 atleta sem equipe vê estados vazios e nenhum dado fictício no Hub', async ({ page }) => {
  await registerAthlete(page, 'HeaderEmpty')
  await expect(page.getByText('Você ainda não participa de uma equipe.')).toBeVisible()
  await expect(page.getByText('Nenhuma inscrição no momento.')).toBeVisible()
  await expect(page.getByText('Shadow Gaming', { exact: true })).toHaveCount(0)
  await expect(page.getByText('Apex Red', { exact: true })).toHaveCount(0)
})

test('HEADER-08 atleta vê equipe real vinculada à sua conta', async ({ page }) => {
  await registerAthlete(page, 'HeaderTeam')
  const teamName = `Equipe real ${suffix}`
  await createTeam(page, teamName)
  await page.goto('/atleta')
  await expect(page.getByRole('link', { name: new RegExp(teamName) })).toBeVisible()
  await expect(page.getByText('Você ainda não participa de uma equipe.')).toHaveCount(0)
})

test('HEADER-09 capitão acessa o Hub e vê sua permissão e equipe real', async ({ page }) => {
  await registerAthlete(page, 'HeaderCaptain')
  const teamName = `Equipe capitã ${suffix}`
  await createTeam(page, teamName)
  await page.goto('/atleta')
  const team = page.getByRole('heading', { name: 'Suas equipes' }).locator('..')
  await expect(team).toContainText('Capitão')
  await expect(page.getByTestId('header-athlete-hub')).toBeVisible()
})

test('HEADER-10 organizador vê o Painel do Organizador e não o Hub do Jogador', async ({ page }) => {
  await loginOrganizer(page)
  await page.goto('/')
  await expect(page.getByTestId('header-organizer-panel')).toBeVisible()
  await expect(page.getByTestId('header-athlete-hub')).toHaveCount(0)
  await expect(page.getByTestId('header-logout')).toBeVisible()
  await page.screenshot({ path: '../docs/evidence/screenshots/header-organizador.png', fullPage: false })
})

test('HEADER-11 organizador que tenta /atleta é redirecionado ao painel administrativo', async ({ page }) => {
  await loginOrganizer(page)
  await page.goto('/atleta')
  await expect(page).toHaveURL(/\/admin\/?$/)
  await expect(page.locator('.hero__title')).toBeVisible()
})

test('HEADER-12 atleta que tenta /admin é bloqueado e permanece na área compatível', async ({ page }) => {
  await registerAthlete(page, 'HeaderAdminBlock')
  await page.goto('/admin')
  await expect(page).toHaveURL(/\/atleta\/?$/)
  await expect(page.getByRole('heading', { name: /Olá,/ })).toBeVisible()
  await expect(page.getByRole('heading', { name: /ArenaHub Dashboard/ })).toHaveCount(0)
})

test('HEADER-13 logout retorna o header ao estado público', async ({ page }) => {
  await registerAthlete(page, 'HeaderLogout')
  await page.goto('/')
  await page.getByTestId('header-logout').click()
  await expect(page).toHaveURL(/\/login/)
  await expect(page.getByTestId('header-athlete-hub')).toHaveCount(0)
  await expect(page.getByTestId('header-login')).toBeVisible()
  await expect(page.getByTestId('header-signup')).toBeVisible()
})

test('HEADER-14 reload mantém sessão e links do perfil de atleta', async ({ page }) => {
  await registerAthlete(page, 'HeaderReload')
  await page.reload()
  await expect(page.getByTestId('header-athlete-hub')).toBeVisible()
  await expect(page.getByTestId('header-logout')).toBeVisible()
  await expect(page.getByRole('heading', { name: /Olá,/ })).toBeVisible()
})

test('HEADER-15 navegação pública e privada mantém a sessão ativa', async ({ page }) => {
  await registerAthlete(page, 'HeaderNavigation')
  await page.goto('/campeonatos')
  await expect(page.getByTestId('header-athlete-hub')).toBeVisible()
  await page.goto('/times')
  await expect(page.getByTestId('header-athlete-hub')).toBeVisible()
  await page.getByTestId('header-athlete-hub').click()
  await expect(page).toHaveURL(/\/atleta$/)
  await expect(page.getByTestId('header-logout')).toBeVisible()
})

test('HEADER-16 token expirado encerra somente a sessão inválida e atualiza o header', async ({ page }) => {
  await registerAthlete(page, 'HeaderExpired')
  const expired = process.env.E2E_EXPIRED_TOKEN
  expect(expired).toBeTruthy()
  await page.evaluate((token) => {
    const key = 'arenahub:session'
    const session = JSON.parse(localStorage.getItem(key) || '{}')
    localStorage.setItem(key, JSON.stringify({ ...session, token }))
  }, expired)
  const unauthorized = page.waitForResponse((response) =>
    new URL(response.url()).pathname.endsWith('/api/me/teams') && response.status() === 401,
  )
  await page.goto('/atleta/equipes')
  await unauthorized
  await expect(page).toHaveURL(/\/login/)
  await expect(page.getByTestId('header-athlete-hub')).toHaveCount(0)
  await expect(page.getByTestId('header-login')).toBeVisible()
})

test('HEADER-17 header em viewport móvel mantém visibilidade conforme o perfil', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/')
  await expect(page.getByTestId('header-athlete-hub')).toHaveCount(0)
  await expect(page.getByTestId('header-signup')).toBeVisible()
  await registerAthlete(page, 'HeaderMobile')
  await page.goto('/')
  await expect(page.getByTestId('header-athlete-hub')).toBeVisible()
  await expect(page.getByTestId('header-logout')).toBeVisible()
})

test('HEADER-18 atleta autenticado na rota antiga é levado ao dashboard atual', async ({ page }) => {
  await registerAthlete(page, 'HeaderLegacy')
  await page.goto('/hub')
  await expect(page).toHaveURL(/\/atleta$/)
  await expect(page.getByRole('heading', { name: /Olá,/ })).toBeVisible()
  await expect(page.getByText('Shadow Gaming', { exact: true })).toHaveCount(0)
})

test('HEADER-19 modo API mostra apenas dados reais ou estados vazios no Hub', async ({ page }) => {
  expect(process.env.NEXT_PUBLIC_DATA_MODE).toBe('api')
  await registerAthlete(page, 'HeaderApi')
  await expect(page.getByText('Você ainda não participa de uma equipe.')).toBeVisible()
  await expect(page.getByText('Nenhuma inscrição no momento.')).toBeVisible()
  await expect(page.getByText('VCT 2026 Americas Stage 2', { exact: true })).toHaveCount(0)
  await expect(page.getByText('CS2 Pro League Season 8', { exact: true })).toHaveCount(0)
})

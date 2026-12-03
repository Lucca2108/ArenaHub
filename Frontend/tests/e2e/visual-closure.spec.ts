import { test, expect, type Page } from '@playwright/test'

const password = 'ArenaHub-Test-Only-2026'
const suffix = Date.now().toString(36)

async function createAthlete(page: Page, label: string) {
  const nickname = `${label.toLowerCase()}_${suffix}`
  const response = await page.request.post('/api/users', {
    data: { nome: `Atleta ${label}`, nickname, email: `${nickname}@e2e.example.com`, senha: password },
  })
  expect(response.status()).toBe(201)
  const user = await response.json() as { id: number; nickname: string }
  return { ...user, email: `${nickname}@e2e.example.com` }
}

async function login(page: Page, email: string) {
  await page.goto('/login')
  await page.locator('input[type="email"]').fill(email)
  await page.locator('input[type="password"]').fill(password)
  await page.getByRole('button', { name: 'Entrar na Arena' }).click()
  await expect(page).toHaveURL(/\/atleta/)
}

async function capture(page: Page, width: number, path: string) {
  const height = width === 390 ? 844 : 900
  await page.setViewportSize({ width, height })
  await expect(page.locator('main')).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth), `${path} horizontal overflow`).toBeLessThanOrEqual(width)
  await page.screenshot({ path: `../docs/evidence/screenshots/${width}-${path}.png`, fullPage: true })
}

test('revisão visual de detalhes da equipe, convites recebidos e inscrição', async ({ browser, page }) => {
  const suffixLocal = `${suffix}_${Math.random().toString(36).slice(2, 5)}`
  const captain = await createAthlete(page, `visualcap_${suffixLocal}`)
  const player = await createAthlete(page, `visualply_${suffixLocal}`)
  const captainLogin = await page.request.post('/api/auth/login', { data: { email: captain.email, senha: password } })
  const captainToken = (await captainLogin.json() as { access_token: string }).access_token
  const adminLogin = await page.request.post('/api/auth/login', { data: { email: 'organizer@e2e.example.com', senha: 'ArenaHub-E2E-Only-2026' } })
  const adminToken = (await adminLogin.json() as { access_token: string }).access_token

  const tournamentResponse = await page.request.post('/api/tournaments', {
    headers: { Authorization: `Bearer ${adminToken}` },
    data: {
      nome: `Visual ${suffixLocal}`, jogo: 'Outro', formato: 'pontos_corridos', status: 'INSCRICOES_ABERTAS',
      max_equipes: 4, data_inicio: '2027-03-20T12:00:00', data_fim: '2027-03-22T12:00:00',
    },
  })
  expect(tournamentResponse.status()).toBe(201)
  const tournament = await tournamentResponse.json() as { id: number; nome: string }

  await login(page, captain.email)
  await page.goto('/atleta/equipes')
  const teamName = `Time ${suffixLocal}`
  await page.getByPlaceholder('Nome da equipe').fill(teamName)
  await page.getByRole('button', { name: 'Criar equipe e assumir capitania' }).click()
  await expect(page.getByRole('heading', { name: new RegExp(teamName) })).toBeVisible()
  await page.getByPlaceholder('Pesquisar nickname').fill(player.nickname)
  await page.getByRole('button', { name: 'Pesquisar' }).click()
  await expect(page.getByRole('button', { name: 'Convidar' })).toBeVisible()
  await page.getByRole('button', { name: 'Convidar' }).click()
  await expect(page.getByText(/Convites pendentes/)).toBeVisible()
  await capture(page, 1440, 'equipe-convite-pendente')
  await capture(page, 390, 'equipe-convite-pendente')

  const teamResponse = await page.request.get('/api/me/teams', { headers: { Authorization: `Bearer ${captainToken}` } })
  const team = (await teamResponse.json() as Array<{ id: number; nome: string }>).find((item) => item.nome === teamName)
  expect(team).toBeTruthy()
  const registrationResponse = await page.request.post(`/api/tournaments/${tournament.id}/registrations`, {
    headers: { Authorization: `Bearer ${captainToken}` }, data: { team_id: team!.id },
  })
  expect(registrationResponse.status()).toBe(201)

  const playerContext = await browser.newContext()
  try {
    const playerPage = await playerContext.newPage()
    await login(playerPage, player.email)
    await playerPage.goto('/atleta/equipes')
    await expect(playerPage.getByText(teamName, { exact: false })).toBeVisible()
    await capture(playerPage, 1440, 'convite-recebido')
    await capture(playerPage, 390, 'convite-recebido')
  } finally {
    await playerContext.close()
  }

  await page.goto('/atleta/campeonatos')
  await expect(page.getByText(tournament.nome)).toBeVisible()
  await expect(page.getByRole('button', { name: 'Solicitar inscrição' })).toHaveCount(0)
  await expect(page.getByText('pending', { exact: true })).toBeVisible()
  await capture(page, 1440, 'inscricao-pendente')
  await capture(page, 390, 'inscricao-pendente')
})

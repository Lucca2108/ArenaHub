import { test, expect, type APIRequestContext, type Page } from '@playwright/test'

const password = 'ArenaHub-Test-Only-2026'
const suffix = Date.now().toString(36)
type UserLogin = { email: string; nickname: string; token: string }
type TeamFixture = { id: number; nome: string; captain: UserLogin }

async function json(response: { ok(): boolean; status(): number; json(): Promise<unknown> }) {
  expect(response.ok(), `unexpected API status ${response.status()}`).toBe(true)
  return response.json() as Promise<any>
}

async function organizerToken(request: APIRequestContext) {
  const response = await request.post('/api/auth/login', { data: { email: 'organizer@e2e.example.com', senha: 'ArenaHub-E2E-Only-2026' } })
  return (await json(response)).access_token as string
}

async function createCaptain(request: APIRequestContext, label: string): Promise<UserLogin> {
  const nickname = `${label.toLowerCase()}_${suffix}`
  const email = `${nickname}@e2e.example.com`
  await json(await request.post('/api/users', { data: { nome: `Atleta ${label}`, nickname, email, senha: password } }))
  const login = await json(await request.post('/api/auth/login', { data: { email, senha: password } }))
  return { email, nickname, token: login.access_token }
}

async function createTeam(request: APIRequestContext, captain: UserLogin, label: string): Promise<TeamFixture> {
  const nome = `Time ${label} ${suffix}`
  const response = await request.post('/api/teams', {
    headers: { Authorization: `Bearer ${captain.token}` },
    data: { nome, capitao: captain.nickname, jogadores: [] },
  })
  const team = await json(response)
  return { id: team.id, nome, captain }
}

async function createTournament(request: APIRequestContext, token: string, format: 'pontos_corridos' | 'eliminatoria', maxTeams: number) {
  const response = await request.post('/api/tournaments', {
    headers: { Authorization: `Bearer ${token}` },
    data: {
      nome: `Validação ${format} ${suffix}`, jogo: 'Outro', formato: format,
      status: 'INSCRICOES_ABERTAS', max_equipes: maxTeams,
      data_inicio: '2027-03-20T12:00:00', data_fim: '2027-03-22T12:00:00',
    },
  })
  return await json(response) as { id: number; nome: string }
}

async function registerAndApprove(request: APIRequestContext, tournamentId: number, teams: TeamFixture[], organizer: string) {
  for (const team of teams) {
    const result = await request.post(`/api/tournaments/${tournamentId}/registrations`, {
      headers: { Authorization: `Bearer ${team.captain.token}` }, data: { team_id: team.id },
    })
    expect(result.status()).toBe(201)
    const decision = await request.patch(`/api/registrations/${tournamentId}/${team.id}`, {
      headers: { Authorization: `Bearer ${organizer}` }, data: { status: 'approved' },
    })
    expect(decision.status()).toBe(200)
  }
}

async function loginUI(page: Page, user: UserLogin) {
  await page.goto('/login')
  await page.locator('input[type="email"]').fill(user.email)
  await page.locator('input[type="password"]').fill(password)
  await page.getByRole('button', { name: 'Entrar na Arena' }).click()
  await expect(page).toHaveURL(/\/atleta/)
}

test('CHAMP-13 classifica quatro equipes por pontos, saldo e gols pró após resultados controlados', async ({ page }) => {
  const admin = await organizerToken(page.request)
  const teams: TeamFixture[] = []
  for (const label of ['A', 'B', 'C', 'D']) teams.push(await createTeam(page.request, await createCaptain(page.request, `Standing${label}`), label))
  const tournament = await createTournament(page.request, admin, 'pontos_corridos', 4)
  await registerAndApprove(page.request, tournament.id, teams, admin)
  const generated = await page.request.post(`/api/tournaments/${tournament.id}/generate-matches`, { headers: { Authorization: `Bearer ${admin}` } })
  expect(generated.status()).toBe(200)
  const matches = await generated.json() as Array<{ id: number; team_a_id: number; team_b_id: number }>
  const a = teams[0].id, b = teams[1].id, c = teams[2].id, d = teams[3].id
  const results: Array<[number, number, number, number]> = [
    [a, b, 2, 0], [a, c, 1, 0], [a, d, 0, 1], [b, c, 1, 1], [b, d, 3, 0], [c, d, 3, 0],
  ]
  for (const [first, second, scoreA, scoreB] of results) {
    const match = matches.find((item) => (item.team_a_id === first && item.team_b_id === second) || (item.team_a_id === second && item.team_b_id === first))
    expect(match).toBeTruthy()
    const isFirstOnLeft = match!.team_a_id === first
    const response = await page.request.post(`/api/matches/${match!.id}/result`, {
      headers: { Authorization: `Bearer ${admin}` },
      data: { score_a: isFirstOnLeft ? scoreA : scoreB, score_b: isFirstOnLeft ? scoreB : scoreA, finalizar: true },
    })
    expect(response.status()).toBe(200)
  }

  await page.goto(`/campeonatos/${tournament.id}`)
  await page.getByRole('button', { name: 'Classificação' }).click()
  const rows = page.getByRole('table').locator('tbody tr')
  await expect(rows).toHaveCount(4)
  await expect(rows.nth(0)).toContainText(teams[0].nome)
  await expect(rows.nth(0)).toContainText('6')
  await expect(rows.nth(1)).toContainText(teams[2].nome)
  await expect(rows.nth(1)).toContainText('4')
  await expect(rows.nth(1).getByRole('cell').nth(5)).toHaveText('4')
  await expect(rows.nth(1).getByRole('cell').nth(6)).toHaveText('2')
  await expect(rows.nth(1).getByRole('cell').nth(7)).toHaveText('+2')
  await expect(rows.nth(2)).toContainText(teams[1].nome)
  await expect(rows.nth(2)).toContainText('4')
  await expect(rows.nth(2).getByRole('cell').nth(5)).toHaveText('4')
  await expect(rows.nth(2).getByRole('cell').nth(6)).toHaveText('3')
  await expect(rows.nth(2).getByRole('cell').nth(7)).toHaveText('+1')
  await expect(rows.nth(3)).toContainText(teams[3].nome)
  await expect(rows.nth(3)).toContainText('3')
  // Points tie at 4; saldo is the declared tie-break and is visible in the table.
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.screenshot({ path: '../docs/evidence/screenshots/1440-classificacao.png', fullPage: true })
  await page.setViewportSize({ width: 390, height: 844 })
  expect(await page.evaluate(() => document.documentElement.scrollWidth), 'classificação horizontal overflow').toBeLessThanOrEqual(390)
  await expect(page.getByRole('columnheader', { name: 'Saldo' })).toHaveCount(1)
  await expect(page.getByText('Deslize horizontalmente para ver todos os critérios da classificação.')).toBeVisible()
  await page.screenshot({ path: '../docs/evidence/screenshots/390-classificacao.png', fullPage: true })
})

test('CHAMP-16 partidas finalizadas saem de próximas e a nova fase mostra adversário, data e rodada após reload', async ({ page }) => {
  const admin = await organizerToken(page.request)
  const teams: TeamFixture[] = []
  for (const label of ['NextA', 'NextB', 'NextC', 'NextD']) teams.push(await createTeam(page.request, await createCaptain(page.request, label), label))
  const tournament = await createTournament(page.request, admin, 'eliminatoria', 4)
  await registerAndApprove(page.request, tournament.id, teams, admin)
  const generatedResponse = await page.request.post(`/api/tournaments/${tournament.id}/generate-matches`, { headers: { Authorization: `Bearer ${admin}` } })
  expect(generatedResponse.status()).toBe(200)
  const semifinals = await generatedResponse.json() as Array<{ id: number; team_a_id: number; team_b_id: number; rodada: number }>
  expect(semifinals).toHaveLength(2)
  const firstSemi = semifinals.find((match) => match.team_a_id === teams[0].id || match.team_b_id === teams[0].id)!
  const otherSemi = semifinals.find((match) => match.id !== firstSemi.id)!
  const semifinalTime = '2027-03-20T16:00:00Z'
  for (const match of semifinals) {
    const schedule = await page.request.patch(`/api/matches/${match.id}`, {
      headers: { Authorization: `Bearer ${admin}` }, data: { data_hora: semifinalTime },
    })
    expect(schedule.status()).toBe(200)
  }
  const firstResult = await page.request.post(`/api/matches/${firstSemi.id}/result`, {
    headers: { Authorization: `Bearer ${admin}` },
    data: { score_a: firstSemi.team_a_id === teams[0].id ? 2 : 0, score_b: firstSemi.team_b_id === teams[0].id ? 2 : 0, finalizar: true },
  })
  expect(firstResult.status()).toBe(200)
  const otherWinnerId = otherSemi.team_a_id
  const secondResult = await page.request.post(`/api/matches/${otherSemi.id}/result`, {
    headers: { Authorization: `Bearer ${admin}` }, data: { score_a: 2, score_b: 0, finalizar: true },
  })
  expect(secondResult.status()).toBe(200)
  const nextRound = await page.request.post(`/api/tournaments/${tournament.id}/next-round`, { headers: { Authorization: `Bearer ${admin}` } })
  expect(nextRound.status()).toBe(200)
  const finals = await nextRound.json() as Array<{ id: number; team_a_id: number; team_b_id: number; rodada: number }>
  const finalMatch = finals.filter((match) => match.rodada === 2)
  expect(finalMatch).toHaveLength(1)
  const scheduled = '2027-03-21T18:30:00Z'
  const scheduledResponse = await page.request.patch(`/api/matches/${finalMatch[0].id}`, { headers: { Authorization: `Bearer ${admin}` }, data: { data_hora: scheduled } })
  expect(scheduledResponse.status()).toBe(200)
  expect(new Set([finalMatch[0].team_a_id, finalMatch[0].team_b_id])).toEqual(new Set([teams[0].id, otherWinnerId]))
  const otherWinner = teams.find((team) => team.id === otherWinnerId)!
  const semifinalOpponentId = firstSemi.team_a_id === teams[0].id ? firstSemi.team_b_id : firstSemi.team_a_id
  const semifinalOpponent = teams.find((team) => team.id === semifinalOpponentId)!

  await loginUI(page, teams[0].captain)
  await page.goto('/atleta')
  const upcoming = page.getByRole('heading', { name: /Próximas partidas/ }).locator('..')
  await expect(upcoming).toContainText(teams[0].nome)
  await expect(upcoming).toContainText(otherWinner.nome)
  await expect(upcoming).toContainText('2027')
  await expect(upcoming).not.toContainText(semifinalOpponent.nome)
  await page.goto('/atleta/partidas')
  await page.reload()
  const finalArticle = page.locator('article').filter({ hasText: teams[0].nome }).filter({ hasText: otherWinner.nome })
  await expect(finalArticle).toContainText(tournament.nome)
  await expect(finalArticle).toContainText('Rodada 2')
  await expect(finalArticle).toContainText('2027')
  const pastSemi = page.locator('article').filter({ hasText: teams[0].nome }).filter({ hasText: semifinalOpponent.nome })
  await expect(pastSemi).toContainText('FINALIZADO')
  await page.screenshot({ path: '../docs/evidence/screenshots/1440-proximas-partidas.png', fullPage: true })
  await page.setViewportSize({ width: 390, height: 844 })
  expect(await page.evaluate(() => document.documentElement.scrollWidth), 'próximas partidas horizontal overflow').toBeLessThanOrEqual(390)
  await page.screenshot({ path: '../docs/evidence/screenshots/390-proximas-partidas.png', fullPage: true })
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto(`/campeonatos/${tournament.id}`)
  await page.getByRole('button', { name: /Chaveamento e partidas/ }).click()
  await expect(page.getByText(teams[0].nome, { exact: false }).first()).toBeVisible()
  await page.screenshot({ path: '../docs/evidence/screenshots/1440-chaveamento.png', fullPage: true })
  await page.setViewportSize({ width: 390, height: 844 })
  expect(await page.evaluate(() => document.documentElement.scrollWidth), 'chaveamento horizontal overflow').toBeLessThanOrEqual(390)
  await page.screenshot({ path: '../docs/evidence/screenshots/390-chaveamento.png', fullPage: true })
})

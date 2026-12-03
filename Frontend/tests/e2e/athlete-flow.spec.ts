import { test, expect, type Page, type Browser, type BrowserContext } from '@playwright/test'

const password = 'ArenaHub-Test-Only-2026'
const suffix = `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`

async function registerAthlete(page: Page, label: string) {
  const nickname = `${label.toLowerCase().replace(/[^a-z0-9]/g, '')}_${suffix}`
  await page.goto('/login')
  await page.getByRole('button', { name: 'Cadastrar', exact: true }).click()
  const nicks = page.locator('input[placeholder="Seu nick nos jogos"]')
  await nicks.nth(0).fill(`Atleta ${label}`)
  await nicks.nth(1).fill(nickname)
  await page.locator('input[type="email"]').fill(`${nickname}@e2e.example.com`)
  await page.locator('input[type="password"]').fill(password)
  await page.getByRole('button', { name: 'Concluir Registo' }).click()
  await expect(page).toHaveURL(/\/atleta/)
  return nickname
}

async function createTeam(page: Page, name: string) {
  await page.goto('/atleta/equipes')
  await page.getByPlaceholder('Nome da equipe').fill(name)
  await page.getByRole('button', { name: 'Criar equipe e assumir capitania' }).click()
  await expect(page.getByText(name, { exact: false }).first()).toBeVisible()
}

async function loginOrganizer(page: Page) {
  await page.goto('/admin/login')
  await page.locator('input[type="email"]').fill('organizer@e2e.example.com')
  await page.locator('input[type="password"]').fill('ArenaHub-E2E-Only-2026')
  await page.getByRole('button', { name: 'Entrar na arena' }).click()
  await expect(page).toHaveURL(/\/admin\/?$/)
  await expect(page.evaluate(() => Boolean(localStorage.getItem('arenahub:session')))).resolves.toBe(true)
}

async function createTournament(page: Page, name: string, format: 'Pontos corridos' | 'Eliminatória') {
  await page.goto('/admin/campeonatos?novo=1')
  await page.getByPlaceholder('Ex.: Copa UNIT Valorant').fill(name)
  await page.getByRole('button', { name: new RegExp(format) }).click()
  await page.locator('.size-picker__input input').fill('2')
  await page.getByRole('button', { name: 'Criar campeonato' }).click()
  await expect(page.getByRole('heading', { name })).toBeVisible()
  return Number(new URL(page.url()).pathname.split('/').pop())
}

async function enroll(page: Page, tournamentName: string, teamName: string) {
  await page.goto('/atleta/campeonatos')
  const card = page.locator('article').filter({ hasText: tournamentName })
  await expect(card).toBeVisible()
  const teamRow = card.locator('div').filter({ hasText: teamName }).last()
  await teamRow.getByRole('button', { name: 'Solicitar inscrição' }).click()
  await expect(card.getByText('pending', { exact: true })).toBeVisible()
}

async function expectFullTournament(page: Page, tournamentName: string, teamName: string) {
  await page.goto('/atleta/campeonatos')
  const card = page.locator('article').filter({ hasText: tournamentName })
  const row = card.locator('div').filter({ hasText: teamName }).last()
  await row.getByRole('button', { name: 'Solicitar inscrição' }).click()
  await expect(page.getByText('Limite de 2 equipes atingido.', { exact: true })).toBeVisible()
  await expect(page.evaluate(() => Boolean(localStorage.getItem('arenahub:session')))).resolves.toBe(true)
}

async function approveAndGenerate(page: Page, tournamentId: number, tournamentName: string, teamNames: string[], memberNickname: string) {
  await page.goto(`/admin/campeonatos/${tournamentId}`)
  await expect(page.getByRole('heading', { name: tournamentName })).toBeVisible()
  const pendingSlots = page.locator('.slot').filter({ hasText: 'Solicitação de inscrição pendente' })
  await expect(pendingSlots).toHaveCount(2)
  for (const name of teamNames) await expect(pendingSlots.filter({ hasText: name })).toHaveCount(1)
  await expect(pendingSlots.filter({ hasText: teamNames[0] })).toContainText('2 jogadores')
  await expect(pendingSlots.filter({ hasText: teamNames[0] })).toContainText(memberNickname)
  const approve = page.getByRole('button', { name: 'Aprovar', exact: true })
  await expect(approve).toHaveCount(2)
  await approve.first().click()
  await expect(approve).toHaveCount(1)
  await approve.first().click()
  await expect(page.getByText('Solicitação de inscrição pendente')).toHaveCount(0)
  await page.getByRole('button', { name: 'Gerar partidas' }).first().click()
  await page.getByRole('button', { name: 'Gerar partidas' }).last().click()
  await expect(page.getByText('Campeonato iniciado')).toBeVisible({ timeout: 15000 }).catch(() => undefined)
  await expect(page.getByRole('heading', { name: tournamentName })).toBeVisible()
}

async function finishFirstMatch(page: Page, tournamentId: number) {
  await page.goto(`/admin/campeonatos/${tournamentId}`)
  await page.getByRole('tab', { name: /Partidas/ }).click()
  await page.getByRole('button', { name: 'Iniciar' }).first().click()
  await page.getByRole('button', { name: 'Placar' }).first().click()
  await page.locator('.score-side button[aria-label^="Aumentar placar de"]').first().click()
  await page.getByRole('button', { name: 'Finalizar partida' }).click()
  await expect(page.getByText('Partida finalizada', { exact: false })).toBeVisible().catch(() => undefined)
}

async function instrument(page: Page, events: Array<Record<string, unknown>>) {
  page.on('request', (request) => {
    if (new URL(request.url()).pathname.startsWith('/api/')) {
      void request.allHeaders().then((headers) => events.push({
        kind: 'request',
        method: request.method(),
        path: new URL(request.url()).pathname,
        authorizationPresent: Boolean(headers.authorization),
      }))
    }
  })
  page.on('response', (response) => {
    if (new URL(response.url()).pathname.startsWith('/api/')) {
      events.push({ kind: 'response', method: response.request().method(), path: new URL(response.url()).pathname, status: response.status() })
    }
  })
}

async function makeContext(browser: Browser, contexts: BrowserContext[]) {
  const context = await browser.newContext()
  contexts.push(context)
  return context
}

test('cadastro, equipes, convite, inscrição, sessão persistente e campeonato nos dois formatos', async ({ browser }, testInfo) => {
  const contexts: BrowserContext[] = []
  const events: Array<Record<string, unknown>> = []
  const consoleErrors: string[] = []
  try {
    test.setTimeout(360_000)
    const captainContext = await makeContext(browser, contexts)
    const captain = await captainContext.newPage()
    await instrument(captain, events)
    captain.on('pageerror', (error) => consoleErrors.push(error.name))

    const captainNick = await registerAthlete(captain, 'Capitao A')
    const teamA = `Equipe A ${suffix}`
    await createTeam(captain, teamA)
    await expect(captain.getByText(/Capitão/).first()).toBeVisible()

    const playerContext = await makeContext(browser, contexts)
    const player = await playerContext.newPage()
    await instrument(player, events)
    const playerNick = await registerAthlete(player, 'Convidado')
    await captain.goto('/atleta/equipes')
    await captain.getByRole('button', { name: new RegExp(teamA) }).click()
    await expect(captain.getByText('Convidar atleta')).toBeVisible()
    await captain.getByPlaceholder('Pesquisar nickname').fill(playerNick)
    await captain.getByRole('button', { name: 'Pesquisar' }).click()
    await expect(captain.getByText(playerNick, { exact: false })).toBeVisible()
    await captain.getByRole('button', { name: 'Convidar' }).click()
    await player.goto('/atleta/equipes')
    await expect(player.getByText(teamA, { exact: false })).toBeVisible()
    await player.getByRole('button', { name: 'Aceitar' }).click()
    await expect(player.getByText('Nenhum convite pendente.')).toBeVisible()
    await captain.goto('/atleta/equipes')
    await captain.getByRole('button', { name: new RegExp(teamA) }).click()
    await expect(captain.getByText(new RegExp(playerNick))).toBeVisible()
    await captain.reload()
    await captain.getByRole('button', { name: new RegExp(teamA) }).click()
    await expect(captain.getByText(new RegExp(playerNick))).toBeVisible()

    const captainBContext = await makeContext(browser, contexts)
    const captainB = await captainBContext.newPage()
    await instrument(captainB, events)
    await registerAthlete(captainB, 'Capitao B')
    const teamB = `Equipe B ${suffix}`
    await createTeam(captainB, teamB)

    const captainCContext = await makeContext(browser, contexts)
    const captainC = await captainCContext.newPage()
    await instrument(captainC, events)
    await registerAthlete(captainC, 'Capitao C')
    const teamC = `Equipe C ${suffix}`
    await createTeam(captainC, teamC)

    const organizerContext = await makeContext(browser, contexts)
    const organizer = await organizerContext.newPage()
    await instrument(organizer, events)
    await loginOrganizer(organizer)

    const tournamentIds: number[] = []
    for (const format of ['Pontos corridos', 'Eliminatória'] as const) {
      const tournamentName = `E2E ${format} ${suffix}`
      const tournamentId = await createTournament(organizer, tournamentName, format)
      tournamentIds.push(tournamentId)

      // Jogador comum não recebe o controle; a API também rejeita tentativa assinada (403).
      await player.goto('/atleta/campeonatos')
      const playerTournament = player.locator('article').filter({ hasText: tournamentName })
      const playerTeamRow = playerTournament.locator('div').filter({ hasText: teamA }).last()
      await expect(playerTeamRow.getByRole('button', { name: 'Solicitar inscrição' })).toHaveCount(0)
      const playerToken = await player.evaluate(() => (JSON.parse(localStorage.getItem('arenahub:session') || '{}') as { token: string }).token)
      const teamResponse = await captain.request.get('/api/me/teams', {
        headers: { Authorization: `Bearer ${(await captain.evaluate(() => (JSON.parse(localStorage.getItem('arenahub:session') || '{}') as { token: string }).token))}` },
      })
      const ownedTeams = await teamResponse.json() as Array<{ id: number; nome: string }>
      const sharedTeam = ownedTeams.find((team) => team.nome === teamA)
      expect(sharedTeam).toBeTruthy()
      const unauthorizedRegistration = await player.request.post(`/api/tournaments/${tournamentId}/registrations`, {
        headers: { Authorization: `Bearer ${playerToken}` }, data: { team_id: sharedTeam!.id },
      })
      expect(unauthorizedRegistration.status()).toBe(403)

      await enroll(captain, tournamentName, teamA)
      await expect(await captain.evaluate(() => Boolean(localStorage.getItem('arenahub:session')))).toBe(true)
      await captain.reload()
      await expect(captain.getByText(tournamentName)).toBeVisible()
      await expect(captain.getByText('pending', { exact: true })).toBeVisible()
      await enroll(captainB, tournamentName, teamB)
      await expectFullTournament(captainC, tournamentName, teamC)

      const nonCaptainStatus = await player.evaluate(async (id) => {
        const stored = localStorage.getItem('arenahub:session')
        const token = stored ? (JSON.parse(stored) as { token: string }).token : ''
        const response = await fetch(`/api/tournaments/${id}/registrations`, {
          method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
          body: JSON.stringify({ team_id: 1 }),
        })
        return { status: response.status, sessionPresent: Boolean(localStorage.getItem('arenahub:session')) }
      }, tournamentId)
      expect(nonCaptainStatus).toEqual({ status: 403, sessionPresent: true })

      // Um login inválido e respostas de erro não devem limpar uma sessão ainda válida.
      const authChecks = await captain.evaluate(async (id) => {
        const key = 'arenahub:session'
        const original = localStorage.getItem(key)
        if (!original) throw new Error('Sessão de teste ausente')
        const results: Array<{ status: number; sessionPresent: boolean }> = []
        const invalidLogin = await fetch('/api/auth/login', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email: 'inexistente@e2e.example.com', senha: 'senha-invalida' }),
        })
        results.push({ status: invalidLogin.status, sessionPresent: Boolean(localStorage.getItem(key)) })
        const saved = JSON.parse(original) as { token: string }
        const duplicate = await fetch(`/api/tournaments/${id}/registrations`, {
          method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${saved.token}` },
          body: JSON.stringify({ team_id: 1 }),
        })
        results.push({ status: duplicate.status, sessionPresent: Boolean(localStorage.getItem(key)) })
        localStorage.setItem(key, JSON.stringify({ ...saved, token: 'invalid-test-token' }))
        const invalidToken = await fetch('/api/users/me', { headers: { Authorization: 'Bearer invalid-test-token' } })
        results.push({ status: invalidToken.status, sessionPresent: Boolean(localStorage.getItem(key)) })
        localStorage.setItem(key, original)
        for (const code of [403, 404, 409, 422, 500]) {
          const response = await fetch(`/api/_test/status/${code}`, { headers: { Authorization: `Bearer ${saved.token}` } })
          results.push({ status: response.status, sessionPresent: Boolean(localStorage.getItem(key)) })
        }
        try { await fetch('http://127.0.0.1:1/unavailable') } catch { /* expected connection failure */ }
        results.push({ status: 0, sessionPresent: Boolean(localStorage.getItem(key)) })
        return results
      }, tournamentId)
      expect(authChecks.map((check) => check.status)).toEqual([401, 409, 401, 403, 404, 409, 422, 500, 0])
      expect(authChecks.every((check) => check.sessionPresent)).toBe(true)
      await expect(captain.evaluate(() => Boolean(localStorage.getItem('arenahub:session')))).resolves.toBe(true)
      const profileStatus = await captain.evaluate(async () => {
        const session = JSON.parse(localStorage.getItem('arenahub:session') || '{}') as { token?: string }
        const response = await fetch('/api/users/me', { headers: { Authorization: `Bearer ${session.token || ''}` } })
        return response.status
      })
      expect(profileStatus).toBe(200)

      await approveAndGenerate(organizer, tournamentId, tournamentName, [teamA, teamB], playerNick)
      await finishFirstMatch(organizer, tournamentId)

      const athleteMatchState = await captain.evaluate(async (id) => {
        const stored = localStorage.getItem('arenahub:session')
        const token = stored ? (JSON.parse(stored) as { token: string }).token : ''
        const headers = { Authorization: `Bearer ${token}` }
        const [teamsResponse, matchesResponse] = await Promise.all([
          fetch('/api/me/teams', { headers }), fetch('/api/me/matches', { headers }),
        ])
        const teams = await teamsResponse.json() as Array<{ id: number }>
        const matches = await matchesResponse.json() as Array<{ id: number; tournament_id: number; team_a_id: number; team_b_id: number | null; status: string }>
        return {
          teamIds: teams.map((team) => team.id),
          matches: matches.filter((match) => match.tournament_id === id),
        }
      }, tournamentId)
      expect(athleteMatchState.matches.some((match) =>
        athleteMatchState.teamIds.includes(match.team_a_id) ||
        (match.team_b_id !== null && athleteMatchState.teamIds.includes(match.team_b_id)),
      )).toBe(true)
      expect(athleteMatchState.matches.some((match) => match.status === 'FINALIZADO')).toBe(true)

      await captain.goto('/')
      await expect(captain.getByRole('heading', { name: tournamentName })).toBeVisible()
      await expect(captain.getByText('Modo demonstração')).toHaveCount(0)
      await captain.locator('article').filter({ hasText: tournamentName }).getByRole('link', { name: 'Ver detalhes →' }).click()
      await expect(captain.getByRole('heading', { name: tournamentName })).toBeVisible()
      await captain.getByRole('button', { name: /Chaveamento e partidas/ }).click()
      await expect(captain.getByText(teamA, { exact: false })).toBeVisible()
      if (format === 'Pontos corridos') {
        await captain.getByRole('button', { name: 'Classificação' }).click()
        await expect(captain.getByRole('table')).toContainText(teamA)
        await expect(captain.getByRole('table')).toContainText(teamB)
      }
      await captain.goto('/atleta/partidas')
      const tournamentMatch = captain.locator('article').filter({ hasText: tournamentName })
      await expect(tournamentMatch).toContainText('FINALIZADO')
      await captain.goto('/atleta/notificacoes')
      await expect(captain.getByText(/Inscri/).first()).toBeVisible()
      await captain.reload()
      await expect(captain).toHaveURL(/\/atleta\/notificacoes/)
      await expect(captain.evaluate(() => Boolean(localStorage.getItem('arenahub:session')))).resolves.toBe(true)

      // A mesma lista pública usa IDs reais do backend para os dois formatos.
      await captain.goto('/')
      await expect(captain.locator(`a[href="/campeonatos/${tournamentId}"]`)).toBeVisible()
      const publicItems = await captain.locator('article h2').allTextContents()
      expect(publicItems).toContain(tournamentName)
      expect(captainNick).toContain('capitao')
    }
    await captain.goto('/')
    await expect(captain.getByRole('link', { name: /Ver detalhes/ })).toHaveCount(tournamentIds.length)
    expect(consoleErrors).toEqual([])
    expect(events.some((event) => event.kind === 'response' && event.path === '/api/auth/login' && event.status === 401)).toBe(true)
    expect(events.some((event) => event.kind === 'request' && String(event.path).includes('/registrations') && event.authorizationPresent === true)).toBe(true)
  } finally {
    await testInfo.attach('network-sanitized.json', { body: JSON.stringify(events, null, 2), contentType: 'application/json' })
    await Promise.all(contexts.map((context) => context.close().catch(() => undefined)))
  }
})

import { test, expect } from '@playwright/test'

test('capitão edita a própria equipe pela interface; jogador comum não vê ação de edição', async ({ browser }) => {
  const suffix = Date.now().toString(36)
  const captainContext = await browser.newContext()
  const playerContext = await browser.newContext()
  try {
    const captain = await captainContext.newPage()
    await captain.goto('/login')
    await captain.getByRole('button', { name: 'Cadastrar', exact: true }).click()
    const inputs = captain.locator('input[placeholder="Seu nick nos jogos"]')
    await inputs.nth(0).fill('Capitão Team')
    await inputs.nth(1).fill(`captain_${suffix}`)
    await captain.locator('input[type="email"]').fill(`captain_${suffix}@e2e.example.com`)
    await captain.locator('input[type="password"]').fill('ArenaHub-Test-Only-2026')
    await captain.getByRole('button', { name: 'Concluir Registo' }).click()
    await expect(captain).toHaveURL(/\/atleta/)
    await captain.goto('/atleta/equipes')
    const teamName = `Team edit ${suffix}`
    await captain.getByPlaceholder('Nome da equipe').fill(teamName)
    await captain.getByRole('button', { name: 'Criar equipe e assumir capitania' }).click()
    await expect(captain.getByRole('button', { name: 'Editar equipe' })).toBeVisible()
    await captain.getByRole('button', { name: 'Editar equipe' }).click()
    const editForm = captain.locator('form').last()
    await editForm.locator('input').nth(2).fill('Alterada pelo capitão via UI')
    await editForm.getByRole('button').first().click()
    await expect(captain.getByText('Alterada pelo capitão via UI')).toBeVisible()
    await expect(captain.evaluate(() => Boolean(localStorage.getItem('arenahub:session')))).resolves.toBe(true)

    await captain.reload()
    await captain.getByRole('button', { name: new RegExp(teamName) }).click()
    await expect(captain.getByText('Alterada pelo capitão via UI')).toBeVisible()
    await expect(captain.getByText(/Capitão/).first()).toBeVisible()

    const player = await playerContext.newPage()
    await player.goto('/login')
    await player.getByRole('button', { name: 'Cadastrar', exact: true }).click()
    const playerInputs = player.locator('input[placeholder="Seu nick nos jogos"]')
    await playerInputs.nth(0).fill('Atleta Team')
    await playerInputs.nth(1).fill(`player_${suffix}`)
    await player.locator('input[type="email"]').fill(`player_${suffix}@e2e.example.com`)
    await player.locator('input[type="password"]').fill('ArenaHub-Test-Only-2026')
    await player.getByRole('button', { name: 'Concluir Registo' }).click()
    await expect(player).toHaveURL(/\/atleta/)
    await player.goto('/atleta/equipes')
    await expect(player.getByRole('button', { name: 'Editar equipe' })).toHaveCount(0)
    const captainToken = await captain.evaluate(() => (JSON.parse(localStorage.getItem('arenahub:session') || '{}') as { token: string }).token)
    const captainTeams = await captain.request.get('/api/me/teams', { headers: { Authorization: `Bearer ${captainToken}` } })
    const teamId = (await captainTeams.json() as Array<{ id: number; nome: string }>).find((team) => team.nome === teamName)?.id
    expect(teamId).toBeDefined()
    const playerToken = await player.evaluate(() => (JSON.parse(localStorage.getItem('arenahub:session') || '{}') as { token: string }).token)
    expect(playerToken).toBeTruthy()
    const playerIdentity = await player.request.get('/api/users/me', {
      headers: { Authorization: `Bearer ${playerToken}` },
    })
    expect(playerIdentity.status(), await playerIdentity.text()).toBe(200)
    const forbiddenUpdate = await player.request.put(`/api/teams/${teamId}`, {
      headers: { Authorization: `Bearer ${playerToken}` },
      data: { descricao: 'Tentativa de terceiro' },
    })
    expect(forbiddenUpdate.status()).toBe(403)
    await expect(player.evaluate(() => Boolean(localStorage.getItem('arenahub:session')))).resolves.toBe(true)
  } finally {
    await captainContext.close()
    await playerContext.close()
  }
})

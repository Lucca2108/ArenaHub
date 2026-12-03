import { test, expect } from '@playwright/test'

test('rotas públicas e perfil mantêm conteúdo legível em desktop e mobile', async ({ page }) => {
  const nickname = `view_${Date.now().toString(36)}`
  const viewports = [{ width: 1440, height: 900 }, { width: 390, height: 844 }]
  await page.goto('/login')
  for (const viewport of viewports) {
    await page.setViewportSize(viewport)
    await expect(page.getByRole('heading', { name: 'Aceder à sua conta' })).toBeVisible()
    expect(await page.evaluate(() => document.documentElement.scrollWidth), 'login horizontal overflow').toBeLessThanOrEqual(viewport.width)
    await page.screenshot({ path: `../docs/evidence/screenshots/${viewport.width}-login.png`, fullPage: true })
    await page.getByRole('button', { name: 'Cadastrar', exact: true }).click()
    await expect(page.getByRole('heading', { name: 'Criar Nova Conta' })).toBeVisible()
    expect(await page.evaluate(() => document.documentElement.scrollWidth), 'cadastro horizontal overflow').toBeLessThanOrEqual(viewport.width)
    await page.screenshot({ path: `../docs/evidence/screenshots/${viewport.width}-cadastro.png`, fullPage: true })
    await page.getByRole('button', { name: 'Entrar', exact: true }).click()
  }
  await page.getByRole('button', { name: 'Cadastrar', exact: true }).click()
  const nicknameInputs = page.locator('input[placeholder="Seu nick nos jogos"]')
  await nicknameInputs.nth(0).fill('Atleta Responsivo')
  await nicknameInputs.nth(1).fill(nickname)
  await page.locator('input[type="email"]').fill(`${nickname}@e2e.example.com`)
  await page.locator('input[type="password"]').fill('ArenaHub-Test-Only-2026')
  await page.getByRole('button', { name: 'Concluir Registo' }).click()
  await expect(page).toHaveURL(/\/atleta/)

  for (const viewport of viewports) {
    await page.setViewportSize(viewport)
    for (const route of ['/atleta', '/atleta/equipes', '/atleta/campeonatos', '/atleta/partidas', '/atleta/notificacoes', '/atleta/perfil']) {
      await page.goto(route)
      await expect(page.locator('main')).toBeVisible()
      if (route === '/atleta') {
        await expect(page.getByText('Suas equipes')).toBeVisible()
        await expect(page.getByText(/Carregando seu painel/)).toHaveCount(0)
      }
      if (route === '/atleta/notificacoes') await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
      const width = await page.evaluate(() => document.documentElement.scrollWidth)
      expect(width, `${route} em ${viewport.width}px`).toBeLessThanOrEqual(viewport.width)
      if (route === '/atleta/perfil') await expect(page.getByText('Estatísticas da equipe')).toBeVisible()
      await page.screenshot({ path: `../docs/evidence/screenshots/${viewport.width}-${route.replaceAll('/', '_') || 'home'}.png`, fullPage: true })
    }
  }
})

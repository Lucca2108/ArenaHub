import { test, expect } from '@playwright/test'

const password = 'ArenaHub-Test-Only-2026'

test('login recusado informa erro; falha 401 do serviço não apaga sessão salva', async ({ page }) => {
  const nickname = `auth_${Date.now().toString(36)}`
  await page.goto('/login')
  await page.locator('input[type="email"]').fill(`${nickname}@e2e.example.com`)
  await page.locator('input[type="password"]').fill('wrong-password')
  await page.getByRole('button', { name: 'Entrar na Arena' }).click()
  await expect(page.locator('form p[role="alert"]')).toBeVisible()
  expect(await page.evaluate(() => localStorage.getItem('arenahub:session'))).toBeNull()

  await page.getByRole('button', { name: 'Cadastrar', exact: true }).click()
  const nicknameInputs = page.locator('input[placeholder="Seu nick nos jogos"]')
  await nicknameInputs.nth(0).fill('Atleta Auth')
  await nicknameInputs.nth(1).fill(nickname)
  await page.locator('input[type="email"]').fill(`${nickname}@e2e.example.com`)
  await page.locator('input[type="password"]').fill(password)
  await page.getByRole('button', { name: 'Concluir Registo' }).click()
  await expect(page).toHaveURL(/\/atleta/)
  const saved = await page.evaluate(() => localStorage.getItem('arenahub:session'))
  expect(saved).toBeTruthy()

  await page.evaluate(() => {
    const session = JSON.parse(localStorage.getItem('arenahub:session') || '{}')
    localStorage.setItem('arenahub:session', JSON.stringify({ ...session, token: 'invalid-test-token' }))
  })
  await page.goto('/atleta/equipes')
  await expect(page).toHaveURL(/\/login/)
  await expect(page.locator('p[role="status"]')).toContainText('sessão não é mais válida')
  expect(await page.evaluate(() => localStorage.getItem('arenahub:session'))).toBeNull()
  await page.locator('input[type="email"]').fill(`${nickname}@e2e.example.com`)
  await page.locator('input[type="password"]').fill(password)
  await page.getByRole('button', { name: 'Entrar na Arena' }).click()
  await expect(page).toHaveURL(/\/atleta/)
  await page.goto('/atleta/equipes')
  await expect(page.getByRole('heading', { name: 'Minhas equipes' })).toBeVisible()
  await expect(page.locator('main p[role="alert"]')).toHaveCount(0)
  expect(await page.evaluate(() => Boolean(localStorage.getItem('arenahub:session')))).toBe(true)
})

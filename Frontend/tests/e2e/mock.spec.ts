import { test, expect } from '@playwright/test'

test('modo Mock exibe dados demonstrativos, navegação válida e sessão própria', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByText('Modo demonstração: dados locais simulados.')).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Campeonatos em Destaque' })).toBeVisible()
  const detailLink = page.locator('article').first().getByRole('link', { name: /Ver detalhes/ })
  const href = await detailLink.getAttribute('href')
  expect(href).toMatch(/^\/campeonatos\/\d+$/)
  await detailLink.click()
  await expect(page).toHaveURL(new RegExp(`${href}$`))

  await page.goto('/admin/login')
  await page.getByRole('button', { name: 'Preencher' }).click()
  await page.getByRole('button', { name: 'Entrar na arena' }).click()
  await expect(page).toHaveURL(/\/admin\/?$/)
  const session = await page.evaluate(() => JSON.parse(localStorage.getItem('arenahub:session') || '{}')) as { token?: string }
  expect(session.token).toMatch(/^token-demo-/)
  await expect(page.getByText('Modo demo · dados locais')).toBeVisible()
})

test('HEADER-20 modo Mock autentica atleta, mostra o Hub e mantém dados coerentes', async ({ page }) => {
  const nickname = `mock_header_${Date.now().toString(36)}`
  await page.goto('/login#cadastro')
  await expect(page.getByRole('heading', { name: 'Criar Nova Conta' })).toBeVisible()
  await page.locator('input[placeholder="Seu nick nos jogos"]').nth(0).fill('Atleta Mock')
  await page.locator('input[placeholder="Seu nick nos jogos"]').nth(1).fill(nickname)
  await page.locator('input[type="email"]').fill(`${nickname}@mock.example.com`)
  await page.locator('input[type="password"]').fill('ArenaHub-Mock-Only-2026')
  await page.getByRole('button', { name: 'Concluir Registo' }).click()
  await expect(page).toHaveURL(/\/atleta/)
  await expect(page.getByTestId('header-athlete-hub')).toBeVisible()
  await page.goto('/hub')
  await expect(page).toHaveURL(/\/atleta$/)
  await expect(page.getByText('Você ainda não participa de uma equipe.')).toBeVisible()
  await expect(page.getByText('Shadow Gaming', { exact: true })).toHaveCount(0)
  await expect(page.getByText('Apex Red', { exact: true })).toHaveCount(0)
})

'use client'

import Link from 'next/link'
import { usePathname, useRouter } from 'next/navigation'
import { useAuth } from '@/context/AuthContext'
import { BrandMark } from './BrandMark'

const publicLinks = [
  { href: '/', label: 'Início' },
  { href: '/campeonatos', label: 'Campeonatos' },
  { href: '/jogos', label: 'Jogos' },
  { href: '/times', label: 'Times' },
]

export function PublicHeader() {
  const { user, carregado, logout } = useAuth()
  const router = useRouter()
  const pathname = usePathname()

  function encerrarSessao() {
    logout()
    router.replace('/login')
  }

  return (
    <header className="public-header" data-testid="public-header" aria-busy={!carregado}>
      <div className="public-header__brand">
        <BrandMark />
        <nav className="public-header__nav" aria-label="Navegação principal">
          {publicLinks.map(({ href, label }) => (
            <Link key={href} href={href} aria-current={pathname === href ? 'page' : undefined}>
              {label}
            </Link>
          ))}
          {carregado && user?.role === 'jogador' && (
            <Link href="/atleta" data-testid="header-athlete-hub" aria-current={pathname.startsWith('/atleta') ? 'page' : undefined}>
              Hub do Jogador
            </Link>
          )}
          {carregado && user?.role === 'organizador' && (
            <Link href="/admin" data-testid="header-organizer-panel" aria-current={pathname.startsWith('/admin') ? 'page' : undefined}>
              Painel do Organizador
            </Link>
          )}
        </nav>
      </div>

      <div className="public-header__account">
        {carregado && !user && (
          <>
            <Link href="/login" data-testid="header-login">Entrar</Link>
            <Link href="/login#cadastro" className="public-header__signup" data-testid="header-signup">Criar conta</Link>
          </>
        )}
        {carregado && user && (
          <button type="button" onClick={encerrarSessao} data-testid="header-logout">
            Sair da Conta
          </button>
        )}
      </div>
    </header>
  )
}

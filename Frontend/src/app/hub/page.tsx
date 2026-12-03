'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { useAuth } from '@/context/AuthContext'

/** Compatibility route for old Hub bookmarks; the former page used fake, hard-coded data. */
export default function LegacyHubRedirect() {
  const { user, carregado } = useAuth()
  const router = useRouter()

  useEffect(() => {
    if (!carregado) return
    if (!user) router.replace('/login')
    else router.replace(user.role === 'organizador' ? '/admin' : '/atleta')
  }, [carregado, user, router])

  return <main role="status" aria-live="polite" style={{ minHeight: '100vh', display: 'grid', placeItems: 'center', background: '#0b0e14', color: '#cbd5e1' }}>Verificando sua sessão…</main>
}

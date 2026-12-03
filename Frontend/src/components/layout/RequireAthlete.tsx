'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { useAuth } from '@/context/AuthContext'

export function RequireAthlete({ children }: { children: React.ReactNode }) {
  const { user, carregado } = useAuth()
  const router = useRouter()
  useEffect(() => {
    if (carregado && !user) router.replace('/login')
    else if (carregado && user && user.role !== 'jogador') router.replace(user.role === 'organizador' ? '/admin' : '/login')
  }, [carregado, user, router])
  if (!carregado || !user || user.role !== 'jogador') return null
  return children
}

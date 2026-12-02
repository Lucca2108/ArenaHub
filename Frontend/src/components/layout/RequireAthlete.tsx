'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { useAuth } from '@/context/AuthContext'

export function RequireAthlete({ children }: { children: React.ReactNode }) {
  const { user, carregado } = useAuth()
  const router = useRouter()
  useEffect(() => {
    if (carregado && !user) router.replace('/login')
    else if (carregado && user?.role === 'organizador') router.replace('/admin')
  }, [carregado, user, router])
  if (!carregado || !user || user.role === 'organizador') return null
  return children
}

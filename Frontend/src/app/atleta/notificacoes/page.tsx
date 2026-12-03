'use client'

import Link from 'next/link'
import { useEffect, useState } from 'react'
import { api } from '@/services/api'
import type { Notification } from '@/types'

export default function NotificationsPage() {
  const [items, setItems] = useState<Notification[]>([])
  const [error, setError] = useState('')
  async function refresh() { try { setItems(await api.athlete.notifications()) } catch (e) { setError(e instanceof Error ? e.message : 'Falha ao carregar notificações.') } }
  useEffect(() => { void refresh(); const timer = setInterval(() => void refresh(), 30000); return () => clearInterval(timer) }, [])
  return <main style={{ minHeight: '100vh', background: '#0b0e14', color: '#f8fafc', padding: 28 }}><div style={{ maxWidth: 900, margin: 'auto' }}><Link href="/atleta" style={{ color: '#a78bfa' }}>← Painel</Link><h1>Notificações</h1><button onClick={async () => { await api.athlete.markAllNotificationsRead(); await refresh() }}>Marcar todas como lidas</button>{error && <p role="alert">{error}</p>}{items.length ? items.map((n) => <article key={n.id} style={{ background: '#121824', border: '1px solid #1e293b', borderRadius: 12, padding: 18, margin: '12px 0', opacity: n.is_read ? .65 : 1 }}><h2>{n.title}</h2><p>{n.message}</p><small>{n.created_at ? new Date(n.created_at).toLocaleString() : ''}</small>{!n.is_read && <button onClick={async () => { await api.athlete.markNotificationRead(n.id); await refresh() }}>Marcar como lida</button>}</article>) : <p>Você ainda não recebeu notificações.</p>}</div></main>
}

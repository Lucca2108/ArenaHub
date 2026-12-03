'use client'

import Link from 'next/link'
import { useEffect, useState } from 'react'
import { api } from '@/services/api'
import { useAuth } from '@/context/AuthContext'
import type { Registration, Team, Tournament } from '@/types'

export default function AthleteTournamentsPage() {
  const { user } = useAuth()
  const [tournaments, setTournaments] = useState<Tournament[]>([])
  const [teams, setTeams] = useState<Team[]>([])
  const [registrations, setRegistrations] = useState<Registration[]>([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  async function refresh() {
    setLoading(true); setError('')
    try { const [t, tm, r] = await Promise.all([api.tournaments.list(), api.athlete.myTeams(), api.athlete.myRegistrations()]); setTournaments(t); setTeams(tm); setRegistrations(r) }
    catch (e) { setError(e instanceof Error ? e.message : 'Falha ao carregar campeonatos.') }
    finally { setLoading(false) }
  }
  useEffect(() => { void refresh() }, [])
  const box: React.CSSProperties = { background: '#121824', border: '1px solid #1e293b', borderRadius: 14, padding: 20 }
  return <main style={{ minHeight: '100vh', background: '#0b0e14', color: '#f8fafc', padding: 28 }}><div style={{ maxWidth: 1100, margin: 'auto' }}>
    <Link href="/atleta" style={{ color: '#a78bfa' }}>← Painel</Link><h1>Explorar campeonatos</h1>{error && <p role="alert" style={{ color: '#fb7185' }}>{error}</p>}{loading && <p>Carregando…</p>}
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit,minmax(min(100%,320px),1fr))', gap: 16 }}>{tournaments.map((t) => <article key={t.id} style={box}>
      <h2>{t.nome}</h2><p>{t.jogo} · {t.formato === 'eliminatoria' ? 'Eliminação' : 'Pontos corridos'} · {t.status}</p><p>{t.descricao}</p><p>Vagas: {t.team_ids.length}/{t.max_equipes}</p><Link href={`/campeonatos/${t.id}`} style={{ color: '#a78bfa' }}>Detalhes públicos →</Link>
      {teams.map((team) => {
        const registration = registrations.find((r) => r.tournament_id === t.id && r.team_id === team.id)
        return <div key={team.id} style={{ borderTop: '1px solid #263244', paddingTop: 10, marginTop: 10, display: 'flex', justifyContent: 'space-between', gap: 8 }}><span>{team.nome}</span>{registration ? <strong>{registration.status}</strong> : t.status === 'INSCRICOES_ABERTAS' && team.capitao_id === user?.id && <button onClick={async () => { try { await api.athlete.registerTeam(t.id, team.id); await refresh() } catch (e) { setError(e instanceof Error ? e.message : 'Falha na inscrição.') } }}>Solicitar inscrição</button>}</div>
      })}
    </article>)}</div>
  </div></main>
}

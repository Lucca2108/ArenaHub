'use client'

import Link from 'next/link'
import { useEffect, useState } from 'react'
import { api } from '@/services/api'
import type { Match, Team, Tournament } from '@/types'

export default function AthleteMatchesPage() {
  const [matches, setMatches] = useState<Match[]>([])
  const [teams, setTeams] = useState<Team[]>([])
  const [tournaments, setTournaments] = useState<Tournament[]>([])
  const [error, setError] = useState('')
  useEffect(() => { Promise.all([api.athlete.myMatches(), api.athlete.myTeams(), api.tournaments.list()]).then(([m, tm, t]) => { setMatches(m); setTeams(tm); setTournaments(t) }).catch((e) => setError(e.message || 'Falha ao carregar partidas.')) }, [])
  const name = (id: number) => teams.find((t) => t.id === id)?.nome || `Equipe ${id}`
  return <main style={{ minHeight: '100vh', background: '#0b0e14', color: '#f8fafc', padding: 28 }}><div style={{ maxWidth: 1000, margin: 'auto' }}><Link href="/atleta" style={{ color: '#a78bfa' }}>← Painel</Link><h1>Minhas partidas</h1>{error && <p role="alert">{error}</p>}{matches.length ? matches.map((m) => <article key={m.id} style={{ background: '#121824', border: '1px solid #1e293b', borderRadius: 12, padding: 18, margin: '12px 0' }}><h2>{name(m.team_a_id)} {m.status === 'FINALIZADO' ? `${m.score_a} × ${m.score_b}` : '×'} {m.team_b_id ? name(m.team_b_id) : 'Bye'}</h2><p>{tournaments.find((t) => t.id === m.tournament_id)?.nome} · Rodada {m.rodada} · {m.status}</p><p>{m.data_hora ? new Date(m.data_hora).toLocaleString() : 'Horário a definir'}</p><Link href={`/campeonatos/${m.tournament_id}`}>Ver campeonato</Link></article>) : <p>Nenhuma partida vinculada às suas equipes.</p>}</div></main>
}

'use client'

import Link from 'next/link'
import { useEffect, useState } from 'react'
import { api } from '@/services/api'
import type { User } from '@/types'
import { findChampion } from '@/utils/standings'

export default function AthleteProfilePage() {
  const [user, setUser] = useState<User | null>(null)
  const [nome, setNome] = useState('')
  const [nickname, setNickname] = useState('')
  const [message, setMessage] = useState('')
  const [stats, setStats] = useState({ matches: 0, wins: 0, losses: 0, draws: 0, titles: 0, history: 0 })
  useEffect(() => {
    api.athlete.me().then((u) => { setUser(u); setNome(u.nome); setNickname(u.nickname || '') }).catch((e) => setMessage(e.message))
    void Promise.all([api.athlete.myTeams(), api.athlete.myMatches(), api.athlete.myRegistrations()]).then(async ([teams, matches, history]) => {
      const ownIds = new Set(teams.map((team) => team.id))
      const played = matches.filter((match) => match.status === 'FINALIZADO' && match.team_b_id !== null)
      const wins = played.filter((m) => (ownIds.has(m.team_a_id) && m.score_a > m.score_b) || (ownIds.has(m.team_b_id!) && m.score_b > m.score_a)).length
      const draws = played.filter((m) => m.score_a === m.score_b).length
      const titles = await Promise.all(history.filter((r) => r.status === 'approved').map(async (r) => {
        const [tournament, tournamentMatches] = await Promise.all([api.tournaments.get(r.tournament_id), api.matches.list(r.tournament_id)])
        return findChampion(tournament, tournamentMatches) === r.team_id ? 1 : 0
      }))
      setStats({ matches: played.length, wins, losses: played.length - wins - draws, draws, titles: titles.reduce<number>((sum, value) => sum + value, 0), history: history.length })
    }).catch((e) => setMessage(e instanceof Error ? e.message : 'Não foi possível calcular as estatísticas.'))
  }, [])
  return <main style={{ minHeight: '100vh', background: '#0b0e14', color: '#f8fafc', padding: 28 }}><div style={{ maxWidth: 700, margin: 'auto' }}><Link href="/atleta" style={{ color: '#a78bfa' }}>← Painel</Link><h1>Perfil do atleta</h1><h2>Estatísticas da equipe</h2><p>Dados agregados das equipes das quais você participa; não representam desempenho individual.</p><section style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit,minmax(130px,1fr))', gap: 10, marginBottom: 18 }}>{[['Partidas', stats.matches], ['Vitórias', stats.wins], ['Derrotas', stats.losses], ['Empates', stats.draws], ['Títulos', stats.titles], ['Participações', stats.history]].map(([label, value]) => <div key={label} style={{ background: '#121824', border: '1px solid #1e293b', borderRadius: 12, padding: 14 }}><strong>{value}</strong><p>{label}</p></div>)}</section><p>Taxa de vitória: {stats.matches ? Math.round(stats.wins / stats.matches * 100) : 0}%</p><form style={{ display: 'grid', gap: 12, background: '#121824', padding: 22, borderRadius: 14 }} onSubmit={async (e) => { e.preventDefault(); try { const updated = await api.athlete.updateProfile({ nome, nickname }); setUser(updated); setMessage('Perfil atualizado.') } catch (error) { setMessage(error instanceof Error ? error.message : 'Falha ao salvar.') } }}><label>Nome<input required value={nome} onChange={(e) => setNome(e.target.value)} /></label><label>Nickname<input required minLength={2} maxLength={32} value={nickname} onChange={(e) => setNickname(e.target.value)} /></label><p>E-mail: {user?.email}</p><button>Salvar perfil</button>{message && <p role="status">{message}</p>}</form></div></main>
}

'use client'

import Link from 'next/link'
import { useEffect, useState } from 'react'
import { Bell, CalendarDays, Shield, Trophy, Users } from 'lucide-react'
import { useAuth } from '@/context/AuthContext'
import { api } from '@/services/api'
import type { Match, Notification, Registration, Team, TeamInvite, Tournament } from '@/types'

const card: React.CSSProperties = { background: '#121824', border: '1px solid #1e293b', borderRadius: 16, padding: 22 }
const linkStyle: React.CSSProperties = { color: '#a78bfa', textDecoration: 'none', fontWeight: 700 }

export default function AthleteDashboard() {
  const { user } = useAuth()
  const [teams, setTeams] = useState<Team[]>([])
  const [matches, setMatches] = useState<Match[]>([])
  const [registrations, setRegistrations] = useState<Registration[]>([])
  const [invites, setInvites] = useState<TeamInvite[]>([])
  const [notifications, setNotifications] = useState<Notification[]>([])
  const [tournaments, setTournaments] = useState<Tournament[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function refresh() {
    setLoading(true); setError('')
    try {
      const [t, m, r, i, n, c] = await Promise.all([api.athlete.myTeams(), api.athlete.myMatches(), api.athlete.myRegistrations(), api.athlete.myInvites(), api.athlete.notifications(), api.tournaments.list()])
      setTeams(t); setMatches(m); setRegistrations(r); setInvites(i); setNotifications(n); setTournaments(c)
    } catch (e) { setError(e instanceof Error ? e.message : 'Não foi possível carregar seu painel.') }
    finally { setLoading(false) }
  }
  useEffect(() => { void refresh() }, [])

  const teamNames = new Map(teams.map((t) => [t.id, t.nome]))
  const tournamentNames = new Map(tournaments.map((t) => [t.id, t.nome]))
  const proximas = matches.filter((m) => m.status !== 'FINALIZADO').sort((a, b) => (a.data_hora || '').localeCompare(b.data_hora || '')).slice(0, 4)
  const recentes = matches.filter((m) => m.status === 'FINALIZADO').slice(-3).reverse()

  return <main style={{ minHeight: '100vh', background: '#0b0e14', color: '#f8fafc', padding: '28px clamp(16px, 4vw, 56px)' }}>
    <header style={{ maxWidth: 1200, margin: '0 auto 28px', display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: 16 }}>
      <div><p style={{ color: '#a78bfa', textTransform: 'uppercase', letterSpacing: 2, fontSize: 11, fontWeight: 800 }}>ArenaHub · área do atleta</p><h1 style={{ margin: '6px 0', fontSize: 30 }}>Olá, {user?.nickname || user?.nome || 'atleta'}</h1><p style={{ color: '#94a3b8', margin: 0 }}>Suas equipes, inscrições e próximas partidas em um só lugar.</p></div>
      <nav style={{ display: 'flex', gap: 16, flexWrap: 'wrap' }}><Link style={linkStyle} href="/atleta/equipes">Minhas equipes</Link><Link style={linkStyle} href="/atleta/campeonatos">Campeonatos</Link><Link style={linkStyle} href="/atleta/perfil">Perfil</Link><Link style={linkStyle} href="/atleta/notificacoes"><Bell size={16} /> Notificações{notifications.filter((n) => !n.is_read).length ? ` (${notifications.filter((n) => !n.is_read).length})` : ''}</Link></nav>
    </header>
    <section style={{ maxWidth: 1200, margin: '0 auto' }}>
      {error && <div role="alert" style={{ ...card, borderColor: '#fb7185', marginBottom: 16 }}>{error} <button onClick={() => void refresh()}>Tentar novamente</button></div>}
      {loading ? <div style={card}>Carregando seu painel…</div> : <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 340px), 1fr))', gap: 18 }}>
        <section style={card}><h2><Shield size={18} /> Suas equipes</h2>{teams.length ? teams.map((team) => <p key={team.id}><Link style={linkStyle} href="/atleta/equipes">[{team.tag}] {team.nome}</Link> · {team.capitao_id === user?.id ? 'Capitão' : 'Jogador'}</p>) : <p style={{ color: '#94a3b8' }}>Você ainda não participa de uma equipe.</p>}<Link style={linkStyle} href="/atleta/equipes">Gerenciar equipes →</Link></section>
        <section style={card}><h2><CalendarDays size={18} /> Próximas partidas</h2>{proximas.length ? proximas.map((m) => <p key={m.id}>{teamNames.get(m.team_a_id) || 'Equipe'} × {m.team_b_id ? teamNames.get(m.team_b_id) || 'Adversário' : 'A definir'} · {m.data_hora ? new Date(m.data_hora).toLocaleString() : 'A agendar'}</p>) : <p style={{ color: '#94a3b8' }}>Nenhuma partida agendada.</p>}<Link style={linkStyle} href="/atleta/partidas">Ver partidas →</Link></section>
        <section style={card}><h2><Trophy size={18} /> Inscrições</h2>{registrations.length ? registrations.map((r) => <p key={`${r.tournament_id}-${r.team_id}`}>{teamNames.get(r.team_id) || 'Equipe'} · {tournamentNames.get(r.tournament_id) || 'Campeonato'} · <strong>{r.status}</strong></p>) : <p style={{ color: '#94a3b8' }}>Nenhuma inscrição no momento.</p>}<Link style={linkStyle} href="/atleta/campeonatos">Explorar campeonatos →</Link></section>
        <section style={card}><h2><Users size={18} /> Convites pendentes</h2>{invites.length ? invites.map((invite) => <div key={invite.id} style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}><span>{invite.team_name}</span><button onClick={async () => { await api.athlete.respondInvite(invite.id, 'accepted'); await refresh() }}>Aceitar</button><button onClick={async () => { await api.athlete.respondInvite(invite.id, 'rejected'); await refresh() }}>Recusar</button></div>) : <p style={{ color: '#94a3b8' }}>Você não tem convites pendentes.</p>}</section>
        <section style={card}><h2>Resultados recentes</h2>{recentes.length ? recentes.map((m) => <p key={m.id}>{teamNames.get(m.team_a_id) || 'Equipe'} {m.score_a} × {m.score_b} {teamNames.get(m.team_b_id || 0) || 'Adversário'}</p>) : <p style={{ color: '#94a3b8' }}>Os resultados das suas partidas aparecerão aqui.</p>}</section>
        <section style={card}><h2><Bell size={18} /> Notificações recentes</h2>{notifications.slice(0, 3).map((n) => <p key={n.id} style={{ opacity: n.is_read ? .65 : 1 }}>{n.title}: {n.message}</p>)}{!notifications.length && <p style={{ color: '#94a3b8' }}>Sem notificações novas.</p>}<Link style={linkStyle} href="/atleta/notificacoes">Abrir notificações →</Link></section>
      </div>}
    </section>
  </main>
}

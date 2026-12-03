'use client'

import Link from 'next/link'
import { useEffect, useState } from 'react'
import { api } from '@/services/api'
import { useAuth } from '@/context/AuthContext'
import type { Team, TeamInvite, TeamMember, User } from '@/types'

export default function AthleteTeamsPage() {
  const { user } = useAuth()
  const [teams, setTeams] = useState<Team[]>([])
  const [selected, setSelected] = useState<Team | null>(null)
  const [invites, setInvites] = useState<TeamInvite[]>([])
  const [incoming, setIncoming] = useState<TeamInvite[]>([])
  const [players, setPlayers] = useState<Pick<User, 'id' | 'nome' | 'nickname'>[]>([])
  const [form, setForm] = useState({ nome: '', tag: '', cor: '#00f0ff', descricao: '' })
  const [teamEdit, setTeamEdit] = useState({ nome: '', tag: '', descricao: '' })
  const [editingTeam, setEditingTeam] = useState(false)
  const [query, setQuery] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  async function refresh() {
    setLoading(true)
    try { const [mine, received] = await Promise.all([api.athlete.myTeams(), api.athlete.myInvites()]); setTeams(mine); setIncoming(received) }
    catch (e) { setError(e instanceof Error ? e.message : 'Falha ao carregar equipes.') }
    finally { setLoading(false) }
  }
  useEffect(() => { void refresh() }, [])

  async function openTeam(team: Team) {
    setError('')
    try {
      const details = await api.athlete.teamMembers(team.id); setSelected(details)
      setInvites(team.capitao_id === user?.id ? await api.athlete.teamInvites(team.id) : [])
    } catch (e) { setError(e instanceof Error ? e.message : 'Não foi possível abrir a equipe.') }
  }
  async function createTeam(event: React.FormEvent) {
    event.preventDefault(); setError('')
    try { const team = await api.teams.create({ ...form, capitao: user?.nickname || user?.nome || '', jogadores: [] }); setForm({ nome: '', tag: '', cor: '#00f0ff', descricao: '' }); await refresh(); await openTeam(team) }
    catch (e) { setError(e instanceof Error ? e.message : 'Não foi possível criar a equipe.') }
  }
  async function saveTeam(event: React.FormEvent) {
    event.preventDefault()
    if (!selected) return
    try {
      await api.athlete.updateTeam(selected.id, teamEdit)
      setEditingTeam(false)
      await refresh()
      const updated = await api.athlete.teamMembers(selected.id)
      setSelected(updated)
      setInvites(updated.capitao_id === user?.id ? await api.athlete.teamInvites(updated.id) : [])
    } catch (e) { setError(e instanceof Error ? e.message : 'Falha ao editar equipe.') }
  }
  async function searchPlayers() {
    try { setPlayers(await api.athlete.searchPlayers(query)) }
    catch (e) { setError(e instanceof Error ? e.message : 'Falha na pesquisa.') }
  }
  async function invite(playerId: number) {
    if (!selected) return
    try { await api.athlete.invite(selected.id, playerId); setPlayers((all) => all.filter((p) => p.id !== playerId)); setInvites(await api.athlete.teamInvites(selected.id)) }
    catch (e) { setError(e instanceof Error ? e.message : 'Não foi possível enviar o convite.') }
  }
  async function update(action: () => Promise<unknown>) { try { await action(); await refresh(); if (selected) await openTeam(selected) } catch (e) { setError(e instanceof Error ? e.message : 'Não foi possível atualizar a equipe.') } }

  const box: React.CSSProperties = { background: '#121824', border: '1px solid #1e293b', borderRadius: 14, padding: 18 }
  const button: React.CSSProperties = { background: '#7c3aed', color: 'white', border: 0, borderRadius: 8, padding: '9px 13px', cursor: 'pointer' }
  return <main className="athlete-teams" style={{ minHeight: '100vh', background: '#0b0e14', color: '#f8fafc', padding: 28 }}>
    <div style={{ maxWidth: 1100, margin: 'auto' }}>
      <Link href="/atleta" style={{ color: '#a78bfa' }}>← Painel</Link><h1>Minhas equipes</h1>
      {error && <p role="alert" style={{ color: '#fb7185' }}>{error}</p>}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit,minmax(min(100%,320px),1fr))', gap: 16 }}>
        <section className="team-create-card" style={box}><h2>Criar equipe</h2><form onSubmit={createTeam} style={{ display: 'grid', gap: 10 }}>
          <input required minLength={2} placeholder="Nome da equipe" value={form.nome} onChange={(e) => setForm({ ...form, nome: e.target.value })} />
          <input maxLength={8} placeholder="Tag (opcional)" value={form.tag} onChange={(e) => setForm({ ...form, tag: e.target.value })} />
          <input placeholder="Descrição (opcional)" value={form.descricao} onChange={(e) => setForm({ ...form, descricao: e.target.value })} />
          <label>Cor <input type="color" value={form.cor} onChange={(e) => setForm({ ...form, cor: e.target.value })} /></label>
          <button style={button}>Criar equipe e assumir capitania</button>
        </form></section>
        <section style={box}><h2>Convites recebidos</h2>{incoming.length ? incoming.map((invite) => <p key={invite.id}>{invite.team_name} <button style={button} onClick={() => void update(() => api.athlete.respondInvite(invite.id, 'accepted'))}>Aceitar</button> <button onClick={() => void update(() => api.athlete.respondInvite(invite.id, 'rejected'))}>Recusar</button></p>) : <p style={{ color: '#94a3b8' }}>Nenhum convite pendente.</p>}</section>
        <section style={box}><h2>Equipes</h2>{loading ? <p>Carregando…</p> : teams.length ? teams.map((team) => <p key={team.id}><button style={{ ...button, background: team.cor }} onClick={() => void openTeam(team)}>[{team.tag}] {team.nome}</button> <span style={{ color: '#94a3b8' }}>{team.capitao_id === user?.id ? 'Capitão' : 'Jogador'}</span></p>) : <p style={{ color: '#94a3b8' }}>Você ainda não participa de uma equipe.</p>}</section>
      </div>
      {selected && <section style={{ ...box, marginTop: 18 }}><h2>[{selected.tag}] {selected.nome}</h2><p>{selected.descricao || 'Sem descrição'} · capitão: {selected.capitao || '—'}</p>
        {selected.capitao_id === user?.id && !editingTeam && <button style={button} onClick={() => { setTeamEdit({ nome: selected.nome, tag: selected.tag || '', descricao: selected.descricao || '' }); setEditingTeam(true) }}>Editar equipe</button>}
        {editingTeam && <form onSubmit={saveTeam} style={{ display: 'grid', gap: 10, marginTop: 12 }}><label>Nome<input required minLength={2} value={teamEdit.nome} onChange={(e) => setTeamEdit({ ...teamEdit, nome: e.target.value })} /></label><label>Tag<input maxLength={8} value={teamEdit.tag} onChange={(e) => setTeamEdit({ ...teamEdit, tag: e.target.value })} /></label><label>{'Descri\u00e7\u00e3o'}<input value={teamEdit.descricao} onChange={(e) => setTeamEdit({ ...teamEdit, descricao: e.target.value })} /></label><div><button style={button}>{'Salvar altera\u00e7\u00f5es'}</button> <button type="button" onClick={() => setEditingTeam(false)}>Cancelar</button></div></form>}
        <h3>Titulares e reservas</h3>{(selected.members || []).map((member: TeamMember) => <div key={member.id} style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap', borderTop: '1px solid #263244', padding: '10px 0' }}>
          <span>{member.nickname || member.nome} · {member.role === 'captain' ? 'Capitão' : member.position === 'starter' ? 'Titular' : 'Reserva'}</span>
          {selected.capitao_id === user?.id && member.role !== 'captain' && <><select value={member.position} onChange={(e) => void update(() => api.athlete.setMemberPosition(selected.id, member.user_id, e.target.value as 'starter' | 'reserve'))}><option value="starter">Titular</option><option value="reserve">Reserva</option></select><button onClick={() => void update(() => api.athlete.removeMember(selected.id, member.user_id))}>Remover</button><button onClick={() => void update(() => api.athlete.transferCaptain(selected.id, member.user_id))}>Transferir capitania</button></>}
        </div>)}
        {selected.capitao_id === user?.id && <><h3>Convidar atleta</h3><div style={{ display: 'flex', gap: 8 }}><input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Pesquisar nickname" /><button style={button} onClick={() => void searchPlayers()}>Pesquisar</button></div><button onClick={() => void navigator.clipboard.writeText(`${window.location.origin}/login`)}>Copiar link de cadastro</button>{players.map((p) => <p key={p.id}>{p.nickname} · {p.nome} <button onClick={() => void invite(p.id)}>Convidar</button></p>)}<h3>Convites pendentes</h3>{invites.map((i) => <p key={i.id}>{i.team_name} · <button onClick={() => void update(() => api.athlete.respondInvite(i.id, 'cancelled'))}>Cancelar convite</button></p>)}</>}
      </section>}
    </div>
  </main>
}

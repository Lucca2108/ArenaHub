'use client'

import Link from 'next/link'
import { useParams } from 'next/navigation'
import { useEffect, useMemo, useState } from 'react'
import { Background } from '@/components/layout/Background'
import { PublicHeader } from '@/components/layout/PublicHeader'
import { api } from '@/services/api'
import type { Match, Team, Tournament } from '@/types'
import { computeStandings } from '@/utils/standings'

type Tab = 'geral' | 'partidas' | 'equipes' | 'classificacao'

export default function CampeonatoDetalhesPage() {
  const params = useParams<{ id: string }>()
  const tournamentId = Number(params.id)
  const [campeonato, setCampeonato] = useState<Tournament | null>(null)
  const [partidas, setPartidas] = useState<Match[]>([])
  const [equipes, setEquipes] = useState<Team[]>([])
  const [aba, setAba] = useState<Tab>('geral')
  const [erro, setErro] = useState('')
  const [carregando, setCarregando] = useState(true)

  useEffect(() => {
    let ativo = true
    if (!Number.isInteger(tournamentId) || tournamentId < 1) {
      setErro('Campeonato não encontrado.')
      setCarregando(false)
      return
    }
    Promise.all([api.tournaments.get(tournamentId), api.matches.list(tournamentId), api.teams.list()])
      .then(([t, m, teams]) => {
        if (!ativo) return
        setCampeonato(t)
        setPartidas(m)
        setEquipes(teams.filter((team) => t.team_ids.includes(team.id)))
      })
      .catch((error: unknown) => {
        if (ativo) setErro(error instanceof Error ? error.message : 'Não foi possível carregar o campeonato.')
      })
      .finally(() => { if (ativo) setCarregando(false) })
    return () => { ativo = false }
  }, [tournamentId])

  const porId = useMemo(() => new Map(equipes.map((e) => [e.id, e])), [equipes])
  const status = campeonato?.status === 'INSCRICOES_ABERTAS' ? 'Inscrições abertas' : campeonato?.status === 'EM_ANDAMENTO' ? 'Em andamento' : 'Finalizado'
  const formato = campeonato?.formato === 'eliminatoria' ? 'Eliminatória' : 'Pontos corridos'
  const data = campeonato?.data_inicio ? new Date(campeonato.data_inicio).toLocaleString('pt-BR') : 'A definir'
  const classificacao = campeonato ? computeStandings(campeonato.team_ids, partidas) : []

  return (
    <div style={{ position: 'relative', minHeight: '100vh', background: '#0b0e14', color: '#f8fafc' }}>
      <div style={{ position: 'fixed', inset: 0, zIndex: 0, pointerEvents: 'none' }}><Background /></div>
      <div style={{ position: 'relative', zIndex: 1 }}>
        <PublicHeader />
        <main style={{ maxWidth: 1100, margin: '0 auto', padding: '32px 24px 56px' }}>
          <Link href="/campeonatos" style={{ color: '#a78bfa' }}>← Campeonatos</Link>
          {carregando && <p role="status" style={{ color: '#94a3b8', marginTop: 20 }}>Carregando campeonato...</p>}
          {erro && <p role="alert" style={{ color: '#fb7185', marginTop: 20 }}>{erro}</p>}
          {!carregando && !erro && campeonato && <>
            <section style={{ background: '#121824', border: '1px solid #1e293b', borderRadius: 18, padding: 28, marginTop: 20 }}>
              <p style={{ color: '#c084fc', fontWeight: 800 }}>{status} · {campeonato.jogo}</p>
              <h1 style={{ fontSize: 30, fontWeight: 900 }}>{campeonato.nome}</h1>
              <p style={{ color: '#94a3b8' }}>{campeonato.descricao || 'Sem descrição cadastrada.'}</p>
              <div style={{ display: 'flex', gap: 28, flexWrap: 'wrap', borderTop: '1px solid #263244', marginTop: 22, paddingTop: 18, color: '#cbd5e1' }}>
                <span>Formato: {formato}</span><span>Início: {data}</span><span>Equipes: {campeonato.team_ids.length}/{campeonato.max_equipes}</span><span>Premiação: {campeonato.premiacao || 'A definir'}</span>
              </div>
            </section>
            <nav aria-label="Seções do campeonato" style={{ display: 'flex', gap: 10, flexWrap: 'wrap', margin: '24px 0 14px' }}>
              <button type="button" aria-pressed={aba === 'geral'} onClick={() => setAba('geral')}>Visão geral</button>
              <button type="button" aria-pressed={aba === 'partidas'} onClick={() => setAba('partidas')}>Chaveamento e partidas ({partidas.length})</button>
              <button type="button" aria-pressed={aba === 'equipes'} onClick={() => setAba('equipes')}>Equipes inscritas ({equipes.length})</button>
              {campeonato.formato === 'pontos_corridos' && partidas.length > 0 && <button type="button" aria-pressed={aba === 'classificacao'} onClick={() => setAba('classificacao')}>Classificação</button>}
            </nav>
            <section style={{ background: '#121824', border: '1px solid #1e293b', borderRadius: 14, padding: 22 }}>
              {aba === 'geral' && <><h2>Sobre o campeonato</h2><p style={{ color: '#94a3b8' }}>{campeonato.descricao || 'O organizador ainda não adicionou uma descrição.'}</p><p>{formato} · {status}</p></>}
              {aba === 'partidas' && <><h2>Partidas e chaveamento</h2>{partidas.length === 0 ? <p style={{ color: '#94a3b8' }}>As partidas ainda não foram geradas.</p> : partidas.map((m) => {
                const a = porId.get(m.team_a_id)?.nome || `Equipe ${m.team_a_id}`
                const b = m.team_b_id === null ? 'Folga' : porId.get(m.team_b_id)?.nome || `Equipe ${m.team_b_id}`
                return <article key={m.id} style={{ borderTop: '1px solid #263244', padding: '14px 0' }}><strong>Rodada {m.rodada}</strong><p>{a} {m.status === 'FINALIZADO' ? `${m.score_a} × ${m.score_b}` : 'vs'} {b}</p><span style={{ color: '#94a3b8' }}>{m.status}{m.data_hora ? ` · ${new Date(m.data_hora).toLocaleString('pt-BR')}` : ''}</span></article>
              })}</>}
              {aba === 'equipes' && <><h2>Equipes aprovadas</h2>{equipes.length === 0 ? <p style={{ color: '#94a3b8' }}>Nenhuma equipe aprovada até o momento.</p> : equipes.map((team) => <p key={team.id} style={{ borderTop: '1px solid #263244', padding: '12px 0' }}>[{team.tag}] {team.nome}</p>)}</>}
              {aba === 'classificacao' && <><h2>Classificação</h2><div className="standings-scroll" style={{ overflowX: 'auto' }}><table style={{ minWidth: 680, width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}><thead><tr>{['Equipe', 'Pts', 'V', 'E', 'D', 'Feitos', 'Sofridos', 'Saldo'].map((label) => <th key={label} style={{ padding: 10, borderBottom: '1px solid #263244' }}>{label}</th>)}</tr></thead><tbody>{classificacao.map((row, index) => <tr key={row.team_id}><td style={{ padding: 10, borderBottom: '1px solid #263244' }}>{index + 1}. {porId.get(row.team_id)?.nome || `Equipe ${row.team_id}`}</td><td style={{ padding: 10 }}>{row.pts}</td><td style={{ padding: 10 }}>{row.v}</td><td style={{ padding: 10 }}>{row.e}</td><td style={{ padding: 10 }}>{row.d}</td><td style={{ padding: 10 }}>{row.pro}</td><td style={{ padding: 10 }}>{row.contra}</td><td style={{ padding: 10 }}>{row.pro - row.contra > 0 ? `+${row.pro - row.contra}` : row.pro - row.contra}</td></tr>)}</tbody></table></div><p className="standings-scroll-hint">Deslize horizontalmente para ver todos os critérios da classificação.</p></>}
            </section>
          </>}
        </main>
      </div>
    </div>
  )
}

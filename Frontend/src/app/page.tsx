'use client'

import { useEffect, useMemo, useState } from 'react'
import Link from 'next/link'
import { Background } from '@/components/layout/Background'
import { PublicHeader } from '@/components/layout/PublicHeader'
import { api } from '@/services/api'
import { IS_MOCK } from '@/services/config'
import type { Tournament } from '@/types'

export default function PublicHome() {
  const [campeonatos, setCampeonatos] = useState<Tournament[]>([])
  const [busca, setBusca] = useState('')
  const [erro, setErro] = useState('')
  const [carregando, setCarregando] = useState(true)

  useEffect(() => {
    let ativo = true
    api.tournaments.list()
      .then((items) => { if (ativo) setCampeonatos(items) })
      .catch((error: unknown) => {
        if (ativo) setErro(error instanceof Error ? error.message : 'Não foi possível carregar os campeonatos.')
      })
      .finally(() => { if (ativo) setCarregando(false) })
    return () => { ativo = false }
  }, [])

  const filtrados = useMemo(() => campeonatos.filter((item) =>
    `${item.nome} ${item.jogo}`.toLowerCase().includes(busca.toLowerCase())
  ), [campeonatos, busca])

  return (
    <div style={{ position: 'relative', minHeight: '100vh', background: '#0b0e14', color: '#f8fafc' }}>
      <div style={{ position: 'fixed', inset: 0, zIndex: 0, pointerEvents: 'none' }}><Background /></div>
      <div style={{ position: 'relative', zIndex: 1, minHeight: '100vh' }}>
        <PublicHeader />

        <main style={{ maxWidth: 1300, width: '100%', margin: '0 auto', padding: '48px 32px 64px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'end', gap: 24, flexWrap: 'wrap', marginBottom: 28 }}>
            <div>
              <p style={{ color: '#06b6d4', fontSize: 11, fontWeight: 800, letterSpacing: 2 }}>— COMPETIÇÕES</p>
              <h1 style={{ fontSize: 30, fontWeight: 900, margin: '8px 0' }}>Campeonatos em Destaque</h1>
              <p style={{ color: '#94a3b8' }}>Explore torneios, consulte regulamentos e acompanhe partidas.</p>
              {IS_MOCK && <p style={{ color: '#fbbf24', fontSize: 12, marginTop: 8 }}>Modo demonstração: dados locais simulados.</p>}
            </div>
            <input aria-label="Pesquisar campeonato ou jogo" placeholder="Pesquisar campeonato ou jogo..." value={busca} onChange={(event) => setBusca(event.target.value)} style={{ width: 'min(100%, 320px)', color: '#fff', background: '#121824', border: '1px solid #1e293b', borderRadius: 10, padding: '11px 14px' }} />
          </div>

          {erro && <p role="alert" style={{ color: '#fb7185' }}>{erro}</p>}
          {carregando && <p role="status" style={{ color: '#94a3b8' }}>Carregando campeonatos...</p>}
          {!carregando && !erro && filtrados.length === 0 && <p style={{ color: '#94a3b8' }}>Nenhum campeonato disponível no momento.</p>}

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(min(100%, 340px), 1fr))', gap: 22 }}>
            {filtrados.map((camp) => (
              <article key={camp.id} style={{ background: '#121824', border: '1px solid #1e293b', borderRadius: 16, padding: 24, boxShadow: '0 8px 20px rgba(0,0,0,.35)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', gap: 12, color: '#c084fc', fontSize: 11, fontWeight: 800 }}>
                  <span>{camp.status === 'INSCRICOES_ABERTAS' ? 'INSCRIÇÕES ABERTAS' : camp.status === 'EM_ANDAMENTO' ? 'EM ANDAMENTO' : 'FINALIZADO'}</span>
                  <span style={{ color: '#94a3b8' }}>{camp.jogo}</span>
                </div>
                <h2 style={{ color: '#fff', fontSize: 20, margin: '18px 0 6px' }}>{camp.nome}</h2>
                <p style={{ color: '#94a3b8', minHeight: 42 }}>{camp.descricao || 'Detalhes do campeonato disponíveis na página do torneio.'}</p>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 16, borderTop: '1px solid #1e293b', paddingTop: 16, marginTop: 18 }}>
                  <span style={{ color: '#34d399', fontWeight: 700 }}>{camp.premiacao || 'Premiação a definir'}</span>
                  <Link href={`/campeonatos/${camp.id}`} style={{ color: '#fff', background: '#7c3aed', padding: '9px 14px', borderRadius: 9, textDecoration: 'none', fontSize: 12, fontWeight: 800 }}>Ver detalhes →</Link>
                </div>
              </article>
            ))}
          </div>
        </main>
      </div>
    </div>
  )
}

// =====================================================================
// TIPOS DO SISTEMA
// Descrevem o "formato" de cada dado. Se usarmos um campo que não existe
// ou do tipo errado, o TypeScript avisa antes mesmo de rodar o código.
// Os nomes dos campos seguem o backend (Backend/app/models.py).
// =====================================================================

// "|" quer dizer "um desses valores"
export type TournamentStatus = 'INSCRICOES_ABERTAS' | 'EM_ANDAMENTO' | 'FINALIZADO'
export type MatchStatus = 'AGENDADO' | 'EM_ANDAMENTO' | 'FINALIZADO'
export type Formato = 'pontos_corridos' | 'eliminatoria'

export interface User {
  id: number
  nome: string
  email: string
  role: string
  nickname?: string | null
  avatar_url?: string | null
}

// O que fica salvo depois do login
export interface Session {
  token: string
  user: User
}

export interface Team {
  id: number
  nome: string
  tag: string // sigla, ex.: "NXW"
  cor: string // cor do escudo, ex.: "#00f0ff"
  capitao: string
  jogadores: string[] // lista de nicks
  capitao_id?: number // "?" = campo opcional
  descricao?: string | null
  logo_url?: string | null
  members?: TeamMember[]
}

export interface TeamMember {
  id: number
  team_id?: number
  user_id: number
  nome: string
  nickname?: string | null
  role: 'captain' | 'player'
  position: 'starter' | 'reserve'
  status: 'active' | 'inactive'
}

export interface TeamInvite {
  id: number
  team_id: number
  team_name: string
  invited_user_id: number
  invited_by: number
  status: string
  created_at?: string | null
}

export interface Registration {
  tournament_id: number
  team_id: number
  status: 'pending' | 'approved' | 'rejected' | 'withdrawn'
  registered_at?: string | null
  rejection_reason?: string | null
}

export interface Notification {
  id: number
  user_id?: number
  title: string
  message: string
  type: string
  reference_type?: string | null
  reference_id?: number | null
  is_read: boolean
  created_at?: string | null
}

export interface Tournament {
  id: number
  nome: string
  descricao: string
  jogo: string
  formato: Formato
  status: TournamentStatus
  data_inicio: string | null
  data_fim: string | null
  max_equipes: number
  premiacao: string
  team_ids: number[] // ids das equipes inscritas
  organizador_id?: number
  created_at?: string
}

export interface Match {
  id: number
  tournament_id: number
  rodada: number
  team_a_id: number
  team_b_id: number | null // null = "bye" (time avançou sem adversário)
  score_a: number
  score_b: number
  status: MatchStatus
  data_hora: string | null
}

// ---------- Dados que os formulários enviam ----------

export interface LoginInput {
  email: string
  senha: string
}

export interface RegisterInput {
  nome: string
  nickname?: string
  email: string
  senha: string
}

export interface TournamentInput {
  nome: string
  jogo: string
  formato: Formato
  descricao: string
  data_inicio: string | null
  data_fim: string | null
  max_equipes: number
  premiacao: string
  status?: TournamentStatus
}

export interface TeamInput {
  nome: string
  tag: string
  cor: string
  capitao: string
  jogadores: string[]
}

export interface ResultInput {
  score_a: number
  score_b: number
  finalizar: boolean // false = placar parcial | true = encerra a partida
}

// Um confronto antes de virar partida (usado para gerar a tabela)
export interface Confronto {
  rodada: number
  team_a_id: number
  team_b_id: number | null
}

// ---------- Funções de comunicação com o backend ----------
// mockApi.ts e httpApi.ts seguem esta mesma interface,
// por isso as telas funcionam igual com qualquer um dos dois.

export interface Api {
  auth: {
    login(dados: LoginInput): Promise<Session>
    register(dados: RegisterInput): Promise<User>
  }
  tournaments: {
    list(): Promise<Tournament[]>
    get(id: number): Promise<Tournament>
    create(dados: TournamentInput): Promise<Tournament>
    update(id: number, dados: TournamentInput): Promise<Tournament>
    remove(id: number): Promise<void>
    enrollTeams(id: number, teamIds: number[]): Promise<void>
    registrations(id: number): Promise<Registration[]>
    decideRegistration(tournamentId: number, teamId: number, status: 'approved' | 'rejected', rejection_reason?: string): Promise<Registration>
    removeTeam(id: number, teamId: number): Promise<void>
    generateMatches(id: number): Promise<void>
    nextRound(id: number): Promise<void>
  }
  teams: {
    list(): Promise<Team[]>
    create(dados: TeamInput): Promise<Team>
    update(id: number, dados: TeamInput): Promise<Team>
    remove(id: number): Promise<void>
  }
  matches: {
    list(tournamentId?: number): Promise<Match[]>
    schedule(id: number, dataHora: string | null): Promise<Match>
    start(id: number): Promise<Match>
    saveResult(id: number, placar: ResultInput): Promise<Match>
  }
  athlete: {
    me(): Promise<User>
    updateProfile(data: { nome?: string; nickname?: string; avatar_url?: string | null }): Promise<User>
    searchPlayers(q: string): Promise<Pick<User, 'id' | 'nome' | 'nickname' | 'avatar_url'>[]>
    myTeams(): Promise<Team[]>
    teamMembers(id: number): Promise<Team>
    updateTeam(id: number, data: Partial<TeamInput> & { descricao?: string; logo_url?: string | null }): Promise<Team>
    invite(teamId: number, userId: number): Promise<TeamInvite>
    teamInvites(teamId: number): Promise<TeamInvite[]>
    myInvites(): Promise<TeamInvite[]>
    respondInvite(id: number, status: 'accepted' | 'rejected' | 'cancelled'): Promise<TeamInvite>
    setMemberPosition(teamId: number, userId: number, position: 'starter' | 'reserve'): Promise<Team>
    removeMember(teamId: number, userId: number): Promise<void>
    transferCaptain(teamId: number, userId: number): Promise<Team>
    registerTeam(tournamentId: number, teamId: number): Promise<Registration>
    myRegistrations(): Promise<Registration[]>
    myMatches(): Promise<Match[]>
    notifications(): Promise<Notification[]>
    markNotificationRead(id: number): Promise<Notification>
    markAllNotificationsRead(): Promise<void>
  }
  resetDemo: (() => Promise<void>) | null // só existe no modo demo
}

from datetime import datetime
import enum

from sqlalchemy import JSON, CheckConstraint, Column, DateTime, ForeignKey, Index, Integer, String, Table, Text, text, and_, func
from sqlalchemy.orm import relationship

from .database import Base


class UserRole(str, enum.Enum):
    ORGANIZADOR = "organizador"
    JOGADOR = "jogador"
    PUBLICO = "publico"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String, nullable=False)
    nickname = Column(String(32), nullable=True)
    email = Column(String, unique=True, index=True, nullable=False)
    senha_hash = Column(String, nullable=False)
    role = Column(String, default=UserRole.JOGADOR)
    avatar_url = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


Index("uq_users_nickname_lower", func.lower(User.nickname), unique=True)


# Associação N:N entre campeonatos e equipes (equipes inscritas)
tournament_teams = Table(
    "tournament_teams",
    Base.metadata,
    Column("tournament_id", Integer, ForeignKey("tournaments.id", ondelete="CASCADE"), primary_key=True),
    Column("team_id", Integer, ForeignKey("teams.id", ondelete="CASCADE"), primary_key=True),
    Column("status", String(16), nullable=False, default="approved", server_default="approved"),
    Column("registered_at", DateTime, default=datetime.utcnow),
    Column("decided_at", DateTime, nullable=True),
    Column("decided_by", Integer, ForeignKey("users.id"), nullable=True),
    Column("rejection_reason", Text, nullable=True),
    Index("ix_tournament_teams_team_id", "team_id"),
    Index("ix_tournament_teams_status", "tournament_id", "status"),
)


class Team(Base):
    __tablename__ = "teams"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String, unique=True, nullable=False)
    tag = Column(String(8), nullable=False, default="", server_default="")
    descricao = Column(Text, nullable=True)
    logo_url = Column(String, nullable=True)
    cor = Column(String(16), nullable=False, default="#00f0ff", server_default="#00f0ff")
    capitao = Column(String, nullable=False, default="", server_default="")  # nick do capitão
    jogadores = Column(JSON, nullable=False, default=list, server_default=text("'[]'"))  # lista de nicks
    capitao_id = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)

    tournaments = relationship(
        "Tournament",
        secondary=tournament_teams,
        primaryjoin=id == tournament_teams.c.team_id,
        secondaryjoin="and_(Tournament.id == tournament_teams.c.tournament_id, tournament_teams.c.status == 'approved')",
        viewonly=True,
    )
    members = relationship("TeamMember", back_populates="team", cascade="all, delete-orphan")


class Tournament(Base):
    __tablename__ = "tournaments"
    __table_args__ = (
        CheckConstraint("formato IN ('pontos_corridos', 'eliminatoria')", name="ck_tournaments_formato"),
        CheckConstraint("status IN ('INSCRICOES_ABERTAS', 'EM_ANDAMENTO', 'FINALIZADO')", name="ck_tournaments_status"),
        CheckConstraint("max_equipes >= 2", name="ck_tournaments_max_equipes"),
    )

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String, nullable=False)
    jogo = Column(String, nullable=False, default="Outro", server_default="Outro")
    formato = Column(String, nullable=False, default="pontos_corridos", server_default="pontos_corridos")  # pontos_corridos | eliminatoria
    descricao = Column(String, nullable=True)
    status = Column(String, nullable=False, default="INSCRICOES_ABERTAS", server_default="INSCRICOES_ABERTAS")  # INSCRICOES_ABERTAS | EM_ANDAMENTO | FINALIZADO
    data_inicio = Column(DateTime, nullable=True)
    data_fim = Column(DateTime, nullable=True)
    max_equipes = Column(Integer, nullable=False, default=8, server_default="8")
    premiacao = Column(String, nullable=True)
    organizador_id = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)

    matches = relationship("Match", back_populates="tournament", cascade="all, delete-orphan")
    teams = relationship(
        "Team",
        secondary=tournament_teams,
        primaryjoin=id == tournament_teams.c.tournament_id,
        secondaryjoin=and_(tournament_teams.c.team_id == Team.id, tournament_teams.c.status == "approved"),
        viewonly=False,
    )

    @property
    def team_ids(self) -> list[int]:
        """Ids das equipes inscritas (campo `team_ids` do contrato do frontend)."""
        return sorted(team.id for team in self.teams)


class TeamMember(Base):
    __tablename__ = "team_members"
    __table_args__ = (
        CheckConstraint("role IN ('captain', 'player')", name="ck_team_members_role"),
        CheckConstraint("position IN ('starter', 'reserve')", name="ck_team_members_position"),
        CheckConstraint("status IN ('active', 'inactive')", name="ck_team_members_status"),
        Index("uq_team_members_active_captain", "team_id", unique=True, sqlite_where=text("role = 'captain' AND status = 'active'"), postgresql_where=text("role = 'captain' AND status = 'active'")),
    )

    id = Column(Integer, primary_key=True)
    team_id = Column(Integer, ForeignKey("teams.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(16), nullable=False, default="player", server_default="player")
    position = Column(String(16), nullable=False, default="starter", server_default="starter")
    status = Column(String(16), nullable=False, default="active", server_default="active")
    joined_at = Column(DateTime, default=datetime.utcnow)

    team = relationship("Team", back_populates="members")
    user = relationship("User")


Index("uq_team_members_team_user", TeamMember.team_id, TeamMember.user_id, unique=True)


class TeamInvite(Base):
    __tablename__ = "team_invites"
    __table_args__ = (
        CheckConstraint("status IN ('pending', 'accepted', 'rejected', 'cancelled', 'expired')", name="ck_team_invites_status"),
        Index("uq_team_invites_pending", "team_id", "invited_user_id", unique=True, sqlite_where=text("status = 'pending'"), postgresql_where=text("status = 'pending'")),
    )

    id = Column(Integer, primary_key=True)
    team_id = Column(Integer, ForeignKey("teams.id", ondelete="CASCADE"), nullable=False)
    invited_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    invited_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    status = Column(String(16), nullable=False, default="pending", server_default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)
    responded_at = Column(DateTime, nullable=True)

    team = relationship("Team")
    invited_user = relationship("User", foreign_keys=[invited_user_id])
    inviter = relationship("User", foreign_keys=[invited_by])


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(160), nullable=False)
    message = Column(Text, nullable=False)
    type = Column(String(40), nullable=False, default="general", server_default="general")
    reference_type = Column(String(40), nullable=True)
    reference_id = Column(Integer, nullable=True)
    is_read = Column(Integer, nullable=False, default=0, server_default="0")
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User")


class Match(Base):
    __tablename__ = "matches"
    __table_args__ = (
        CheckConstraint("rodada >= 1", name="ck_matches_rodada"),
        Index("ix_matches_tournament_id_rodada", "tournament_id", "rodada"),
    )

    id = Column(Integer, primary_key=True, index=True)
    tournament_id = Column(Integer, ForeignKey("tournaments.id"))
    rodada = Column(Integer, nullable=False, default=1, server_default="1")
    team_a_id = Column(Integer, ForeignKey("teams.id"))
    team_b_id = Column(Integer, ForeignKey("teams.id"), nullable=True)  # None = "bye"
    score_a = Column(Integer, default=0)
    score_b = Column(Integer, default=0)
    status = Column(String, default="AGENDADO")  # AGENDADO, EM_ANDAMENTO, FINALIZADO
    data_hora = Column(DateTime, nullable=True)

    tournament = relationship("Tournament", back_populates="matches")

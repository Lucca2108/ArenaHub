import os
import re
from datetime import datetime
from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException, Response, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import bracket, models, schemas
from .auth import create_access_token, get_current_user, hash_password, require_organizer, verify_password
from .database import engine, get_db
from .test_safety import test_mode_enabled, validate_test_database

app = FastAPI(
    title="ArenaHub API",
    description="Backend para gerenciamento de campeonatos amadores de e-sports.",
    version="1.1.0",
)

# --- CORS ---
# Em desenvolvimento o Next.js repassa /api/* para cá (sem CORS), mas liberamos o front local
# para quem chamar o backend direto do navegador. Extra: CORS_ORIGINS=http://a.com,http://b.com
_default_origins = ["http://localhost:3000", "http://127.0.0.1:3000"]
_extra_origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_default_origins + _extra_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/_test/ready", include_in_schema=False)
def test_readiness(db: Session = Depends(get_db)):
    """Private readiness probe used by isolated local integration/E2E runs."""
    if not test_mode_enabled():
        raise HTTPException(status_code=404, detail="Not found")
    _, database_kind = validate_test_database()
    db.execute(text("SELECT 1"))
    return {"environment": "test", "database": database_kind, "ready": True}


@app.get("/_test/status/{status_code}", include_in_schema=False)
def test_status_probe(status_code: int, user: models.User = Depends(get_current_user)):
    """Exercise client error handling only in the disposable test environment."""
    if not test_mode_enabled():
        raise HTTPException(status_code=404, detail="Not found")
    if status_code not in {401, 403, 404, 409, 422, 500}:
        raise HTTPException(status_code=422, detail="Unsupported test status")
    raise HTTPException(status_code=status_code, detail=f"Test-only HTTP {status_code}")


# ============================================================
# Helpers
# ============================================================
def _get_tournament(db: Session, tournament_id: int) -> models.Tournament:
    tournament = db.get(models.Tournament, tournament_id)
    if not tournament:
        raise HTTPException(status_code=404, detail="Campeonato não encontrado.")
    return tournament


def _get_owned_tournament(db: Session, tournament_id: int, user: models.User) -> models.Tournament:
    tournament = _get_tournament(db, tournament_id)
    if tournament.organizador_id != user.id:
        raise HTTPException(status_code=403, detail="Apenas o organizador deste campeonato pode alterá-lo.")
    return tournament


def _get_team(db: Session, team_id: int) -> models.Team:
    team = db.get(models.Team, team_id)
    if not team:
        raise HTTPException(status_code=404, detail="Equipe não encontrada.")
    return team


def _get_match(db: Session, match_id: int) -> models.Match:
    match = db.get(models.Match, match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Partida não encontrada.")
    return match


def _tournament_matches(db: Session, tournament_id: int) -> list[models.Match]:
    return (
        db.query(models.Match)
        .filter(models.Match.tournament_id == tournament_id)
        .order_by(models.Match.rodada, models.Match.id)
        .all()
    )


def _has_matches(db: Session, tournament_id: int) -> bool:
    return db.query(models.Match.id).filter(models.Match.tournament_id == tournament_id).first() is not None


def _last_round(db: Session, tournament_id: int) -> int:
    return db.query(func.max(models.Match.rodada)).filter(models.Match.tournament_id == tournament_id).scalar() or 0


def _make_tag(nome: str) -> str:
    palavras = re.findall(r"[A-Za-z0-9]+", nome)
    if len(palavras) >= 2:
        tag = "".join(p[0] for p in palavras)
    else:
        tag = palavras[0] if palavras else ""
    return tag[:4].upper()


def _set_teams(db: Session, tournament: models.Tournament, team_ids: list[int]) -> None:
    """Define as equipes inscritas (valida existência, duplicatas e max_equipes)."""
    ids = list(dict.fromkeys(team_ids))
    teams = db.query(models.Team).filter(models.Team.id.in_(ids)).all() if ids else []
    encontrados = {t.id for t in teams}
    faltando = [i for i in ids if i not in encontrados]
    if faltando:
        raise HTTPException(status_code=404, detail=f"Equipe(s) não encontrada(s): {', '.join(map(str, faltando))}.")
    if len(ids) > tournament.max_equipes:
        raise HTTPException(status_code=422, detail=f"Limite de {tournament.max_equipes} equipes atingido.")
    tournament.teams = teams


def _create_matches(db: Session, tournament: models.Tournament, confrontos: list[bracket.Confronto]) -> list[models.Match]:
    criadas: list[models.Match] = []
    jogos_por_rodada: dict[int, int] = {}
    for c in confrontos:
        ordem = jogos_por_rodada.get(c.rodada, 0)
        jogos_por_rodada[c.rodada] = ordem + 1
        eh_bye = c.team_b_id is None  # time sem adversário avança direto
        match = models.Match(
            tournament_id=tournament.id,
            rodada=c.rodada,
            team_a_id=c.team_a_id,
            team_b_id=c.team_b_id,
            score_a=0,
            score_b=0,
            status="FINALIZADO" if eh_bye else "AGENDADO",
            data_hora=None if eh_bye else bracket.suggested_time(tournament.data_inicio, tournament.formato, c.rodada, ordem),
        )
        db.add(match)
        criadas.append(match)
        _notify_match_participants(db, match, "Nova partida", f"Uma nova partida foi criada em {tournament.nome}.", "match_created")
    return criadas


def _update_tournament_status(db: Session, tournament: models.Tournament) -> None:
    """Depois de cada resultado, vê se o campeonato terminou (mesma regra do mockApi.ts)."""
    partidas = _tournament_matches(db, tournament.id)
    if not partidas:
        return
    if tournament.formato == "pontos_corridos":
        tournament.status = "FINALIZADO" if all(m.status == "FINALIZADO" for m in partidas) else "EM_ANDAMENTO"
        return
    ultima = max(m.rodada for m in partidas)
    fase_atual = [m for m in partidas if m.rodada == ultima]
    eh_final = len(fase_atual) == 1 and fase_atual[0].team_b_id is not None
    tournament.status = "FINALIZADO" if eh_final and fase_atual[0].status == "FINALIZADO" else "EM_ANDAMENTO"


# ============================================================
# Saúde / raiz
# ============================================================
@app.get("/")
def read_root():
    return {"message": "ArenaHub API está rodando com sucesso!"}


@app.get("/health/db")
def database_health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001 - qualquer falha de conexão vira 503
        raise HTTPException(status_code=503, detail=f"Falha ao conectar ao banco: {exc.__class__.__name__}") from exc
    return {"status": "ok", "database": engine.url.get_backend_name()}


# ============================================================
# Autenticação / usuários
# ============================================================
@app.post("/auth/login", response_model=schemas.LoginResponse)
def login(credentials: schemas.LoginRequest, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(func.lower(models.User.email) == str(credentials.email).lower()).first()
    if not user or not verify_password(credentials.senha, user.senha_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="E-mail ou senha inválidos.")
    return {"access_token": create_access_token(user), "token_type": "bearer", "user": user}


# --- RF01: Cadastro de Usuários ---
@app.post("/users", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    email = str(user.email).strip().lower()
    nickname = (user.nickname or re.sub(r"[^A-Za-z0-9_.-]", "", email.split("@")[0])[:32] or "atleta").strip()
    if len(nickname) < 2:
        nickname = f"{nickname}1"
    if db.query(models.User).filter(func.lower(models.User.email) == email).first():
        raise HTTPException(status_code=400, detail="E-mail já cadastrado.")
    if db.query(models.User).filter(func.lower(models.User.nickname) == nickname.lower()).first():
        raise HTTPException(status_code=400, detail="Nickname já cadastrado.")

    new_user = models.User(nome=user.nome.strip(), nickname=nickname, email=email, senha_hash=hash_password(user.senha), role="jogador")
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


@app.get("/users/me", response_model=schemas.UserResponse)
def get_my_profile(user: models.User = Depends(get_current_user)):
    return user


@app.patch("/users/me", response_model=schemas.UserResponse)
def update_my_profile(payload: schemas.UserProfileUpdate, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    data = payload.model_dump(exclude_unset=True)
    if data.get("nickname"):
        nickname = data["nickname"].strip()
        duplicate = db.query(models.User.id).filter(func.lower(models.User.nickname) == nickname.lower(), models.User.id != user.id).first()
        if duplicate:
            raise HTTPException(status_code=409, detail="Nickname já cadastrado.")
        data["nickname"] = nickname
    for key, value in data.items():
        setattr(user, key, value.strip() if isinstance(value, str) else value)
    db.commit()
    db.refresh(user)
    return user


@app.get("/users/search")
def search_players(q: str, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    termo = q.strip()
    if len(termo) < 2:
        return []
    encontrados = db.query(models.User).filter(
        models.User.role == "jogador", func.lower(models.User.nickname).like(f"%{termo.lower()}%")
    ).order_by(models.User.nickname).limit(20).all()
    return [{"id": item.id, "nome": item.nome, "nickname": item.nickname, "avatar_url": item.avatar_url} for item in encontrados if item.id != user.id]


def _notify(db: Session, user_id: int, title: str, message: str, kind: str, ref_type: Optional[str] = None, ref_id: Optional[int] = None) -> None:
    db.add(models.Notification(user_id=user_id, title=title, message=message, type=kind, reference_type=ref_type, reference_id=ref_id))


def _notify_match_participants(db: Session, match: models.Match, title: str, message: str, kind: str) -> None:
    team_ids = [match.team_a_id] + ([match.team_b_id] if match.team_b_id else [])
    user_ids = {row[0] for row in db.query(models.TeamMember.user_id).filter(
        models.TeamMember.team_id.in_(team_ids), models.TeamMember.status == "active"
    ).all()}
    for user_id in user_ids:
        _notify(db, user_id, title, message, kind, "match", match.id)


def _require_captain(db: Session, team_id: int, user: models.User) -> models.Team:
    team = _get_team(db, team_id)
    member = db.query(models.TeamMember).filter_by(team_id=team_id, user_id=user.id, role="captain", status="active").first()
    if not member:
        raise HTTPException(status_code=403, detail="Apenas o capitão da equipe pode realizar esta ação.")
    return team


def _team_detail(team: models.Team) -> dict:
    members = sorted((m for m in team.members if m.status == "active"), key=lambda m: (m.role != "captain", m.position != "starter", m.joined_at or models.datetime.min))
    return {
        "id": team.id, "nome": team.nome, "tag": team.tag, "cor": team.cor,
        "descricao": team.descricao, "logo_url": team.logo_url, "capitao_id": team.capitao_id,
        "members": [{"id": m.id, "user_id": m.user_id, "nome": m.user.nome,
                     "nickname": m.user.nickname, "role": m.role, "position": m.position,
                     "status": m.status, "joined_at": m.joined_at} for m in members],
    }


@app.get("/me/teams", response_model=List[schemas.TeamResponse])
def list_my_teams(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    memberships = db.query(models.TeamMember).filter_by(user_id=user.id, status="active").all()
    return [m.team for m in memberships]


@app.get("/teams/{team_id}/members", response_model=schemas.TeamDetailResponse)
def list_team_members(team_id: int, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    team = _get_team(db, team_id)
    if team.capitao_id != user.id and not db.query(models.TeamMember.id).filter_by(team_id=team_id, user_id=user.id, status="active").first():
        raise HTTPException(status_code=403, detail="Apenas integrantes podem consultar o elenco.")
    return _team_detail(team)


@app.patch("/teams/{team_id}", response_model=schemas.TeamDetailResponse)
def update_my_team(team_id: int, payload: schemas.TeamUpdate, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    team = _require_captain(db, team_id, user)
    for key, value in payload.model_dump(exclude_unset=True).items():
        if key in {"jogadores", "capitao", "capitao_id"}:
            continue
        setattr(team, key, value.strip() if isinstance(value, str) else value)
    db.commit()
    db.refresh(team)
    return _team_detail(team)


@app.patch("/teams/{team_id}/members/{user_id}", response_model=schemas.TeamDetailResponse)
def update_member(team_id: int, user_id: int, payload: schemas.MemberPositionUpdate, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    _require_captain(db, team_id, user)
    membership = db.query(models.TeamMember).filter_by(team_id=team_id, user_id=user_id, status="active").first()
    if not membership:
        raise HTTPException(status_code=404, detail="Integrante não encontrado.")
    membership.position = payload.position
    db.commit()
    return _team_detail(_get_team(db, team_id))


@app.delete("/teams/{team_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(team_id: int, user_id: int, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    team = _require_captain(db, team_id, user)
    if user_id == team.capitao_id:
        raise HTTPException(status_code=409, detail="Transfira a capitania antes de sair da equipe.")
    membership = db.query(models.TeamMember).filter_by(team_id=team_id, user_id=user_id, status="active").first()
    if not membership:
        raise HTTPException(status_code=404, detail="Integrante não encontrado.")
    db.delete(membership)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post("/teams/{team_id}/transfer-captain", response_model=schemas.TeamDetailResponse)
def transfer_captain(team_id: int, payload: schemas.CaptainTransfer, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    team = _require_captain(db, team_id, user)
    new_id = payload.user_id
    successor = db.query(models.TeamMember).filter_by(team_id=team_id, user_id=new_id, status="active").first()
    if not successor:
        raise HTTPException(status_code=422, detail="O novo capitão precisa ser integrante ativo da equipe.")
    current = db.query(models.TeamMember).filter_by(team_id=team_id, user_id=user.id, role="captain", status="active").first()
    current.role = "player"
    db.flush()
    successor.role = "captain"
    team.capitao_id = successor.user_id
    team.capitao = successor.user.nickname or successor.user.nome
    db.commit()
    return _team_detail(team)


@app.post("/teams/{team_id}/invites", response_model=schemas.InviteResponse, status_code=status.HTTP_201_CREATED)
def create_invite(team_id: int, payload: schemas.InviteCreate, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    team = _require_captain(db, team_id, user)
    target = db.get(models.User, payload.invited_user_id)
    if not target or target.role != "jogador":
        raise HTTPException(status_code=404, detail="Atleta não encontrado.")
    if db.query(models.TeamMember.id).filter_by(team_id=team_id, user_id=target.id, status="active").first():
        raise HTTPException(status_code=409, detail="Este atleta já faz parte da equipe.")
    if db.query(models.TeamInvite.id).filter_by(team_id=team_id, invited_user_id=target.id, status="pending").first():
        raise HTTPException(status_code=409, detail="Já existe um convite pendente para este atleta.")
    invite = models.TeamInvite(team_id=team_id, invited_user_id=target.id, invited_by=user.id)
    db.add(invite)
    _notify(db, target.id, "Convite para equipe", f"{team.nome} convidou você para entrar na equipe.", "team_invite", "team", team.id)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Já existe um convite pendente para este atleta.") from exc
    db.refresh(invite)
    return {"id": invite.id, "team_id": team.id, "team_name": team.nome, "invited_user_id": invite.invited_user_id,
            "invited_by": invite.invited_by, "status": invite.status, "created_at": invite.created_at, "responded_at": invite.responded_at}


def _invite_dict(invite: models.TeamInvite) -> dict:
    return {"id": invite.id, "team_id": invite.team_id, "team_name": invite.team.nome, "invited_user_id": invite.invited_user_id,
            "invited_by": invite.invited_by, "status": invite.status, "created_at": invite.created_at, "responded_at": invite.responded_at}


@app.get("/teams/{team_id}/invites", response_model=List[schemas.InviteResponse])
def list_team_invites(team_id: int, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    _require_captain(db, team_id, user)
    return [_invite_dict(i) for i in db.query(models.TeamInvite).filter_by(team_id=team_id, status="pending").all()]


@app.get("/me/invites", response_model=List[schemas.InviteResponse])
def list_my_invites(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    invites = db.query(models.TeamInvite).filter_by(invited_user_id=user.id, status="pending").all()
    return [_invite_dict(i) for i in invites]


@app.patch("/invites/{invite_id}", response_model=schemas.InviteResponse)
def respond_invite(invite_id: int, payload: schemas.InviteUpdate, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    invite = db.get(models.TeamInvite, invite_id)
    if not invite:
        raise HTTPException(status_code=404, detail="Convite não encontrado.")
    if invite.status != "pending":
        raise HTTPException(status_code=409, detail="Este convite não está mais pendente.")
    if payload.status == "cancelled":
        _require_captain(db, invite.team_id, user)
    elif invite.invited_user_id != user.id:
        raise HTTPException(status_code=403, detail="Este convite pertence a outro atleta.")
    invite.status = payload.status
    invite.responded_at = datetime.utcnow()
    team = invite.team
    if payload.status == "accepted":
        if db.query(models.TeamMember.id).filter_by(team_id=team.id, user_id=user.id, status="active").first():
            raise HTTPException(status_code=409, detail="Você já faz parte desta equipe.")
        db.add(models.TeamMember(team_id=team.id, user_id=user.id, role="player", position="starter"))
        _notify(db, invite.invited_by, "Convite aceito", f"{user.nickname or user.nome} entrou em {team.nome}.", "team_invite_response", "team", team.id)
    _notify(db, invite.invited_user_id, "Convite atualizado", f"O convite para {team.nome} foi {payload.status}.", "team_invite_response", "team", team.id)
    db.commit()
    return _invite_dict(invite)


# ============================================================
# Equipes
# ============================================================
def _team_name_taken(db: Session, nome: str, ignore_id: Optional[int] = None) -> bool:
    query = db.query(models.Team.id).filter(func.lower(models.Team.nome) == nome.strip().lower())
    if ignore_id is not None:
        query = query.filter(models.Team.id != ignore_id)
    return query.first() is not None


def _commit_team(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as exc:  # corrida no índice único de nome
        db.rollback()
        raise HTTPException(status_code=400, detail="Já existe uma equipe com esse nome.") from exc


# --- RF02: Cadastro de Equipes ---
@app.post("/teams", response_model=schemas.TeamResponse, status_code=status.HTTP_201_CREATED)
def create_team(team: schemas.TeamCreate, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    nome = team.nome.strip()
    if _team_name_taken(db, nome):
        raise HTTPException(status_code=400, detail="Já existe uma equipe com esse nome.")
    if user.role not in {"organizador", "jogador"}:
        raise HTTPException(status_code=403, detail="Este perfil não pode criar equipes.")
    new_team = models.Team(
        nome=nome,
        tag=(team.tag or _make_tag(nome)).strip().upper(),
        cor=team.cor,
        capitao=(user.nickname or user.nome) if user.role == "jogador" else team.capitao,
        jogadores=team.jogadores if user.role == "organizador" else [],
        capitao_id=user.id,  # dono vem do JWT, não do corpo da requisição
        descricao=team.descricao,
        logo_url=team.logo_url,
    )
    db.add(new_team)
    db.flush()
    if user.role == "jogador":
        db.add(models.TeamMember(team_id=new_team.id, user_id=user.id, role="captain", position="starter"))
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail="Já existe uma equipe com esse nome ou vínculo inválido.") from exc
    db.refresh(new_team)
    return new_team


@app.get("/teams", response_model=List[schemas.TeamResponse])
def list_teams(db: Session = Depends(get_db)):
    teams = db.query(models.Team).order_by(func.lower(models.Team.nome)).all()
    # The legacy JSON list is not synchronized when a player accepts an invite.
    # Return the active membership roster so organizer screens show current members.
    result = []
    for team in teams:
        members = (
            db.query(models.User)
            .join(models.TeamMember, models.TeamMember.user_id == models.User.id)
            .filter(models.TeamMember.team_id == team.id, models.TeamMember.status == "active")
            .order_by(models.TeamMember.role.desc(), func.lower(models.User.nickname), func.lower(models.User.nome))
            .all()
        )
        result.append({
            "id": team.id, "nome": team.nome, "tag": team.tag, "cor": team.cor,
            "capitao": team.capitao, "capitao_id": team.capitao_id,
            "jogadores": [member.nickname or member.nome for member in members] or team.jogadores,
        })
    return result


@app.get("/teams/{team_id}", response_model=schemas.TeamResponse)
def get_team(team_id: int, db: Session = Depends(get_db)):
    return _get_team(db, team_id)


@app.put("/teams/{team_id}", response_model=schemas.TeamResponse)
def update_team(team_id: int, payload: schemas.TeamUpdate, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    team = _get_team(db, team_id)
    if team.capitao_id != user.id:
        raise HTTPException(status_code=403, detail="Apenas o capitão responsável pode alterar esta equipe.")
    data = payload.model_dump(exclude_unset=True)
    if data.get("nome") is not None:
        data["nome"] = data["nome"].strip()
        if _team_name_taken(db, data["nome"], ignore_id=team.id):
            raise HTTPException(status_code=400, detail="Já existe uma equipe com esse nome.")
    for campo, valor in data.items():
        if valor is None:
            continue
        setattr(team, campo, valor.strip().upper() if campo == "tag" else valor)
    _commit_team(db)
    db.refresh(team)
    return team


@app.delete("/teams/{team_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_team(team_id: int, db: Session = Depends(get_db), user: models.User = Depends(require_organizer)):
    team = _get_team(db, team_id)
    if team.capitao_id != user.id:
        raise HTTPException(status_code=403, detail="Apenas quem cadastrou a equipe pode excluí-la.")
    ja_jogou = (
        db.query(models.Match.id)
        .filter((models.Match.team_a_id == team.id) | (models.Match.team_b_id == team.id))
        .first()
    )
    if ja_jogou:
        raise HTTPException(status_code=409, detail="Essa equipe já tem partidas registradas e não pode ser excluída.")
    db.delete(team)  # também remove as linhas de tournament_teams
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ============================================================
# Campeonatos
# ============================================================
# --- RF02: Cadastro de Campeonatos ---
@app.post("/tournaments", response_model=schemas.TournamentResponse, status_code=status.HTTP_201_CREATED)
def create_tournament(payload: schemas.TournamentCreate, db: Session = Depends(get_db), user: models.User = Depends(require_organizer)):
    tournament = models.Tournament(
        nome=payload.nome.strip(),
        jogo=payload.jogo,
        formato=payload.formato,
        descricao=payload.descricao,
        status=payload.status,
        data_inicio=payload.data_inicio,
        data_fim=payload.data_fim,
        max_equipes=payload.max_equipes,
        premiacao=payload.premiacao,
        organizador_id=user.id,  # dono vem do JWT; payload.organizador_id é ignorado
    )
    if payload.team_ids:
        _set_teams(db, tournament, payload.team_ids)
    db.add(tournament)
    db.commit()
    db.refresh(tournament)
    return tournament


@app.get("/tournaments", response_model=List[schemas.TournamentResponse])
def list_tournaments(db: Session = Depends(get_db)):
    return db.query(models.Tournament).order_by(models.Tournament.id.desc()).all()


@app.get("/tournaments/{tournament_id}", response_model=schemas.TournamentResponse)
def get_tournament(tournament_id: int, db: Session = Depends(get_db)):
    return _get_tournament(db, tournament_id)


@app.put("/tournaments/{tournament_id}", response_model=schemas.TournamentResponse)
def update_tournament(
    tournament_id: int,
    payload: schemas.TournamentUpdate,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_organizer),
):
    tournament = _get_owned_tournament(db, tournament_id, user)
    data = payload.model_dump(exclude_unset=True)
    data.pop("organizador_id", None)  # nunca transfere a posse do campeonato
    team_ids = data.pop("team_ids", None)

    inscritas = len(set(team_ids)) if team_ids is not None else len(tournament.teams)
    novo_max = data.get("max_equipes") or tournament.max_equipes
    if novo_max < inscritas:
        raise HTTPException(status_code=422, detail=f"Já existem {inscritas} equipes inscritas; aumente o limite.")

    tem_partidas = _has_matches(db, tournament.id)
    if tem_partidas and data.get("formato") not in (None, tournament.formato):
        raise HTTPException(status_code=409, detail="Não dá para mudar o formato depois que as partidas foram geradas.")

    inicio = data["data_inicio"] if "data_inicio" in data else tournament.data_inicio
    fim = data["data_fim"] if "data_fim" in data else tournament.data_fim
    if inicio and fim and fim < inicio:
        raise HTTPException(status_code=422, detail="O fim não pode ser antes do início.")

    if team_ids is not None:
        if tem_partidas and set(team_ids) != set(tournament.team_ids):
            raise HTTPException(status_code=409, detail="As partidas já foram geradas; não dá para alterar as equipes.")
        if not tem_partidas:
            _set_teams(db, tournament, team_ids)

    campos_anulaveis = {"data_inicio", "data_fim", "descricao", "premiacao"}
    for campo, valor in data.items():
        if valor is None and campo not in campos_anulaveis:
            continue
        setattr(tournament, campo, valor.strip() if campo == "nome" else valor)

    db.commit()
    db.refresh(tournament)
    return tournament


@app.delete("/tournaments/{tournament_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_tournament(tournament_id: int, db: Session = Depends(get_db), user: models.User = Depends(require_organizer)):
    tournament = _get_owned_tournament(db, tournament_id, user)
    db.delete(tournament)  # remove também as partidas (cascade) e as inscrições
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Equipes no campeonato ---
@app.post("/tournaments/{tournament_id}/teams", response_model=schemas.TournamentResponse, status_code=status.HTTP_201_CREATED)
def enroll_teams(
    tournament_id: int,
    payload: schemas.TournamentTeamAdd,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_organizer),
):
    tournament = _get_owned_tournament(db, tournament_id, user)
    if _has_matches(db, tournament.id):
        raise HTTPException(status_code=409, detail="As partidas já foram geradas; inscrições encerradas.")

    novos = payload.ids()
    atuais = set(tournament.team_ids)
    repetidas = [i for i in novos if i in atuais]
    if repetidas:
        raise HTTPException(status_code=409, detail="Equipe já inscrita neste campeonato.")
    if len(atuais) + len(novos) > tournament.max_equipes:
        raise HTTPException(status_code=422, detail=f"Limite de {tournament.max_equipes} equipes atingido.")

    for team_id in novos:
        tournament.teams.append(_get_team(db, team_id))
    db.commit()
    db.refresh(tournament)
    return tournament


@app.delete("/tournaments/{tournament_id}/teams/{team_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_team_from_tournament(
    tournament_id: int,
    team_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_organizer),
):
    tournament = _get_owned_tournament(db, tournament_id, user)
    if _has_matches(db, tournament.id):
        raise HTTPException(status_code=409, detail="As partidas já foram geradas; não dá para remover equipes.")
    team = next((t for t in tournament.teams if t.id == team_id), None)
    if team is None:
        raise HTTPException(status_code=404, detail="Equipe não está inscrita neste campeonato.")
    tournament.teams.remove(team)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post("/tournaments/{tournament_id}/registrations", response_model=schemas.RegistrationResponse, status_code=status.HTTP_201_CREATED)
def request_registration(tournament_id: int, payload: schemas.RegistrationCreate, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    # Serialize seat checks for this tournament on PostgreSQL so parallel
    # requests cannot all claim the same final slot.
    tournament = db.query(models.Tournament).filter_by(id=tournament_id).with_for_update().first()
    if not tournament:
        raise HTTPException(status_code=404, detail="Campeonato não encontrado.")
    team_id = payload.team_id
    team = _require_captain(db, team_id, user)
    if tournament.status != "INSCRICOES_ABERTAS":
        raise HTTPException(status_code=409, detail="As inscrições deste campeonato estão encerradas.")
    agora = datetime.utcnow()
    if tournament.data_inicio and tournament.data_inicio <= agora:
        raise HTTPException(status_code=409, detail="O período de inscrição já terminou.")
    if db.query(models.Match.id).filter_by(tournament_id=tournament.id).first():
        raise HTTPException(status_code=409, detail="As partidas já foram geradas.")
    if not db.query(models.TeamMember.id).filter_by(team_id=team.id, status="active").first():
        raise HTTPException(status_code=422, detail="A equipe precisa ter ao menos um integrante ativo.")
    table = models.tournament_teams
    existing = db.execute(table.select().where(table.c.tournament_id == tournament.id, table.c.team_id == team.id)).first()
    if existing:
        raise HTTPException(status_code=409, detail="A equipe já possui uma inscrição neste campeonato.")
    occupied = db.execute(table.select().where(table.c.tournament_id == tournament.id, table.c.status.in_(["pending", "approved"]))).fetchall()
    if len(occupied) >= tournament.max_equipes:
        raise HTTPException(status_code=422, detail=f"Limite de {tournament.max_equipes} equipes atingido.")
    values = {"tournament_id": tournament.id, "team_id": team.id, "status": "pending", "registered_at": agora}
    db.execute(table.insert().values(**values))
    if tournament.organizador_id:
        _notify(db, tournament.organizador_id, "Nova solicitação de inscrição", f"{team.nome} solicitou entrada em {tournament.nome}.", "registration", "tournament", tournament.id)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="A equipe já possui uma inscrição neste campeonato.") from exc
    return {**values, "decided_at": None, "decided_by": None, "rejection_reason": None}


@app.get("/tournaments/{tournament_id}/registrations", response_model=List[schemas.RegistrationResponse])
def list_registrations(tournament_id: int, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    tournament = _get_owned_tournament(db, tournament_id, user)
    return list(db.execute(models.tournament_teams.select().where(models.tournament_teams.c.tournament_id == tournament.id).order_by(models.tournament_teams.c.registered_at)).mappings().all())


@app.patch("/registrations/{tournament_id}/{team_id}", response_model=schemas.RegistrationResponse)
def decide_registration(tournament_id: int, team_id: int, payload: schemas.RegistrationDecision, db: Session = Depends(get_db), user: models.User = Depends(require_organizer)):
    tournament = db.query(models.Tournament).filter_by(id=tournament_id).with_for_update().first()
    if not tournament:
        raise HTTPException(status_code=404, detail="Campeonato não encontrado.")
    if tournament.organizador_id != user.id:
        raise HTTPException(status_code=403, detail="Apenas o organizador deste campeonato pode alterá-lo.")
    table = models.tournament_teams
    row = db.execute(table.select().where(table.c.tournament_id == tournament_id, table.c.team_id == team_id)).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Solicitação não encontrada.")
    if row["status"] != "pending":
        raise HTTPException(status_code=409, detail="Esta solicitação já foi decidida.")
    if payload.status == "approved":
        approved = db.execute(table.select().where(table.c.tournament_id == tournament_id, table.c.status == "approved")).fetchall()
        if len(approved) >= tournament.max_equipes:
            raise HTTPException(status_code=422, detail="Não há vagas disponíveis neste campeonato.")
    if payload.status == "rejected" and not (payload.rejection_reason or "").strip():
        raise HTTPException(status_code=422, detail="Informe o motivo da recusa.")
    decided_at = datetime.utcnow()
    update_result = db.execute(table.update().where(table.c.tournament_id == tournament_id, table.c.team_id == team_id, table.c.status == "pending").values(
        status=payload.status, decided_at=decided_at, decided_by=user.id, rejection_reason=payload.rejection_reason,
    ))
    if update_result.rowcount != 1:
        db.rollback()
        raise HTTPException(status_code=409, detail="Esta solicitação já foi decidida.")
    team = _get_team(db, team_id)
    if team.capitao_id:
        _notify(db, team.capitao_id, "Inscrição atualizada", f"A inscrição de {team.nome} em {tournament.nome} foi {payload.status}.", "registration_decision", "tournament", tournament.id)
    db.commit()
    return {"tournament_id": tournament_id, "team_id": team_id, "status": payload.status, "registered_at": row["registered_at"],
            "decided_at": decided_at, "decided_by": user.id, "rejection_reason": payload.rejection_reason}


@app.get("/me/tournaments", response_model=List[schemas.RegistrationResponse])
def my_registrations(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    team_ids = [r[0] for r in db.query(models.TeamMember.team_id).filter_by(user_id=user.id, status="active").all()]
    if not team_ids:
        return []
    return list(db.execute(models.tournament_teams.select().where(models.tournament_teams.c.team_id.in_(team_ids))).mappings().all())


# --- Geração de partidas ---
@app.post("/tournaments/{tournament_id}/generate-matches", response_model=List[schemas.MatchResponse])
def generate_matches(tournament_id: int, db: Session = Depends(get_db), user: models.User = Depends(require_organizer)):
    tournament = _get_owned_tournament(db, tournament_id, user)
    if _has_matches(db, tournament.id):
        raise HTTPException(status_code=409, detail="As partidas já foram geradas.")
    team_ids = tournament.team_ids
    if len(team_ids) < 2:
        raise HTTPException(status_code=422, detail="Inscreva pelo menos 2 equipes.")

    sorteadas = bracket.shuffled(team_ids)  # sorteio da ordem antes de montar os confrontos
    if tournament.formato == "eliminatoria":
        confrontos = bracket.elimination_round(sorteadas, 1)
    else:
        confrontos = bracket.round_robin(sorteadas)

    _create_matches(db, tournament, confrontos)
    db.flush()
    _update_tournament_status(db, tournament)  # encerra inscrições: status -> EM_ANDAMENTO
    db.commit()
    return _tournament_matches(db, tournament.id)


@app.post("/tournaments/{tournament_id}/next-round", response_model=List[schemas.MatchResponse])
def next_round(tournament_id: int, db: Session = Depends(get_db), user: models.User = Depends(require_organizer)):
    tournament = _get_owned_tournament(db, tournament_id, user)
    if tournament.formato != "eliminatoria":
        raise HTTPException(status_code=422, detail="Próxima fase existe apenas no formato eliminatória.")

    partidas = _tournament_matches(db, tournament.id)
    if not partidas:
        raise HTTPException(status_code=422, detail="Gere as partidas antes de avançar de fase.")
    rodada = max(m.rodada for m in partidas)
    fase_atual = [m for m in partidas if m.rodada == rodada]
    if any(m.status != "FINALIZADO" for m in fase_atual):
        raise HTTPException(status_code=422, detail="Finalize todas as partidas da fase atual antes.")

    vencedores = [
        w
        for w in (bracket.match_winner(m.team_a_id, m.team_b_id, m.score_a, m.score_b, m.status) for m in fase_atual)
        if w is not None
    ]
    if len(vencedores) < 2:
        raise HTTPException(status_code=409, detail="O campeonato já tem um campeão.")

    _create_matches(db, tournament, bracket.elimination_round(vencedores, rodada + 1))
    db.flush()
    _update_tournament_status(db, tournament)
    db.commit()
    return _tournament_matches(db, tournament.id)


# ============================================================
# Partidas
# ============================================================
def _get_match_as_organizer(db: Session, match_id: int, user: models.User) -> tuple[models.Match, models.Tournament]:
    match = _get_match(db, match_id)
    tournament = _get_owned_tournament(db, match.tournament_id, user)
    return match, tournament


@app.get("/matches", response_model=List[schemas.MatchResponse])
def list_matches(tournament_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(models.Match)
    if tournament_id is not None:
        query = query.filter(models.Match.tournament_id == tournament_id)
    return query.order_by(models.Match.tournament_id, models.Match.rodada, models.Match.id).all()


@app.patch("/matches/{match_id}", response_model=schemas.MatchResponse)
def update_match(match_id: int, payload: schemas.MatchUpdate, db: Session = Depends(get_db), user: models.User = Depends(require_organizer)):
    match, tournament = _get_match_as_organizer(db, match_id, user)
    data = payload.model_dump(exclude_unset=True)

    if "data_hora" in data:  # aceita null para "desagendar"
        match.data_hora = data["data_hora"]
    if data.get("status") == "EM_ANDAMENTO":
        if match.status != "AGENDADO":
            raise HTTPException(status_code=409, detail="Só partidas agendadas podem ser iniciadas.")
        match.status = "EM_ANDAMENTO"

    if "data_hora" in data:
        _notify_match_participants(db, match, "Horário de partida atualizado", f"O horário da partida em {tournament.nome} foi alterado.", "match_schedule")

    db.commit()
    db.refresh(match)
    return match


@app.post("/matches/{match_id}/result", response_model=schemas.MatchResponse)
def save_match_result(match_id: int, result: schemas.MatchResult, db: Session = Depends(get_db), user: models.User = Depends(require_organizer)):
    match, tournament = _get_match_as_organizer(db, match_id, user)
    if match.team_b_id is None:
        raise HTTPException(status_code=409, detail="Partida sem adversário (bye) não recebe resultado.")

    if tournament.formato == "eliminatoria":
        if result.finalizar and result.score_a == result.score_b:
            raise HTTPException(status_code=422, detail="No mata-mata não existe empate.")
        if match.rodada < _last_round(db, tournament.id):
            raise HTTPException(status_code=409, detail="A próxima fase já foi gerada; esse resultado não pode mais mudar.")

    match.score_a = result.score_a
    match.score_b = result.score_b
    match.status = "FINALIZADO" if result.finalizar else "EM_ANDAMENTO"
    db.flush()
    _update_tournament_status(db, tournament)
    if result.finalizar:
        _notify_match_participants(db, match, "Resultado registrado", f"Resultado: {match.score_a} × {match.score_b} em {tournament.nome}.", "match_result")
    db.commit()
    db.refresh(match)
    return match


@app.get("/me/matches", response_model=List[schemas.MatchResponse])
def my_matches(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    team_ids = [r[0] for r in db.query(models.TeamMember.team_id).filter_by(user_id=user.id, status="active").all()]
    if not team_ids:
        return []
    return db.query(models.Match).filter(
        (models.Match.team_a_id.in_(team_ids)) | (models.Match.team_b_id.in_(team_ids))
    ).order_by(models.Match.data_hora, models.Match.rodada).all()


@app.get("/tournaments/{tournament_id}/matches", response_model=List[schemas.MatchResponse])
def public_tournament_matches(tournament_id: int, db: Session = Depends(get_db)):
    _get_tournament(db, tournament_id)
    return _tournament_matches(db, tournament_id)


def _notification_response(row: models.Notification) -> dict:
    return {"id": row.id, "title": row.title, "message": row.message, "type": row.type,
            "reference_type": row.reference_type, "reference_id": row.reference_id,
            "is_read": bool(row.is_read), "created_at": row.created_at}


@app.get("/me/notifications", response_model=List[schemas.NotificationResponse])
def my_notifications(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    rows = db.query(models.Notification).filter_by(user_id=user.id).order_by(models.Notification.created_at.desc()).limit(100).all()
    return [_notification_response(row) for row in rows]


@app.patch("/notifications/{notification_id}/read", response_model=schemas.NotificationResponse)
def mark_notification_read(notification_id: int, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    row = db.get(models.Notification, notification_id)
    if not row or row.user_id != user.id:
        raise HTTPException(status_code=404, detail="Notificação não encontrada.")
    row.is_read = 1
    db.commit()
    db.refresh(row)
    return _notification_response(row)


@app.post("/me/notifications/read-all", status_code=status.HTTP_204_NO_CONTENT)
def mark_all_notifications_read(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    db.query(models.Notification).filter_by(user_id=user.id, is_read=0).update({"is_read": 1})
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)

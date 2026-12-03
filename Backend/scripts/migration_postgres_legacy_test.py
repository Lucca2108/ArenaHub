"""Create/assert synthetic PostgreSQL legacy rows; database name guard is mandatory."""
from __future__ import annotations

import sys
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

from app.test_safety import validate_test_database

url, kind = validate_test_database()
if kind != "postgresql-local":
    raise SystemExit("Requires an explicitly named local PostgreSQL test DB")
engine = create_engine(url)

if len(sys.argv) == 2 and sys.argv[1] == "seed":
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE users ADD COLUMN nickname VARCHAR(32)"))
        conn.execute(text("ALTER TABLE users ADD COLUMN account_status VARCHAR(24) DEFAULT 'active'"))
        conn.execute(text("ALTER TABLE users ADD COLUMN legacy_marker VARCHAR(40)"))
        conn.execute(text("INSERT INTO users (id,nome,email,senha_hash,role,nickname,account_status,legacy_marker) VALUES (1,'Legacy Captain','legacy@example.test','fixture-only','jogador','LegacyNick','active','keep-user')"))
        conn.execute(text("INSERT INTO teams (id,nome,capitao_id,tag,cor,capitao,jogadores) VALUES (10,'Legacy Team',1,'LGC','#123456','LegacyNick','[]')"))
        conn.execute(text("INSERT INTO tournaments (id,nome,descricao,organizador_id,jogo,formato,status,max_equipes) VALUES (20,'Legacy Cup','preserve',1,'Valorant','pontos_corridos','INSCRICOES_ABERTAS',4)"))
        conn.execute(text("INSERT INTO tournament_teams (tournament_id,team_id) VALUES (20,10)"))
        conn.execute(text("CREATE TABLE team_members (id SERIAL PRIMARY KEY, team_id INTEGER, user_id INTEGER, nickname TEXT, email TEXT, papel TEXT, status TEXT, invite_token TEXT, created_at TIMESTAMP)"))
    print("Synthetic PostgreSQL 0002 legacy fixture created")
elif len(sys.argv) == 2 and sys.argv[1] == "assert":
    with engine.connect() as conn:
        user = conn.execute(text("SELECT nickname,account_status,legacy_marker,avatar_url FROM users WHERE id=1")).mappings().one()
        team = conn.execute(text("SELECT nome,capitao_id,descricao,logo_url FROM teams WHERE id=10")).mappings().one()
        tournament = conn.execute(text("SELECT nome,max_equipes FROM tournaments WHERE id=20")).mappings().one()
        registration = conn.execute(text("SELECT status,registered_at,decided_at FROM tournament_teams WHERE tournament_id=20 AND team_id=10")).mappings().one()
        member = conn.execute(text("SELECT role,status FROM team_members WHERE team_id=10 AND user_id=1")).mappings().one()
        assert tuple(user.values()) == ("LegacyNick", "active", "keep-user", None), dict(user)
        assert tuple(team.values()) == ("Legacy Team", 1, None, None), dict(team)
        assert tuple(tournament.values()) == ("Legacy Cup", 4), dict(tournament)
        assert registration["status"] == "approved" and registration["registered_at"] and registration["decided_at"], dict(registration)
        assert tuple(member.values()) == ("captain", "active"), dict(member)
        inspector = inspect(engine)
        member_fks = {tuple(fk["constrained_columns"]) for fk in inspector.get_foreign_keys("team_members")}
        assert ("team_id",) in member_fks and ("user_id",) in member_fks, member_fks
        table_fks = {tuple(fk["constrained_columns"]) for fk in inspector.get_foreign_keys("tournament_teams")}
        assert ("tournament_id",) in table_fks and ("team_id",) in table_fks, table_fks
        indexes = {idx["name"]: idx for idx in inspector.get_indexes("tournament_teams")}
        assert "ix_tournament_teams_status" in indexes, indexes
        nickname_index = conn.execute(text("SELECT indexdef FROM pg_indexes WHERE schemaname=current_schema() AND indexname='uq_users_nickname_lower'")).scalar_one()
        assert "UNIQUE" in nickname_index.upper() and "LOWER" in nickname_index.upper(), nickname_index
        duplicate_rejected = False
        nested = conn.begin_nested()
        try:
            conn.execute(text("INSERT INTO users (nome,email,senha_hash,role,nickname) VALUES ('Duplicate','dupe@example.test','fixture-only','jogador','LEGACYNICK')"))
        except IntegrityError:
            duplicate_rejected = True
        finally:
            nested.rollback()
        assert duplicate_rejected, "uq_users_nickname_lower did not reject a case-insensitive duplicate"
    print("PostgreSQL 0002 legacy data preserved; captain backfilled; foreign keys and explicit indexes verified")
else:
    raise SystemExit("Use migration_postgres_legacy_test.py seed|assert")

engine.dispose()

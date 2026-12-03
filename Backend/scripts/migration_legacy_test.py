"""Create/assert a synthetic 0002 SQLite database without touching user data."""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

from app.test_safety import validate_test_database

url, kind = validate_test_database()
if kind != "sqlite" or not url.startswith("sqlite:///" ):
    raise SystemExit("Require temporary isolated SQLite")
database = Path(url.removeprefix("sqlite:///"))

if len(sys.argv) == 2 and sys.argv[1] == "seed":
    with sqlite3.connect(database) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("ALTER TABLE users ADD COLUMN nickname VARCHAR(32)")
        db.execute("ALTER TABLE users ADD COLUMN account_status VARCHAR(24) DEFAULT 'active'")
        db.execute("ALTER TABLE users ADD COLUMN legacy_marker VARCHAR(40)")
        db.execute("INSERT INTO users (id,nome,email,senha_hash,role,nickname,account_status,legacy_marker) VALUES (1,'Legacy Captain','legacy@example.test','fixture-only','jogador','LegacyNick','active','keep-user')")
        db.execute("INSERT INTO teams (id,nome,capitao_id,tag,cor,capitao,jogadores) VALUES (10,'Legacy Team',1,'LGC','#123456','LegacyNick','[]')")
        db.execute("INSERT INTO tournaments (id,nome,descricao,organizador_id,jogo,formato,status,max_equipes) VALUES (20,'Legacy Cup','preserve',1,'Valorant','pontos_corridos','INSCRICOES_ABERTAS',4)")
        db.execute("INSERT INTO tournament_teams (tournament_id,team_id) VALUES (20,10)")
        db.execute("CREATE TABLE team_members (id INTEGER PRIMARY KEY, team_id INTEGER, user_id INTEGER, nickname TEXT, email TEXT, papel TEXT, status TEXT, invite_token TEXT, created_at DATETIME)")
    print("Synthetic 0002 legacy fixture created")
elif len(sys.argv) == 2 and sys.argv[1] == "assert":
    with sqlite3.connect(database) as db:
        db.row_factory = sqlite3.Row
        user = db.execute("SELECT nickname,account_status,legacy_marker,avatar_url FROM users WHERE id=1").fetchone()
        team = db.execute("SELECT nome,capitao_id,descricao,logo_url FROM teams WHERE id=10").fetchone()
        tournament = db.execute("SELECT nome,max_equipes FROM tournaments WHERE id=20").fetchone()
        registration = db.execute("SELECT status,registered_at,decided_at FROM tournament_teams WHERE tournament_id=20 AND team_id=10").fetchone()
        member = db.execute("SELECT role,status FROM team_members WHERE team_id=10 AND user_id=1").fetchone()
        assert tuple(user) == ("LegacyNick", "active", "keep-user", None), tuple(user)
        assert tuple(team) == ("Legacy Team", 1, None, None), tuple(team)
        assert tuple(tournament) == ("Legacy Cup", 4), tuple(tournament)
        assert registration["status"] == "approved" and registration["registered_at"] and registration["decided_at"], dict(registration)
        assert tuple(member) == ("captain", "active"), tuple(member)
        assert db.execute("SELECT name FROM sqlite_master WHERE type='index' AND name='uq_users_nickname_lower'").fetchone()
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        indexes = {row["name"] for row in db.execute("PRAGMA index_list('tournament_teams')")}
        assert "ix_tournament_teams_status" in indexes, indexes
        try:
            db.execute("INSERT INTO users (nome,email,senha_hash,role,nickname) VALUES ('Duplicate','dupe@example.test','fixture-only','jogador','LEGACYNICK')")
            raise AssertionError("uq_users_nickname_lower did not reject case-insensitive duplicate")
        except sqlite3.IntegrityError:
            pass
    print("Legacy user/team/tournament/registration preserved; captain backfilled; FK/index assertions passed")
else:
    raise SystemExit("Use migration_legacy_test.py seed|assert")

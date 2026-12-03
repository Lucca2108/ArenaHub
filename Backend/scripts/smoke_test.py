"""Smoke tests HTTP for the athlete/team workflow.

Requires the API and Alembic migrations to be running locally. It creates two
users and one team, which remain in the configured database after the run.
Usage: python scripts/smoke_test.py [http://localhost:8000]
"""
import json
import os
import sys
import urllib.error
import urllib.request
import uuid
from urllib.parse import urlparse

from app.test_safety import validate_test_database

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000").rstrip("/")


def assert_isolated_test_server():
    if os.getenv("ARENAHUB_TEST_MODE") != "1":
        raise RuntimeError("Smoke test bloqueado: execute via scripts/test_environment.py smoke.")
    validate_test_database()
    parsed = urlparse(BASE)
    if parsed.scheme != "http" or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise RuntimeError("Smoke test só pode chamar API HTTP local.")
    with urllib.request.urlopen(BASE + "/_test/ready", timeout=5) as response:
        ready = json.loads(response.read())
    if ready != {"environment": "test", "database": "sqlite", "ready": True}:
        raise RuntimeError("API não confirmou SQLite temporário isolado; nenhum teste foi executado.")


def call(method, path, body=None, token=None, expect=(200, 201, 204)):
    request = urllib.request.Request(
        BASE + path,
        data=json.dumps(body).encode() if body is not None else None,
        method=method,
        headers={"Content-Type": "application/json", **({"Authorization": f"Bearer {token}"} if token else {})},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            code, raw = response.status, response.read()
    except urllib.error.HTTPError as error:
        code, raw = error.code, error.read()
    payload = json.loads(raw) if raw else None
    if code not in expect:
        raise AssertionError(f"{method} {path}: esperado {expect}, recebido {code}: {payload}")
    return payload


def signup(nickname, email, senha):
    created = call("POST", "/users", {"nome": nickname, "nickname": nickname, "email": email, "senha": senha, "role": "organizador"})
    assert created["role"] == "jogador", "Cadastro público não pode conceder papel administrativo"
    logged = call("POST", "/auth/login", {"email": email, "senha": senha})
    return logged["access_token"], logged["user"]


def main():
    assert_isolated_test_server()
    suffix = uuid.uuid4().hex[:10]
    password = "ArenaHub-test-123"
    token_a, athlete_a = signup(f"cap{suffix}", f"cap{suffix}@arenahub.gg", password)
    token_b, athlete_b = signup(f"player{suffix}", f"player{suffix}@arenahub.gg", password)

    profile = call("GET", "/users/me", token=token_a)
    assert profile["id"] == athlete_a["id"] and profile["role"] == "jogador"
    team = call("POST", "/teams", {"nome": f"Smoke {suffix}", "tag": "SMK", "cor": "#00f0ff"}, token_a)
    assert team["capitao_id"] == athlete_a["id"]
    assert team["id"] in [entry["id"] for entry in call("GET", "/me/teams", token=token_a)]

    invite = call("POST", f"/teams/{team['id']}/invites", {"invited_user_id": athlete_b["id"]}, token_a)
    call("POST", f"/teams/{team['id']}/invites", {"invited_user_id": athlete_b["id"]}, token_a, expect=(409,))
    call("PATCH", f"/invites/{invite['id']}", {"status": "accepted"}, token_b)
    roster = call("GET", f"/teams/{team['id']}/members", token=token_b)
    assert {m["user_id"] for m in roster["members"]} == {athlete_a["id"], athlete_b["id"]}

    call("PATCH", f"/teams/{team['id']}/members/{athlete_b['id']}", {"position": "reserve"}, token_a)
    roster = call("GET", f"/teams/{team['id']}/members", token=token_a)
    assert next(m for m in roster["members"] if m["user_id"] == athlete_b["id"])["position"] == "reserve"
    call("POST", f"/teams/{team['id']}/transfer-captain", {"user_id": athlete_b["id"]}, token_a)
    call("PATCH", f"/teams/{team['id']}", {"nome": f"Invadida {suffix}"}, token_a, expect=(403,))

    call("POST", "/tournaments", {"nome": "Tentativa atleta", "jogo": "Valorant", "max_equipes": 2}, token_a, expect=(403,))
    notifications = call("GET", "/me/notifications", token=token_b)
    assert any("Convite" in item["title"] for item in notifications)
    call("POST", "/me/notifications/read-all", token=token_b)
    print(f"OK: cadastro, login, equipe, capitania, convite, elenco e permissões. Equipe criada: {team['id']} (dados de teste permanecem no banco).")


if __name__ == "__main__":
    main()

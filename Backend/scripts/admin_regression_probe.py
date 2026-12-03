"""Comparable administrative lifecycle probe; call only via a disposable local runner."""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
import uuid

BASE = (sys.argv[1] if len(sys.argv) > 1 else "").rstrip("/")

def call(method: str, path: str, body=None, token: str | None = None, expected=(200, 201, 204)):
    request = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body is not None else None,
        method=method, headers={"Content-Type": "application/json", **({"Authorization": f"Bearer {token}"} if token else {})})
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            status, raw = response.status, response.read()
    except urllib.error.HTTPError as error:
        status, raw = error.code, error.read()
    data = json.loads(raw) if raw else None
    if status not in expected:
        raise AssertionError(f"{method} {path}: expected {expected}, got {status}: {data}")
    return data

def run(email: str, password: str) -> None:
    suffix = uuid.uuid4().hex[:8]
    login = call("POST", "/auth/login", {"email": email, "senha": password})
    token = login["access_token"]
    headers = token
    assert login["user"]["role"] == "organizador"

    teams = []
    for label in ("A", "B", "Delete"):
        teams.append(call("POST", "/teams", {"nome": f"Admin Regression {suffix} {label}", "tag": f"AR{label}", "cor": "#00f0ff", "jogadores": []}, headers))
    updated_team = call("PUT", f"/teams/{teams[0]['id']}", {"tag": "EDIT"}, headers)
    assert updated_team["tag"] == "EDIT"
    call("DELETE", f"/teams/{teams[2]['id']}", token=headers, expected=(204,))
    call("GET", f"/teams/{teams[2]['id']}", expected=(404,))

    tournament = call("POST", "/tournaments", {"nome": f"Admin Regression Cup {suffix}", "jogo": "Valorant", "formato": "pontos_corridos", "max_equipes": 2}, headers)
    changed = call("PUT", f"/tournaments/{tournament['id']}", {"nome": f"Admin Regression Cup Updated {suffix}", "descricao": "isolated regression"}, headers)
    assert changed["descricao"] == "isolated regression"
    call("POST", f"/tournaments/{tournament['id']}/teams", {"team_ids": [teams[0]["id"], teams[1]["id"]]}, headers, expected=(201,))
    matches = call("POST", f"/tournaments/{tournament['id']}/generate-matches", token=headers)
    assert len(matches) == 1
    match = matches[0]
    call("PATCH", f"/matches/{match['id']}", {"data_hora": None}, headers)
    result = call("POST", f"/matches/{match['id']}/result", {"score_a": 2, "score_b": 1, "finalizar": True}, headers)
    assert result["status"] == "FINALIZADO"
    completed = call("GET", f"/tournaments/{tournament['id']}")
    assert completed["status"] == "FINALIZADO"
    call("DELETE", f"/tournaments/{tournament['id']}", token=headers, expected=(204,))
    call("GET", f"/tournaments/{tournament['id']}", expected=(404,))
    for team in teams[:2]:
        call("DELETE", f"/teams/{team['id']}", token=headers, expected=(204,))
    print("Admin lifecycle: login, team create/update/delete, tournament create/update/delete, registration, generate/edit/result/finalize passed")

if __name__ == "__main__":
    if not BASE.startswith("http://127.0.0.1:"):
        raise SystemExit("Expected loopback URL only")
    run("organizer@e2e.example.com", "ArenaHub-E2E-Only-2026")

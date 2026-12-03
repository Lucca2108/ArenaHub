"""Independent integration checks against the local isolated API test server.

Run only through ``scripts/test_environment.py integration``. Every test creates
unique fixtures in the disposable SQLite database; the wrapper destroys it.
"""
from __future__ import annotations

import json
import os
import sys
import unittest
import urllib.error
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

BACKEND = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BACKEND)
BASE = (sys.argv.pop() if len(sys.argv) > 1 else "").rstrip("/")

from app.test_safety import validate_test_database  # noqa: E402


def call(method: str, path: str, body=None, token: str | None = None, expected=(200, 201, 204)):
    request = urllib.request.Request(
        BASE + path,
        data=json.dumps(body).encode() if body is not None else None,
        method=method,
        headers={"Content-Type": "application/json", **({"Authorization": f"Bearer {token}"} if token else {})},
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            status, raw = response.status, response.read()
    except urllib.error.HTTPError as error:
        status, raw = error.code, error.read()
    result = json.loads(raw) if raw else None
    if status not in expected:
        raise AssertionError(f"{method} {path}: esperado {expected}, recebido {status}; body={result}")
    return status, result


class ArenaApiTest(unittest.TestCase):
    def setUp(self):
        self.suffix = uuid.uuid4().hex[:10]
        self.org_token, self.org = self.login("organizer@e2e.example.com", "ArenaHub-E2E-Only-2026")

    def user(self, label: str, role: str = "jogador"):
        nick = f"{label[:8]}_{uuid.uuid4().hex[:8]}_{self.suffix[:4]}"
        email = f"{nick}@integration.example.com"
        status, user = call("POST", "/users", {
            "nome": f"Teste {label}", "nickname": nick, "email": email,
            "senha": "ArenaHub-Integration-2026", "role": role,
        }, expected=(201,))
        self.assertEqual(status, 201)
        self.assertEqual(user["role"], "jogador", "Cadastro público não pode conceder perfil administrativo")
        token, logged = self.login(email, "ArenaHub-Integration-2026")
        return token, logged

    def login(self, email: str, password: str):
        _, result = call("POST", "/auth/login", {"email": email, "senha": password}, expected=(200,))
        return result["access_token"], result["user"]

    def team(self, label: str):
        token, user = self.user(f"cap_{label}")
        _, team = call("POST", "/teams", {"nome": f"Team {label} {self.suffix}", "tag": "TST"}, token, expected=(201,))
        self.assertEqual(team["capitao_id"], user["id"])
        return token, user, team

    def tournament(self, label: str, *, fmt="pontos_corridos", capacity=8, start=None, end=None, status="INSCRICOES_ABERTAS"):
        _, tournament = call("POST", "/tournaments", {
            "nome": f"Cup {label} {self.suffix}", "jogo": "Valorant", "formato": fmt,
            "max_equipes": capacity, "data_inicio": start, "data_fim": end, "status": status,
        }, self.org_token, expected=(201,))
        return tournament

    def registration(self, tournament, team, token, expected=(201,)):
        return call("POST", f"/tournaments/{tournament['id']}/registrations", {"team_id": team["id"]}, token, expected)

    def approve(self, tournament, team, status="approved", reason=None, token=None, expected=(200,)):
        return call("PATCH", f"/registrations/{tournament['id']}/{team['id']}", {
            "status": status, "rejection_reason": reason,
        }, token or self.org_token, expected)

    def generate(self, tournament, expected=(200,)):
        return call("POST", f"/tournaments/{tournament['id']}/generate-matches", {}, self.org_token, expected)

    def result(self, match, score_a=2, score_b=1, *, finalize=True, token=None, expected=(200,)):
        return call("POST", f"/matches/{match['id']}/result", {
            "score_a": score_a, "score_b": score_b, "finalizar": finalize,
        }, token or self.org_token, expected)

    def next_round(self, tournament, expected=(200,)):
        return call("POST", f"/tournaments/{tournament['id']}/next-round", {}, self.org_token, expected)

    def notifications(self, token):
        return call("GET", "/me/notifications", token=token)[1]

    def test_AUTH_02_public_signup_cannot_create_organizer(self):
        _, user = self.user("rolecheck", role="organizador")
        self.assertEqual(user["role"], "jogador")

    def test_AUTH_03_signup_rejects_duplicate_email_and_case_insensitive_nickname(self):
        _, user = self.user("signupduplicate")
        call("POST", "/users", {"nome": "Dup email", "nickname": f"other_{self.suffix}", "email": user["email"], "senha": "ArenaHub-Integration-2026"}, expected=(400,))
        call("POST", "/users", {"nome": "Dup nickname", "nickname": user["nickname"].upper(), "email": f"other_{self.suffix}@integration.example.com", "senha": "ArenaHub-Integration-2026"}, expected=(400,))

    def test_AUTH_05_06_wrong_password_and_unknown_user_are_401(self):
        token, user = self.user("loginbad")
        for credentials in (
            {"email": user["email"], "senha": "incorrect-password"},
            {"email": f"missing_{self.suffix}@integration.example.com", "senha": "incorrect-password"},
        ):
            status, _ = call("POST", "/auth/login", credentials, expected=(401,))
            self.assertEqual(status, 401)
        self.assertTrue(token)

    def test_AUTH_11_invalid_token_rejected_without_mutating_valid_session(self):
        token, _ = self.user("invalidtoken")
        call("GET", "/users/me", token="invalid-test-token", expected=(401,))
        self.assertEqual(call("GET", "/users/me", token=token)[0], 200)

    def test_TEAM_01_02_03_04_13_create_list_and_update_own_team(self):
        token, user, team = self.team("owneredit")
        updated = call("PUT", f"/teams/{team['id']}", {"nome": f"Renamed {self.suffix}", "tag": "new"}, token, expected=(200,))[1]
        self.assertEqual(updated["nome"], f"Renamed {self.suffix}")
        self.assertEqual(updated["tag"], "NEW")
        self.assertEqual(updated["capitao_id"], user["id"])
        self.assertIn(team["id"], [row["id"] for row in call("GET", "/me/teams", token=token)[1]])

    def test_TEAM_05_third_party_cannot_edit_team(self):
        owner, _, team = self.team("protected")
        outsider, _ = self.user("outsider")
        call("PUT", f"/teams/{team['id']}", {"nome": "Hijack"}, outsider, expected=(403,))
        self.assertEqual(call("GET", f"/teams/{team['id']}", token=owner)[1]["nome"], team["nome"])

    def test_TEAM_06_07_08_09_10_11_12_membership_permissions_and_transfer(self):
        captain_token, captain, team = self.team("roster")
        member_token, member = self.user("rosterplayer")
        other_token, other = self.user("rosterother")
        invite = call("POST", f"/teams/{team['id']}/invites", {"invited_user_id": member["id"]}, captain_token, expected=(201,))[1]
        call("PATCH", f"/invites/{invite['id']}", {"status": "accepted"}, member_token)
        roster = call("GET", f"/teams/{team['id']}/members", token=captain_token)[1]["members"]
        self.assertEqual({row["user_id"] for row in roster}, {captain["id"], member["id"]})
        call("PATCH", f"/teams/{team['id']}/members/{member['id']}", {"position": "reserve"}, captain_token)
        self.assertEqual(next(row for row in call("GET", f"/teams/{team['id']}/members", token=captain_token)[1]["members"] if row["user_id"] == member["id"])["position"], "reserve")
        call("PATCH", f"/teams/{team['id']}/members/{member['id']}", {"position": "starter"}, captain_token)
        call("DELETE", f"/teams/{team['id']}/members/{member['id']}", token=captain_token, expected=(204,))
        call("DELETE", f"/teams/{team['id']}/members/{captain['id']}", token=captain_token, expected=(409,))
        invite = call("POST", f"/teams/{team['id']}/invites", {"invited_user_id": member["id"]}, captain_token, expected=(201,))[1]
        call("PATCH", f"/teams/{team['id']}/members/{member['id']}", {"position": "reserve"}, other_token, expected=(403,))
        call("POST", f"/teams/{team['id']}/invites", {"invited_user_id": other["id"]}, member_token, expected=(403,))
        call("PATCH", f"/invites/{invite['id']}", {"status": "accepted"}, member_token)
        call("POST", f"/teams/{team['id']}/transfer-captain", {"user_id": member["id"]}, captain_token)
        call("PATCH", f"/teams/{team['id']}/members/{other['id']}", {"position": "reserve"}, captain_token, expected=(403,))

    def test_INV_01_02_03_04_05_06_07_08_09_10_11_12_13_search_lifecycle_and_notifications(self):
        captain_token, _, team = self.team("inviteflow")
        invited_token, invited = self.user("invitee")
        wrong_token, _ = self.user("wrongtarget")
        query = call("GET", f"/users/search?q={invited['nickname']}", token=captain_token)[1]
        self.assertTrue(any(row["id"] == invited["id"] for row in query))
        invite = call("POST", f"/teams/{team['id']}/invites", {"invited_user_id": invited["id"]}, captain_token, expected=(201,))[1]
        call("POST", f"/teams/{team['id']}/invites", {"invited_user_id": invited["id"]}, captain_token, expected=(409,))
        self.assertEqual(call("GET", "/me/invites", token=invited_token)[1][0]["id"], invite["id"])
        self.assertEqual(call("GET", f"/teams/{team['id']}/invites", token=captain_token)[1][0]["id"], invite["id"])
        call("PATCH", f"/invites/{invite['id']}", {"status": "accepted"}, wrong_token, expected=(403,))
        call("PATCH", f"/invites/{invite['id']}", {"status": "accepted"}, invited_token)
        call("POST", f"/teams/{team['id']}/invites", {"invited_user_id": invited["id"]}, captain_token, expected=(409,))
        self.assertTrue(any(item["type"] == "team_invite" for item in self.notifications(invited_token)))
        call("POST", "/me/notifications/read-all", token=invited_token, expected=(204,))

        rejected_token, rejected = self.user("rejectinvite")
        rejected_invite = call("POST", f"/teams/{team['id']}/invites", {"invited_user_id": rejected["id"]}, captain_token, expected=(201,))[1]
        call("PATCH", f"/invites/{rejected_invite['id']}", {"status": "rejected"}, rejected_token)
        cancelled_token, cancelled = self.user("cancelinvite")
        cancelled_invite = call("POST", f"/teams/{team['id']}/invites", {"invited_user_id": cancelled["id"]}, captain_token, expected=(201,))[1]
        call("PATCH", f"/invites/{cancelled_invite['id']}", {"status": "cancelled"}, captain_token)
        self.assertFalse(any(row["id"] == cancelled_invite["id"] for row in call("GET", "/me/invites", token=cancelled_token)[1]))

    def test_REG_05_06_07_08_09_10_11_12_15_16_17_18_20_21_22_rules_and_state(self):
        captain_token, _, team = self.team("registration")
        other_token, _, other_team = self.team("outsideteam")
        open_tournament = self.tournament("rules", capacity=2)
        call("POST", f"/tournaments/{open_tournament['id']}/registrations", {}, captain_token, expected=(422,))
        call("POST", f"/tournaments/{open_tournament['id']}/registrations", {"team_id": other_team["id"]}, captain_token, expected=(403,))
        call("POST", f"/tournaments/{open_tournament['id']}/registrations", {"team_id": 99999999}, captain_token, expected=(404,))
        call("POST", f"/tournaments/{open_tournament['id']}/registrations", {"team_id": team["id"]}, captain_token)
        call("POST", f"/tournaments/{open_tournament['id']}/registrations", {"team_id": team["id"]}, captain_token, expected=(409,))
        call("PUT", f"/tournaments/{open_tournament['id']}", {"max_equipes": 3}, self.org_token)
        call("POST", f"/tournaments/{open_tournament['id']}/registrations", {"team_id": other_team["id"]}, other_token)
        too_late_token, _, too_late_team = self.team("pastdeadline")
        past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
        late_tournament = self.tournament("past", capacity=2, start=past)
        call("POST", f"/tournaments/{late_tournament['id']}/registrations", {"team_id": too_late_team["id"]}, too_late_token, expected=(409,))
        for status in ("EM_ANDAMENTO", "FINALIZADO"):
            closed = self.tournament(status.lower(), capacity=2, status=status)
            closed_token, _, closed_team = self.team(status.lower())
            call("POST", f"/tournaments/{closed['id']}/registrations", {"team_id": closed_team["id"]}, closed_token, expected=(409,))
        # The current business rule requires an active captain and has no minimum roster size.
        # Keep this explicit until eligibility (e.g. required starters) is specified.
        solo_captain_token, _, solo_captain_team = self.team("captainonly")
        solo_tournament = self.tournament("captainonly", capacity=2)
        solo_registration = self.registration(solo_tournament, solo_captain_team, solo_captain_token)[1]
        self.assertEqual(solo_registration["status"], "pending")

        owner2_token, _, team2 = self.team("refuse")
        rejection_tournament = self.tournament("refuse", capacity=2)
        call("POST", f"/tournaments/{rejection_tournament['id']}/registrations", {"team_id": team2["id"]}, owner2_token)
        call("PATCH", f"/registrations/{rejection_tournament['id']}/{team2['id']}", {"status": "rejected"}, self.org_token, expected=(422,))
        decision = call("PATCH", f"/registrations/{rejection_tournament['id']}/{team2['id']}", {"status": "rejected", "rejection_reason": "Critério de teste"}, self.org_token)[1]
        self.assertEqual(decision["status"], "rejected")
        self.assertEqual(decision["rejection_reason"], "Critério de teste")
        self.assertTrue(any(item["type"] == "registration_decision" for item in self.notifications(owner2_token)))
        self.assertEqual(call("GET", f"/me/tournaments", token=owner2_token)[1][0]["status"], "rejected")

        owner3_token, _, team3 = self.team("approvenotify")
        approve_tournament = self.tournament("approved", capacity=2)
        call("POST", f"/tournaments/{approve_tournament['id']}/registrations", {"team_id": team3["id"]}, owner3_token)
        from app.auth import hash_password
        from app.database import SessionLocal
        from app.models import User
        other_email = f"other_org_{self.suffix}@integration.example.com"
        db = SessionLocal()
        try:
            db.add(User(nome="Outro organizador", nickname=f"otherorg_{self.suffix}", email=other_email,
                        senha_hash=hash_password("ArenaHub-Integration-2026"), role="organizador"))
            db.commit()
        finally:
            db.close()
        other_org_token, _ = self.login(other_email, "ArenaHub-Integration-2026")
        call("PATCH", f"/registrations/{approve_tournament['id']}/{team3['id']}", {"status": "approved"}, other_org_token, expected=(403,))
        call("PUT", f"/tournaments/{approve_tournament['id']}", {"nome": "owner-only"}, other_org_token, expected=(403,))
        approved = call("PATCH", f"/registrations/{approve_tournament['id']}/{team3['id']}", {"status": "approved"}, self.org_token)[1]
        self.assertEqual(approved["status"], "approved")
        self.assertTrue(any(item["type"] == "registration_decision" for item in self.notifications(owner3_token)))
        call("PUT", f"/tournaments/{approve_tournament['id']}", {"max_equipes": 1}, self.org_token, expected=(422,))
        call("PUT", f"/tournaments/{approve_tournament['id']}", {"max_equipes": 4}, self.org_token)

    def test_REG_26_parallel_last_seat_never_exceeds_capacity(self):
        first_token, _, first_team = self.team("seatfirst")
        second_token, _, second_team = self.team("seatsecond")
        third_token, _, third_team = self.team("seatthird")
        tournament = self.tournament("race", capacity=2)
        self.registration(tournament, first_team, first_token)
        def request(team_id, token):
            try:
                return call("POST", f"/tournaments/{tournament['id']}/registrations", {"team_id": team_id}, token, expected=(201, 422, 409))[0]
            except AssertionError as error:
                return str(error)
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda item: request(*item), [(second_team["id"], second_token), (third_team["id"], third_token)]))
        self.assertEqual(results.count(201), 1, f"Uma única solicitação deve ocupar a última vaga: {results}")
        self.assertTrue(all(result in (201, 422, 409) for result in results), results)
        rows = call("GET", f"/tournaments/{tournament['id']}/registrations", token=self.org_token)[1]
        self.assertLessEqual(sum(row["status"] in ("pending", "approved") for row in rows), 2)

    def _registered_teams(self, label, count):
        tournament = self.tournament(label, fmt="eliminatoria", capacity=count)
        teams = [self.team(f"{label}{index}") for index in range(count)]
        for token, _, team in teams:
            self.registration(tournament, team, token)
            self.approve(tournament, team)
        return tournament, teams

    def test_CHAMP_01_03_04_05_06_07_pending_and_rejected_never_generate_matches(self):
        tournament = self.tournament("filterbracket", fmt="eliminatoria", capacity=4)
        approved = [self.team(f"approved{index}") for index in range(2)]
        pending = self.team("pending")
        rejected = self.team("rejected")
        for token, _, team in approved + [pending, rejected]:
            self.registration(tournament, team, token)
        self.approve(tournament, rejected[2], status="rejected", reason="Não elegível")
        for token, _, team in approved:
            self.approve(tournament, team)
        matches = self.generate(tournament)[1]
        self.assertEqual(len(matches), 1)
        self.assertEqual({matches[0]["team_a_id"], matches[0]["team_b_id"]}, {approved[0][2]["id"], approved[1][2]["id"]})
        self.assertEqual(call("POST", f"/tournaments/{tournament['id']}/generate-matches", {}, self.org_token, expected=(409,))[0], 409)

    def test_CHAMP_04_08_09_11_12_14_15_four_team_knockout_advances_only_winners(self):
        tournament, teams = self._registered_teams("ko4", 4)
        user_token = teams[0][0]
        matches = self.generate(tournament)[1]
        self.assertEqual(len(matches), 2)
        call("POST", f"/matches/{matches[0]['id']}/result", {"score_a": 1, "score_b": 1, "finalizar": True}, self.org_token, expected=(422,))
        self.next_round(tournament, expected=(422,))
        call("POST", f"/matches/{matches[0]['id']}/result", {"score_a": 2, "score_b": 1, "finalizar": True}, user_token, expected=(403,))
        self.result(matches[0])
        self.result(matches[1], 0, 3)
        all_matches = self.next_round(tournament)[1]
        final = [match for match in all_matches if match["rodada"] == 2]
        self.assertEqual(len(final), 1)
        winners = {matches[0]["team_a_id"], matches[1]["team_b_id"]}
        self.assertEqual({final[0]["team_a_id"], final[0]["team_b_id"]}, winners)
        self.result(final[0])
        self.assertEqual(call("GET", f"/tournaments/{tournament['id']}")[1]["status"], "FINALIZADO")
        self.next_round(tournament, expected=(409,))

    def test_CHAMP_04_14_15_17_eight_team_knockout_has_three_complete_rounds(self):
        tournament, teams = self._registered_teams("ko8", 8)
        round1 = self.generate(tournament)[1]
        self.assertEqual(len(round1), 4)
        for match in round1:
            self.result(match)
        round2 = [match for match in self.next_round(tournament)[1] if match["rodada"] == 2]
        self.assertEqual(len(round2), 2)
        for match in round2:
            self.result(match, 0, 2)
        final = [match for match in self.next_round(tournament)[1] if match["rodada"] == 3]
        self.assertEqual(len(final), 1)
        self.result(final[0])
        self.assertEqual(call("GET", f"/tournaments/{tournament['id']}")[1]["status"], "FINALIZADO")

    def test_CHAMP_20_five_team_bye_advances_without_duplicate_or_invalid_fixture(self):
        tournament, teams = self._registered_teams("ko5", 5)
        first = self.generate(tournament)[1]
        self.assertEqual(len(first), 3)
        byes = [match for match in first if match["team_b_id"] is None]
        self.assertEqual(len(byes), 1)
        self.assertEqual(byes[0]["status"], "FINALIZADO")
        for match in first:
            if match["team_b_id"] is not None:
                self.result(match)
        round2 = [match for match in self.next_round(tournament)[1] if match["rodada"] == 2]
        team_ids = [team[2]["id"] for team in teams]
        for match in round2:
            self.assertNotEqual(match["team_a_id"], match["team_b_id"])
            self.assertIn(match["team_a_id"], team_ids)
            if match["team_b_id"] is not None:
                self.assertIn(match["team_b_id"], team_ids)
        participants = {match["team_a_id"] for match in round2} | {match["team_b_id"] for match in round2 if match["team_b_id"]}
        self.assertEqual(len(participants), 3)

    def test_CHAMP_02_04_10_13_17_21_round_robin_four_teams_have_six_unique_games(self):
        tournament = self.tournament("rr4", fmt="pontos_corridos", capacity=4)
        teams = [self.team(f"rr{index}") for index in range(4)]
        for token, _, team in teams:
            self.registration(tournament, team, token)
            self.approve(tournament, team)
        matches = self.generate(tournament)[1]
        self.assertEqual(len(matches), 6)
        pairs = [frozenset((match["team_a_id"], match["team_b_id"])) for match in matches]
        self.assertEqual(len(set(pairs)), 6)
        for team in teams:
            team_id = team[2]["id"]
            self.assertEqual(sum(team_id in pair for pair in pairs), 3)
        for index, match in enumerate(matches):
            self.result(match, 1 if index % 2 else 2, 1)
        self.assertEqual(call("GET", f"/tournaments/{tournament['id']}")[1]["status"], "FINALIZADO")

    def test_CHAMP_15_result_cannot_change_after_next_round_exists(self):
        tournament, _ = self._registered_teams("lockedresult", 4)
        semis = self.generate(tournament)[1]
        self.result(semis[0])
        self.result(semis[1])
        self.next_round(tournament)
        call("POST", f"/matches/{semis[0]['id']}/result", {"score_a": 5, "score_b": 0, "finalizar": True}, self.org_token, expected=(409,))

    def test_ORG_01_02_03_04_admin_create_update_delete_entity_lifecycle(self):
        tournament = self.tournament("crud", capacity=3)
        changed = call("PUT", f"/tournaments/{tournament['id']}", {"nome": f"Changed {self.suffix}", "max_equipes": 4}, self.org_token)[1]
        self.assertEqual(changed["max_equipes"], 4)
        self.assertEqual(changed["nome"], f"Changed {self.suffix}")
        call("DELETE", f"/tournaments/{tournament['id']}", token=self.org_token, expected=(204,))
        call("GET", f"/tournaments/{tournament['id']}", expected=(404,))


if __name__ == "__main__":
    if os.getenv("ENVIRONMENT") != "test" or os.getenv("ARENAHUB_TEST_MODE") != "1":
        raise SystemExit("Bloqueado: use scripts/test_environment.py integration")
    _, database_kind = validate_test_database()
    if not BASE.startswith("http://127.0.0.1:"):
        raise SystemExit("Bloqueado: BASE deve apontar para API local")
    ready_status, ready = call("GET", "/_test/ready")
    if ready_status != 200 or ready != {"environment": "test", "database": database_kind, "ready": True}:
        raise SystemExit(f"API did not confirm expected local test database: {database_kind}")
    unittest.main(argv=[sys.argv[0]], verbosity=2)

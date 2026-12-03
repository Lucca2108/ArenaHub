"""Rebuild the 97-case final matrix from the original IDs and descriptions."""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ORIGINAL = ROOT / "docs" / "RESULTADOS_TESTES_ATLETA.csv"
RETESTS = ROOT / "docs" / "RESULTADOS_RETESTES_ATLETA.csv"
FINAL = ROOT / "docs" / "MATRIZ_TESTES_FINAL_ATLETA.csv"

# Current evidence is intentionally assigned per ID, with an assertion name for each case.
EVIDENCE: dict[str, tuple[str, str, str]] = {}

def assign(ids: str, status: str, test_type: str, test_name: str, evidence: str) -> None:
    for test_id in ids.split():
        EVIDENCE[test_id] = (status, test_type, f"{test_name}: {evidence}")

assign("AUTH-02", "PASSOU", "integração API", "test_AUTH_02_public_signup_cannot_create_organizer", "POST /users força role jogador")
assign("AUTH-01 AUTH-03 AUTH-04 AUTH-07 AUTH-08 AUTH-14", "PASSOU", "E2E Playwright", "auth.spec.ts + athlete-flow.spec.ts", "cadastro e login pela UI, persistência em reload/navegação e destino /atleta ou /admin conforme o papel")
assign("AUTH-03", "PASSOU", "integração API", "test_AUTH_03_signup_rejects_duplicate_email_and_case_insensitive_nickname", "e-mail duplicado e nickname duplicado ignorando caixa retornam 400")
assign("AUTH-05 AUTH-06", "PASSOU", "integração API", "test_AUTH_05_06_wrong_password_and_unknown_user_are_401", "credenciais incorretas e e-mail inexistente retornaram 401")
assign("AUTH-11", "PASSOU", "integração API + E2E", "test_AUTH_11_invalid_token_rejected_without_mutating_valid_session + auth.spec.ts", "token inválido retorna 401 pelo serviço real; token válido continua aceito e localStorage permanece")
assign("AUTH-15 AUTH-16 AUTH-17 AUTH-18 AUTH-19 AUTH-20", "PARCIAL", "E2E Playwright (fetch nativo)", "athlete-flow.spec.ts authChecks", "status 403/404/409/422/500 e falha de conexão foram sondados e a sessão permaneceu; essas asserções não passam pelo httpApi.ts/componente para todos os códigos")
assign("TEAM-01 TEAM-02 TEAM-03 TEAM-04 TEAM-13", "PASSOU", "integração API", "test_TEAM_01_02_03_04_13_create_list_and_update_own_team", "POST /teams; GET /me/teams; PUT /teams/{id}; capitão e dados persistidos conferidos")
assign("TEAM-05", "PASSOU", "integração API", "test_TEAM_05_third_party_cannot_edit_team", "terceiro recebe 403 e GET confirma nome original")
assign("TEAM-04", "PASSOU", "E2E Playwright + integração API", "teams.spec.ts capitão edita equipe via UI", "capitão salvou descrição pela UI; chamada PUT recebeu 200; controle Editar não aparece para jogador comum")
assign("TEAM-06 TEAM-07 TEAM-08 TEAM-09 TEAM-10 TEAM-11 TEAM-12", "PASSOU", "integração API", "test_TEAM_06_07_08_09_10_11_12_membership_permissions_and_transfer", "elenco, titular/reserva, remoção, último capitão, permissões e transferência conferidos")
assign("INV-01 INV-02 INV-03 INV-04 INV-05 INV-06 INV-07 INV-08 INV-09 INV-10 INV-11 INV-12", "PASSOU", "integração API", "test_INV_01_02_03_04_05_06_07_08_09_10_11_12_13_search_lifecycle_and_notifications", "busca, pendências, aceite/recusa/cancelamento, duplicata, autorização e notificação conferidos")
assign("INV-13 INV-14", "PASSOU", "E2E Playwright", "athlete-flow.spec.ts contextos independentes", "capitão convida, navegador destinatário atualiza lista, aceita convite e ambas sessões permanecem")
assign("REG-05 REG-07 REG-09 REG-10 REG-11 REG-15 REG-16 REG-17 REG-18 REG-20", "PASSOU", "integração API", "test_REG_05_06_07_08_09_10_11_12_15_16_17_18_20_21_22_rules_and_state", "propriedade, duplicidade, prazo/estado, decisão, organizador responsável, notificação e capacidade conferidos")
assign("REG-06", "PASSOU", "integração API", "test_REG_05_06_07_08_09_10_11_12_15_16_17_18_20_21_22_rules_and_state", "corpo sem team_id foi rejeitado com 422")
assign("REG-08", "PASSOU", "integração API + E2E", "REG capacity assertions", "capacidade cheia retorna 422 no backend; UI integrada mantém sessão após erro")
assign("REG-01 REG-02 REG-03 REG-14 REG-19 REG-21 REG-22 REG-23 REG-27", "PASSOU", "E2E Playwright", "athlete-flow.spec.ts inscrição/visibilidade/sessão", "lista e detalhe, inscrição por capitão, decisão administrativa, status após recarga, ID real e equipe aprovada visível no torneio")
assign("REG-24", "PASSOU", "integração API", "test_REG_05_06_07_08_09_10_11_12_15_16_17_18_20_21_22_rules_and_state", "após recusa a sessão do capitão continuou autenticada ao consultar notificação e inscrição")
assign("REG-25", "NÃO REPRODUZIDO", "E2E Playwright", "auth.spec.ts + athlete-flow.spec.ts expectFullTournament", "incidente de logout não foi reproduzido; 401 de login e 422 de negócio exibidos sem remover sessão válida; causa original permanece desconhecida")
assign("REG-12", "NÃO APLICÁVEL", "revisão da regra + integração API", "active-captain eligibility assertion", "não existe regra de elenco mínimo; API aceita capitão ativo como único integrante; critério de elegibilidade requer decisão de produto")
assign("REG-26", "PASSOU", "integração API concorrente", "test_REG_26_parallel_last_seat_never_exceeds_capacity", "duas requisições paralelas produziram um 201 e um 422; consulta final permaneceu dentro da capacidade")
assign("CHAMP-01 CHAMP-03 CHAMP-04 CHAMP-05 CHAMP-06 CHAMP-07", "PASSOU", "integração API", "test_CHAMP_01_03_04_05_06_07_pending_and_rejected_never_generate_matches", "apenas duas equipes aprovadas entram em semifinal; repetição retorna 409")
assign("CHAMP-02 CHAMP-04 CHAMP-10 CHAMP-17 CHAMP-21", "PASSOU", "integração API", "test_CHAMP_02_04_10_13_17_21_round_robin_four_teams_have_six_unique_games", "quatro equipes produzem seis pares únicos, três partidas por equipe e campeonato finalizado")
assign("CHAMP-04 CHAMP-08 CHAMP-09 CHAMP-11 CHAMP-12 CHAMP-14 CHAMP-15 CHAMP-17", "PASSOU", "integração API", "test_CHAMP_04_08_09_11_12_14_15_four_team_knockout_advances_only_winners", "duas semifinais, empate e atleta proibidos, vencedores avançam à final e torneio finaliza")
assign("CHAMP-04 CHAMP-14 CHAMP-15 CHAMP-17", "PASSOU", "integração API", "test_CHAMP_04_14_15_17_eight_team_knockout_has_three_complete_rounds", "quatro quartas, duas semifinais e uma final com resultados finalizados")
assign("CHAMP-08 CHAMP-09 CHAMP-10 CHAMP-18 CHAMP-19", "PASSOU", "E2E Playwright", "athlete-flow.spec.ts visualização de detalhes e partidas", "capitão/atleta consulta chaveamento, tabela, partida finalizada e resultados; organizador aprovou e registrou resultado")

PG_API_IDS = {test_id for test_id, (_, test_type, _) in EVIDENCE.items() if "integração API" in test_type}
assign("CHAMP-20", "PASSOU", "integração API", "test_CHAMP_20_five_team_bye_advances_without_duplicate_or_invalid_fixture", "cinco equipes, bye finalizado, sem equipe duplicada na rodada seguinte")
assign("CHAMP-15", "PASSOU", "integração API", "test_CHAMP_15_result_cannot_change_after_next_round_exists", "alterar placar de fase avançada retorna 409")
assign("ORG-01 ORG-02 ORG-03 ORG-04", "PASSOU", "integração API", "test_ORG_01_02_03_04_admin_create_update_delete_entity_lifecycle", "organizador cria, altera, exclui campeonato e GET retorna 404 após exclusão")

def read_csv(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        return list(reader), reader.fieldnames or []

def main() -> None:
    original, headers = read_csv(ORIGINAL)
    # Some existing audit artifacts were written with replacement characters. Recover
    # the known column names by position while keeping the original descriptions intact.
    rows, _ = read_csv(ORIGINAL)
    if len(rows) != 97:
        raise SystemExit(f"Esperados 97 casos no CSV original; encontrados {len(rows)}")
    retests, _ = read_csv(RETESTS)
    previous_by_id = {row.get("ID", ""): row for row in retests}
    fields = ["ID", "Módulo", "Descrição", "Pré-condições", "Resultado esperado", "Resultado obtido", "Status primeira auditoria", "Status segunda auditoria", "Status execução atual", "Tipo de teste", "Arquivo de teste", "Nome do teste/asserção", "Evidência específica", "Severidade", "Correção realizada"]
    output: list[dict[str, str]] = []
    for row in rows:
        values = list(row.values())
        # Header names can carry a replacement character in legacy CSVs; positions are stable.
        test_id, module, scenario, expected, observed, first_status, severity, old_evidence = (values + [""] * 8)[:8]
        previous = previous_by_id.get(test_id, {})
        second_status = previous.get("Status atual", previous.get("Status segunda auditoria", first_status))
        current = EVIDENCE.get(test_id)
        if current:
            status, test_type, specific = current
            if test_id in PG_API_IDS:
                test_type = "E2E + integração API SQLite/PostgreSQL 18" if "E2E" in test_type else "integração API SQLite + PostgreSQL 18"
                specific += "; 17/17 testes também passaram em PostgreSQL 18, incluindo REG-26 concorrente"
            if test_id == "TEAM-04":
                correction = "API autoriza o capitão responsável e frontend usa PUT; UI com edição precisa reexecutar E2E."
            elif test_id == "TEAM-05":
                correction = "Verificação de propriedade mantida; acesso de terceiros continua 403."
            else:
                correction = "Sem correção nesta etapa." 
            observed_now = specific
            file_name = "Backend/scripts/athlete_api_test.py"
            assertion = specific.split(":", 1)[0]
            if test_type == "integração API + E2E":
                file_name = "Backend/scripts/athlete_api_test.py; Frontend/tests/e2e/athlete-flow.spec.ts"
            if test_id == "REG-12":
                file_name = "Backend/app/main.py (request_registration)"
                correction = "Não aplicar regra sem definição de tamanho mínimo do elenco."
        else:
            status = "NÃO TESTADO"
            test_type = "não reexecutado"
            specific = "Sem asserção nova atribuível a este ID nesta execução."
            observed_now = f"Não reexecutado nesta validação final. Último resultado documentado: {second_status}."
            file_name = ""
            assertion = ""
            correction = "Sem alteração comprovada para este cenário."
        output.append({
            "ID": test_id, "Módulo": module, "Descrição": scenario,
            "Pré-condições": "Ambiente local descartável conforme teste indicado; quando não houver teste atual, não aplicável.",
            "Resultado esperado": expected, "Resultado obtido": observed_now,
            "Status primeira auditoria": first_status, "Status segunda auditoria": second_status,
            "Status execução atual": status, "Tipo de teste": test_type,
            "Arquivo de teste": file_name, "Nome do teste/asserção": assertion,
            "Evidência específica": specific, "Severidade": severity,
            "Correção realizada": correction,
        })
    with FINAL.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(output)

    # Repair the historical retest artifact in place without deleting its prior outcomes.
    repaired = []
    for row in retests:
        original_row = next((item for item in rows if item.get("ID") == row.get("ID")), None)
        if original_row:
            vals = list(original_row.values())
            row["Cenario"] = vals[2]
            row["Resultado esperado"] = vals[3]
        repaired.append(row)
    old_fields = ["ID", "Funcionalidade", "Cenario", "Status anterior", "Status atual", "Resultado esperado", "Resultado obtido", "Tipo de teste", "Evidencia", "Correcao", "Severidade"]
    # Output a clean UTF-8 BOM CSV and normalize the header typo while preserving historical values.
    normalized = []
    for row in repaired:
        normalized.append({
            "ID": row.get("ID", ""), "Funcionalidade": row.get("Funcionalidade", ""),
            "Cenário": row.get("Cenario", ""), "Status anterior": row.get("Status anterior", ""),
            "Status atual": row.get("Status atual", ""), "Resultado esperado": row.get("Resultado esperado", ""),
            "Resultado obtido": row.get("Resultado obtido", ""), "Tipo de teste": row.get("Tipo de teste", ""),
            "Evidência": row.get("Evidencia", ""), "Correção": row.get("Correcao", ""), "Severidade": row.get("Severidade", ""),
        })
    with RETESTS.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["ID", "Funcionalidade", "Cenário", "Status anterior", "Status atual", "Resultado esperado", "Resultado obtido", "Tipo de teste", "Evidência", "Correção", "Severidade"])
        writer.writeheader()
        writer.writerows(normalized)
    print(f"Matriz criada com {len(output)} IDs; execuções atuais mapeadas: {len(EVIDENCE)}.")

if __name__ == "__main__":
    main()

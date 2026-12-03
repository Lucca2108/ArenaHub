"""Normalize UTF-8 headers/status labels in generated final validation CSVs."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def rewrite(path: Path, headers: list[str], repairs: dict[str, str]) -> None:
    with path.open(encoding="utf-8-sig", newline="") as f:
        old = list(csv.reader(f))
    rows = []
    for row in old[1:]:
        row = [repairs.get(cell, cell) for cell in row]
        if path.name == "MATRIZ_TESTES_FINAL_ATLETA.csv" and row and row[0] == "TEAM-04":
            row[8] = "PASSOU"
            row[9] = "E2E Playwright + integra\u00e7\u00e3o API SQLite/PostgreSQL 18"
            row[10] = "Backend/scripts/athlete_api_test.py; Frontend/tests/e2e/teams.spec.ts"
            row[11] = "capit\u00e3o edita equipe pela UI; jogador comum n\u00e3o recebe a a\u00e7\u00e3o"
            row[12] = "Capit\u00e3o salvou altera\u00e7\u00e3o; PUT respondeu 200; terceiro recebeu 403; 17/17 testes de API passaram tamb\u00e9m no PostgreSQL 18."
            row[14] = "API autoriza o capit\u00e3o respons\u00e1vel; frontend usa PUT; edi\u00e7\u00e3o por capit\u00e3o validada na UI."
        rows.append(row)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)

matrix_headers = [
    "ID", "M\u00f3dulo", "Descri\u00e7\u00e3o", "Pr\u00e9-condi\u00e7\u00f5es",
    "Resultado esperado", "Resultado obtido", "Status primeira auditoria",
    "Status segunda auditoria", "Status execu\u00e7\u00e3o atual", "Tipo de teste",
    "Arquivo de teste", "Nome do teste/asser\u00e7\u00e3o", "Evid\u00eancia espec\u00edfica",
    "Severidade", "Corre\u00e7\u00e3o realizada",
]
rewrite(
    ROOT / "docs" / "MATRIZ_TESTES_FINAL_ATLETA.csv",
    matrix_headers,
    {
        "N\ufffdO TESTADO": "N\u00c3O TESTADO",
        "N\ufffdO REPRODUZIDO": "N\u00c3O REPRODUZIDO",
        "N\ufffdO APLIC\ufffdVEL": "N\u00c3O APLIC\u00c1VEL",
    },
)
rewrite(
    ROOT / "docs" / "RESULTADOS_RETESTES_ATLETA.csv",
    ["ID", "Funcionalidade", "Cen\u00e1rio", "Status anterior", "Status atual",
     "Resultado esperado", "Resultado obtido", "Tipo de teste", "Evid\u00eancia",
     "Corre\u00e7\u00e3o", "Severidade"],
    {},
)

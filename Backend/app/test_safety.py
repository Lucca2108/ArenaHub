"""Fail-closed validation for databases used by local test processes."""
from __future__ import annotations

import os
from pathlib import Path
from sqlalchemy.engine import make_url


def validate_test_database() -> tuple[str, str]:
    """Return (URL, dialect) only for an explicitly isolated local test DB."""
    if os.getenv("ENVIRONMENT") != "test":
        raise RuntimeError("Banco de testes bloqueado: ENVIRONMENT=test é obrigatório.")
    url_text = os.getenv("TEST_DATABASE_URL", "").strip()
    root_text = os.getenv("ARENAHUB_TEST_ROOT", "").strip()
    if not url_text or not root_text:
        raise RuntimeError("Banco de testes bloqueado: TEST_DATABASE_URL e ARENAHUB_TEST_ROOT são obrigatórios.")

    url = make_url(url_text)
    root = Path(root_text).resolve()
    if url.get_backend_name() == "sqlite":
        if not url.database or url.database == ":memory:":
            raise RuntimeError("Use arquivo SQLite descartável, não banco implícito/em memória.")
        database = Path(url.database).resolve()
        try:
            database.relative_to(root)
        except ValueError as exc:
            raise RuntimeError("SQLite de teste precisa estar dentro de ARENAHUB_TEST_ROOT.") from exc
        if database.suffix.lower() not in {".db", ".sqlite", ".sqlite3"}:
            raise RuntimeError("Arquivo de teste SQLite precisa ter extensão .db, .sqlite ou .sqlite3.")
        return url_text, "sqlite"

    if url.get_backend_name() in {"postgresql", "postgres"}:
        host = (url.host or "").lower()
        if host not in {"localhost", "127.0.0.1", "::1"}:
            raise RuntimeError("Banco PostgreSQL remoto bloqueado durante testes.")
        if not (url.database or "").startswith("arenahub_test_"):
            raise RuntimeError("PostgreSQL de teste precisa usar database com prefixo arenahub_test_.")
        return url_text, "postgresql-local"

    raise RuntimeError(f"Dialeto de banco não permitido em teste: {url.get_backend_name()}.")


def test_mode_enabled() -> bool:
    return os.getenv("ENVIRONMENT") == "test"

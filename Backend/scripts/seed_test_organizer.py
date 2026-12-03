"""Create a single organizer fixture only in the verified local test DB."""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.auth import hash_password  # noqa: E402
from app.database import SessionLocal  # noqa: E402
from app.models import User  # noqa: E402
from app.test_safety import validate_test_database  # noqa: E402


def main() -> None:
    validate_test_database()
    if os.getenv("ARENAHUB_TEST_MODE") != "1":
        raise RuntimeError("Seed bloqueado fora do wrapper de testes locais.")
    email = "organizer@e2e.example.com"
    password = "ArenaHub-E2E-Only-2026"
    db = SessionLocal()
    try:
        if db.query(User).filter_by(email=email).first():
            raise RuntimeError("Fixture do organizador já existe; banco temporário inesperado/reutilizado.")
        db.add(User(nome="Organizador E2E", nickname="organizer_e2e", email=email,
                    senha_hash=hash_password(password), role="organizador"))
        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    main()

"""Non-connecting tests for the fail-closed test DB policy."""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.test_safety import validate_test_database


class DatabaseSafetyTests(unittest.TestCase):
    def test_accepts_sqlite_file_inside_temporary_root(self):
        with tempfile.TemporaryDirectory(prefix="arenahub-test-") as root:
            url = "sqlite:///" + (Path(root) / "test.sqlite3").as_posix()
            with patch.dict(os.environ, {"ENVIRONMENT": "test", "ARENAHUB_TEST_ROOT": root, "TEST_DATABASE_URL": url}):
                self.assertEqual(validate_test_database(), (url, "sqlite"))

    def test_rejects_remote_postgres_without_connecting(self):
        values = {
            "ENVIRONMENT": "test",
            "ARENAHUB_TEST_ROOT": tempfile.gettempdir(),
            "TEST_DATABASE_URL": "postgresql://fake:fake@db.example.invalid/arenahub_test_remote",
        }
        with patch.dict(os.environ, values):
            with self.assertRaisesRegex(RuntimeError, "remoto bloqueado"):
                validate_test_database()

    def test_rejects_sqlite_outside_temporary_root(self):
        with tempfile.TemporaryDirectory(prefix="arenahub-test-") as root:
            outside = Path(root).parent / "must-not-be-created.sqlite3"
            with patch.dict(os.environ, {"ENVIRONMENT": "test", "ARENAHUB_TEST_ROOT": root, "TEST_DATABASE_URL": "sqlite:///" + outside.as_posix()}):
                with self.assertRaisesRegex(RuntimeError, "dentro de ARENAHUB_TEST_ROOT"):
                    validate_test_database()

    def test_rejects_implicit_database_environment(self):
        with patch.dict(os.environ, {"ENVIRONMENT": "development", "DATABASE_URL": "postgresql://fake@db.example.invalid/prod"}, clear=False):
            os.environ.pop("TEST_DATABASE_URL", None)
            with self.assertRaisesRegex(RuntimeError, "ENVIRONMENT=test"):
                validate_test_database()

    def test_rejects_non_test_database_name_on_local_postgres(self):
        values = {
            "ENVIRONMENT": "test",
            "ARENAHUB_TEST_ROOT": tempfile.gettempdir(),
            "TEST_DATABASE_URL": "postgresql://fake:fake@localhost/arenahub_dev",
        }
        with patch.dict(os.environ, values):
            with self.assertRaisesRegex(RuntimeError, "prefixo arenahub_test_"):
                validate_test_database()


if __name__ == "__main__":
    unittest.main(verbosity=2)

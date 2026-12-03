"""Run local API checks with a fresh, fail-closed SQLite database.

Usage: python scripts/test_environment.py smoke
The temporary database and server are removed/stopped after the run.
"""
from __future__ import annotations

import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
ROOT = BACKEND.parent
sys.path.insert(0, str(BACKEND))


def local_test_environment(test_root: Path, database_url: str | None = None) -> dict[str, str]:
    database = test_root / "arenahub-test.sqlite3"
    database_url = database_url or ("sqlite:///" + database.resolve().as_posix())
    env = {
        "PATH": os.environ.get("PATH", ""),
        "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
        "WINDIR": os.environ.get("WINDIR", ""),
        "LOCALAPPDATA": os.environ.get("LOCALAPPDATA", ""),
        "APPDATA": os.environ.get("APPDATA", ""),
        "USERPROFILE": os.environ.get("USERPROFILE", ""),
        "TEMP": os.environ.get("TEMP", str(test_root)),
        "TMP": os.environ.get("TMP", str(test_root)),
        "ENVIRONMENT": "test",
        "ARENAHUB_TEST_MODE": "1",
        "ARENAHUB_TEST_ROOT": str(test_root.resolve()),
        "TEST_DATABASE_URL": database_url,
        "DATABASE_URL": database_url,
        "SECRET_KEY": secrets.token_urlsafe(48),
        "PYTHONPATH": str(BACKEND),
        "PYTHONUNBUFFERED": "1",
        "ACCESS_TOKEN_EXPIRE_MINUTES": "60",
    }
    # Revalidate the exact URL passed to all child processes before any writes.
    from app.test_safety import validate_test_database

    old = os.environ.copy()
    os.environ.update(env)
    try:
        validate_test_database()
    finally:
        os.environ.clear()
        os.environ.update(old)
    return env


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def wait_ready(base_url: str, process: subprocess.Popen, timeout: float = 35, database_kind: str = "sqlite") -> None:
    until = time.monotonic() + timeout
    last_error: Exception | None = None
    while time.monotonic() < until:
        if process.poll() is not None:
            raise RuntimeError(f"API encerrou antes de ficar pronta (código {process.returncode}).")
        try:
            with urllib.request.urlopen(base_url + "/_test/ready", timeout=2) as response:
                import json

                value = json.loads(response.read())
            if value == {"environment": "test", "database": database_kind, "ready": True}:
                return
            raise RuntimeError("API não confirmou o SQLite de teste esperado.")
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            last_error = exc
            time.sleep(0.25)
    raise RuntimeError(f"API não ficou pronta: {last_error}")


def run_local_api_script(script: str, *, seed_organizer: bool = False, database_url: str | None = None) -> int:
    test_root = Path(tempfile.mkdtemp(prefix="arenahub-test-"))
    api = None
    try:
        env = local_test_environment(test_root, database_url)
        # The Alembic child inherits explicit test-only environment, never .env's DB URL.
        subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BACKEND, env=env, check=True)
        if seed_organizer:
            subprocess.run([sys.executable, "scripts/seed_test_organizer.py"], cwd=BACKEND, env=env, check=True)
        port = free_port()
        base_url = f"http://127.0.0.1:{port}"
        api = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
            cwd=BACKEND,
            env=env,
        )
        database_kind = "postgresql-local" if database_url and database_url.startswith(("postgresql:", "postgres:", "postgresql+")) else "sqlite"
        wait_ready(base_url, api, database_kind=database_kind)
        return subprocess.run(
            [sys.executable, f"scripts/{script}", base_url], cwd=BACKEND, env=env, check=False
        ).returncode
    finally:
        if api and api.poll() is None:
            api.terminate()
            try:
                api.wait(timeout=8)
            except subprocess.TimeoutExpired:
                api.kill()
                api.wait(timeout=5)
        shutil.rmtree(test_root, ignore_errors=True)


def run_smoke() -> int:
    return run_local_api_script("smoke_test.py")


def run_integration() -> int:
    return run_local_api_script("athlete_api_test.py", seed_organizer=True)


def run_postgres_integration() -> int:
    database_url = os.getenv("ARENAHUB_DISPOSABLE_PG_URL", "").strip()
    if not database_url:
        print("BLOQUEADO: defina ARENAHUB_DISPOSABLE_PG_URL para um banco temporário arenahub_test_* local.", file=sys.stderr)
        return 2
    return run_local_api_script("athlete_api_test.py", seed_organizer=True, database_url=database_url)


def run_postgres_legacy_migration() -> int:
    database_url = os.getenv("ARENAHUB_DISPOSABLE_PG_URL", "").strip()
    if not database_url:
        print("BLOQUEADO: defina ARENAHUB_DISPOSABLE_PG_URL para um banco temporário arenahub_test_* local.", file=sys.stderr)
        return 2
    test_root = Path(tempfile.mkdtemp(prefix="arenahub-test-pg-migration-"))
    try:
        env = local_test_environment(test_root, database_url)
        subprocess.run([sys.executable, "-m", "alembic", "upgrade", "0002_frontend_contract"], cwd=BACKEND, env=env, check=True)
        subprocess.run([sys.executable, "scripts/migration_postgres_legacy_test.py", "seed"], cwd=BACKEND, env=env, check=True)
        subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BACKEND, env=env, check=True)
        return subprocess.run([sys.executable, "scripts/migration_postgres_legacy_test.py", "assert"], cwd=BACKEND, env=env, check=False).returncode
    finally:
        shutil.rmtree(test_root, ignore_errors=True)


def run_admin_regression() -> int:
    return run_local_api_script("admin_regression_probe.py", seed_organizer=True)


def run_auth_restart_probe() -> int:
    """Verify stable test SECRET_KEY preserves tokens across process restarts."""
    test_root = Path(tempfile.mkdtemp(prefix="arenahub-test-auth-restart-"))
    api = None
    try:
        env = local_test_environment(test_root)
        subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BACKEND, env=env, check=True)
        subprocess.run([sys.executable, "scripts/seed_test_organizer.py"], cwd=BACKEND, env=env, check=True)
        port = free_port()
        base_url = f"http://127.0.0.1:{port}"

        def start(server_env: dict[str, str]):
            process = subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
                cwd=BACKEND, env=server_env,
            )
            wait_ready(base_url, process)
            return process

        def stop(process: subprocess.Popen) -> None:
            process.terminate()
            process.wait(timeout=8)

        api = start(env)
        payload = json.dumps({"email": "organizer@e2e.example.com", "senha": "ArenaHub-E2E-Only-2026"}).encode()
        request = urllib.request.Request(base_url + "/auth/login", data=payload, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=5) as response:
            token = json.loads(response.read())["access_token"]
        stop(api)
        api = start(env)
        profile = urllib.request.Request(base_url + "/users/me", headers={"Authorization": f"Bearer {token}"})
        with urllib.request.urlopen(profile, timeout=5) as response:
            if response.status != 200:
                raise RuntimeError("Session token did not survive a process restart with the same test SECRET_KEY.")
        stop(api)
        rotated_env = env | {"SECRET_KEY": secrets.token_urlsafe(48)}
        api = start(rotated_env)
        try:
            urllib.request.urlopen(profile, timeout=5)
        except urllib.error.HTTPError as exc:
            if exc.code != 401:
                raise RuntimeError(f"Expected 401 after controlled test-key rotation, got {exc.code}.") from exc
        else:
            raise RuntimeError("A token signed by the previous SECRET_KEY survived controlled key rotation.")
        print("AUTH restart probe passed: same test key preserved session; controlled key rotation returned 401.")
        return 0
    finally:
        if api and api.poll() is None:
            api.terminate()
            try:
                api.wait(timeout=8)
            except subprocess.TimeoutExpired:
                api.kill()
                api.wait(timeout=5)
        shutil.rmtree(test_root, ignore_errors=True)


def run_legacy_migration() -> int:
    test_root = Path(tempfile.mkdtemp(prefix="arenahub-test-migration-"))
    try:
        env = local_test_environment(test_root)
        subprocess.run([sys.executable, "-m", "alembic", "upgrade", "0002_frontend_contract"], cwd=BACKEND, env=env, check=True)
        subprocess.run([sys.executable, "scripts/migration_legacy_test.py", "seed"], cwd=BACKEND, env=env, check=True)
        subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BACKEND, env=env, check=True)
        return subprocess.run([sys.executable, "scripts/migration_legacy_test.py", "assert"], cwd=BACKEND, env=env, check=False).returncode
    finally:
        shutil.rmtree(test_root, ignore_errors=True)


def wait_frontend(base_url: str, process: subprocess.Popen, timeout: float = 90) -> None:
    until = time.monotonic() + timeout
    last_error: Exception | None = None
    while time.monotonic() < until:
        if process.poll() is not None:
            raise RuntimeError(f"Frontend encerrou antes de ficar pronto (código {process.returncode}).")
        try:
            with urllib.request.urlopen(base_url, timeout=3) as response:
                if response.status < 500:
                    return
        except urllib.error.HTTPError as exc:
            if exc.code < 500:
                return
            last_error = exc
        except (urllib.error.URLError, TimeoutError) as exc:
            last_error = exc
        time.sleep(0.5)
    raise RuntimeError(f"Frontend não ficou pronto: {last_error}")


def sanitize_traces(frontend: Path) -> None:
    """Redact auth headers, JWT-like strings, and E2E passwords in trace archives."""
    patterns = [
        (re.compile(rb"(?i)(bearer\s+)[A-Za-z0-9._~-]+"), rb"\1[REDACTED]"),
        (re.compile(rb"(?i)(\"(?:name|key)\"\s*:\s*\"authorization\"\s*,\s*\"value\"\s*:\s*\")[^\"]*"), rb"\1[REDACTED]"),
        (re.compile(rb"ArenaHub-E2E-Only-2026|ArenaHub-Test-Only-2026"), b"[REDACTED]"),
    ]
    roots = [frontend / "test-results", frontend / "playwright-report"]
    for results in roots:
        if not results.exists():
            continue
        for archive in results.rglob("trace.zip"):
            temporary = archive.with_suffix(".sanitized.zip")
            with zipfile.ZipFile(archive, "r") as source, zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as target:
                for entry in source.infolist():
                    payload = source.read(entry.filename)
                    for pattern, replacement in patterns:
                        payload = pattern.sub(replacement, payload)
                    target.writestr(entry, payload)
            temporary.replace(archive)
        for artifact in results.rglob("*"):
            if artifact.is_file() and artifact.suffix.lower() in {".md", ".json", ".html"}:
                payload = artifact.read_bytes()
                for pattern, replacement in patterns:
                    payload = pattern.sub(replacement, payload)
                artifact.write_bytes(payload)


def run_e2e(show_ui: bool = False, mode: str = "api", spec: str | None = None) -> int:
    frontend = ROOT / "Frontend"
    playwright_cli = frontend / "node_modules" / "@playwright" / "test" / "cli.js"
    next_cli = frontend / "node_modules" / "next" / "dist" / "bin" / "next"
    node = shutil.which("node")
    if not node or not playwright_cli.exists() or not next_cli.exists():
        raise RuntimeError("Node, Next.js ou Playwright não está instalado neste projeto.")

    test_root = Path(tempfile.mkdtemp(prefix="arenahub-test-"))
    frontend_dist_dir = f".next-e2e-{test_root.name}"
    tsconfig_path = frontend / "tsconfig.json"
    tsconfig_before = tsconfig_path.read_bytes()
    api = web = None
    try:
        env = local_test_environment(test_root)
        subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BACKEND, env=env, check=True)
        subprocess.run([sys.executable, "scripts/seed_test_organizer.py"], cwd=BACKEND, env=env, check=True)

        api_port, web_port = free_port(), free_port()
        api_url, web_url = f"http://127.0.0.1:{api_port}", f"http://127.0.0.1:{web_port}"
        api = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(api_port)],
            cwd=BACKEND, env=env,
        )
        wait_ready(api_url, api)

        web_env = env | {
            "API_URL": api_url,
            "NEXT_PUBLIC_DATA_MODE": mode,
            "NEXT_DIST_DIR": frontend_dist_dir,
            "PLAYWRIGHT_BASE_URL": web_url,
            "NEXT_TELEMETRY_DISABLED": "1",
        }
        # Fresh E2E DB: organizer fixture is id=1 and the first registered athlete is id=2.
        # Sign a genuinely expired test JWT with the same test-only key as the API.
        from jose import jwt
        web_env["E2E_EXPIRED_TOKEN"] = jwt.encode(
            {"sub": "2", "role": "jogador", "exp": datetime.now(timezone.utc) - timedelta(minutes=5)},
            env["SECRET_KEY"], algorithm="HS256",
        )
        web = subprocess.Popen(
            [node, str(next_cli), "dev", "--hostname", "127.0.0.1", "--port", str(web_port)],
            cwd=frontend, env=web_env,
        )
        wait_frontend(web_url, web)

        command = [node, str(playwright_cli), "test"]
        if spec:
            command.append(spec)
        elif mode == "mock":
            command.append("tests/e2e/mock.spec.ts")
        else:
            command.extend(["--grep-invert", "modo Mock"])
        if show_ui:
            command.append("--ui")
        result = subprocess.run(command, cwd=frontend, env=web_env, check=False)
        sanitize_traces(frontend)
        return result.returncode
    finally:
        for process in (web, api):
            if process and process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
        # Next adds generated type paths to tsconfig when a custom distDir is used.
        # Restore the original bytes only when those paths are the sole semantic change.
        try:
            current_tsconfig = json.loads(tsconfig_path.read_text(encoding="utf-8"))
            original_tsconfig = json.loads(tsconfig_before)
            includes = current_tsconfig.get("include", [])
            current_tsconfig["include"] = [item for item in includes if not item.startswith(f"{frontend_dist_dir}/")]
            if current_tsconfig == original_tsconfig:
                tsconfig_path.write_bytes(tsconfig_before)
        except (OSError, json.JSONDecodeError, AttributeError):
            pass
        shutil.rmtree(frontend / frontend_dist_dir, ignore_errors=True)
        shutil.rmtree(test_root, ignore_errors=True)


def main() -> int:
    if len(sys.argv) == 2 and sys.argv[1] == "smoke":
        return run_smoke()
    if len(sys.argv) == 2 and sys.argv[1] == "integration":
        return run_integration()
    if len(sys.argv) == 2 and sys.argv[1] == "postgres":
        return run_postgres_integration()
    if len(sys.argv) == 2 and sys.argv[1] == "postgres-migration":
        return run_postgres_legacy_migration()
    if len(sys.argv) == 2 and sys.argv[1] == "migration":
        return run_legacy_migration()
    if len(sys.argv) == 2 and sys.argv[1] == "admin":
        return run_admin_regression()
    if len(sys.argv) == 2 and sys.argv[1] == "auth-restart":
        return run_auth_restart_probe()
    if len(sys.argv) in {2, 3} and sys.argv[1] == "e2e":
        return run_e2e(show_ui="--ui" in sys.argv[2:])
    if len(sys.argv) in {2, 3} and sys.argv[1] == "mock":
        return run_e2e(show_ui="--ui" in sys.argv[2:], mode="mock")
    if len(sys.argv) in {2, 3} and sys.argv[1] == "teams":
        return run_e2e(show_ui="--ui" in sys.argv[2:], spec="tests/e2e/teams.spec.ts")
    if len(sys.argv) in {2, 3} and sys.argv[1] == "closure":
        return run_e2e(show_ui="--ui" in sys.argv[2:], spec="tests/e2e/auth-closure.spec.ts")
    if len(sys.argv) in {2, 3} and sys.argv[1] == "championships":
        return run_e2e(show_ui="--ui" in sys.argv[2:], spec="tests/e2e/championship-closure.spec.ts")
    if len(sys.argv) in {2, 3} and sys.argv[1] == "responsive":
        return run_e2e(show_ui="--ui" in sys.argv[2:], spec="tests/e2e/responsive.spec.ts")
    if len(sys.argv) in {2, 3} and sys.argv[1] == "visual":
        return run_e2e(show_ui="--ui" in sys.argv[2:], spec="tests/e2e/visual-closure.spec.ts")
    if len(sys.argv) in {2, 3} and sys.argv[1] == "header":
        return run_e2e(show_ui="--ui" in sys.argv[2:], spec="tests/e2e/header-access.spec.ts")
    if len(sys.argv) != 2 or sys.argv[1] not in {"smoke", "e2e"}:
        print("Uso: python scripts/test_environment.py smoke|integration|postgres|migration|postgres-migration|admin|auth-restart|e2e|mock|teams|closure|championships|responsive|visual|header [--ui]", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

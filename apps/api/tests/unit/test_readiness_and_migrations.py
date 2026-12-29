"""Phase A1 RED tests: /health liveness, /ready dependency probe, and migrate.sh contract."""
from __future__ import annotations

from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import create_app

ROOT_DIR = Path(__file__).resolve().parents[4]
MIGRATE_SCRIPT = ROOT_DIR / "deploy" / "scripts" / "migrate.sh"
COMPOSE_FILE = ROOT_DIR / "deploy" / "docker-compose.yml"


@pytest.mark.asyncio
async def test_health_remains_lightweight_liveness_when_dependencies_fail() -> None:
    async def _fail() -> tuple[bool, str]:
        return False, "connection refused"

    app = create_app(db_health_check=_fail, tei_health_check=_fail)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_ready_returns_200_only_when_postgres_and_tei_are_healthy() -> None:
    async def _ok() -> tuple[bool, str]:
        return True, "ok"

    app = create_app(db_health_check=_ok, tei_health_check=_ok)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/ready")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ready"
    assert body["components"]["postgres"]["status"] == "ok"
    assert body["components"]["tei"]["status"] == "ok"


@pytest.mark.asyncio
async def test_ready_returns_503_with_diagnostics_when_postgres_unreachable() -> None:
    async def _db_fail() -> tuple[bool, str]:
        return False, "postgres connection refused"

    async def _tei_ok() -> tuple[bool, str]:
        return True, "ok"

    app = create_app(db_health_check=_db_fail, tei_health_check=_tei_ok)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/ready")
    assert resp.status_code == 503
    body = resp.json()
    assert body["status"] == "not_ready"
    assert body["components"]["postgres"]["status"] == "error"
    assert "refused" in body["components"]["postgres"]["error"]
    assert body["components"]["tei"]["status"] == "ok"


@pytest.mark.asyncio
async def test_ready_returns_503_with_diagnostics_when_tei_unreachable() -> None:
    async def _db_ok() -> tuple[bool, str]:
        return True, "ok"

    async def _tei_fail() -> tuple[bool, str]:
        return False, "tei timeout"

    app = create_app(db_health_check=_db_ok, tei_health_check=_tei_fail)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/ready")
    assert resp.status_code == 503
    body = resp.json()
    assert body["status"] == "not_ready"
    assert body["components"]["postgres"]["status"] == "ok"
    assert body["components"]["tei"]["status"] == "error"
    assert "timeout" in body["components"]["tei"]["error"]


def test_migrate_script_and_compose_service_contract() -> None:
    assert MIGRATE_SCRIPT.exists(), "deploy/scripts/migrate.sh is missing"
    src = MIGRATE_SCRIPT.read_text(encoding="utf-8")
    assert "set -euo pipefail" in src
    assert "alembic upgrade head" in src
    assert "procrastinate" in src
    assert "python -m procrastinate --app=app.workers.runner.app" in src
    assert "schema --apply" in src
    assert "|| true" not in src

    # Regression: Procrastinate CLI loader requires an App instance (not a factory function).
    import procrastinate
    from procrastinate.connector import BaseAsyncConnector

    loaded = procrastinate.App.from_path("app.workers.runner.app")
    assert isinstance(loaded, procrastinate.App)
    assert isinstance(loaded.connector, BaseAsyncConnector)

    compose = COMPOSE_FILE.read_text(encoding="utf-8")
    assert "  migrate:" in compose
    assert "service_completed_successfully" in compose
    assert "migrate.sh" in compose

"""Phase 7B tests: Procrastinate worker runner, Postgres init script, and Compose config."""
from __future__ import annotations

from pathlib import Path

from app.core.config import Settings, get_settings
from app.workers import runner as worker_runner

ROOT_DIR = Path(__file__).resolve().parents[4]


def test_worker_runner_builds_procrastinate_app(monkeypatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://ckg_app:pw@postgres:5432/ckg")
    get_settings.cache_clear()
    try:
        app = worker_runner.create_worker_app()
        assert app is not None
        assert worker_runner._to_psycopg_conninfo(Settings().database_url).startswith("postgresql://")
    finally:
        get_settings.cache_clear()


def test_postgres_init_script_uses_env_vars_and_on_error_stop() -> None:
    script = (ROOT_DIR / "deploy" / "postgres" / "01-init-roles.sh").read_text(encoding="utf-8")
    assert "ON_ERROR_STOP=1" in script
    assert "CKG_APP_PASSWORD:?CKG_APP_PASSWORD is required" in script
    assert "NOBYPASSRLS" in script
    assert "ckg_app_dev_only" not in script


def test_docker_compose_and_env_example_consistency() -> None:
    compose = (ROOT_DIR / "deploy" / "docker-compose.yml").read_text(encoding="utf-8")
    env_ex = (ROOT_DIR / "deploy" / ".env.example").read_text(encoding="utf-8")

    assert "./postgres/01-init-roles.sh:/docker-entrypoint-initdb.d/01-init-roles.sh:ro" in compose
    assert "CKG_STORAGE_BACKEND: ${CKG_STORAGE_BACKEND:-postgres}" in compose
    assert 'command: ["uv", "run", "python", "-m", "app.workers.runner"]' in compose
    assert "API_INTERNAL_URL: http://api:8000" in compose
    assert "CKG_STORAGE_BACKEND=postgres" in env_ex

"""Procrastinate worker entry point (`python -m app.workers.runner`)."""
from __future__ import annotations

import asyncio

from procrastinate import PsycopgConnector
from sqlalchemy import create_engine

from app.core.config import get_settings
from app.ingestion.connectors import PostgresCursorStore
from app.workers.tasks import PROCRASTINATE_SCHEMA, build_procrastinate_app


def _to_psycopg_conninfo(database_url: str) -> str:
    if database_url.startswith("postgresql+psycopg://"):
        return "postgresql://" + database_url[len("postgresql+psycopg://") :]
    return database_url


def create_worker_app():
    """Build the Procrastinate App configured with the isolated `procrastinate` schema."""
    settings = get_settings()
    conninfo = _to_psycopg_conninfo(settings.database_url)
    connector = PsycopgConnector(
        conninfo=conninfo,
        kwargs={"options": f"-c search_path={PROCRASTINATE_SCHEMA},public"},
    )
    app_engine = create_engine(settings.database_url, pool_pre_ping=True)
    audit_engine = (
        create_engine(settings.migration_database_url, pool_pre_ping=True)
        if settings.migration_database_url
        else app_engine
    )
    archive_dir = settings.audit_archive_dir or "/var/lib/ckg/audit-archive"
    cursor_store = PostgresCursorStore(engine=app_engine)
    return build_procrastinate_app(
        connector,
        schema=PROCRASTINATE_SCHEMA,
        audit_engine=audit_engine,
        audit_archive_dir=archive_dir,
        cursor_store=cursor_store,
    )


def __getattr__(name: str):
    """Lazily expose a Procrastinate `App` instance for CLI `--app=app.workers.runner.app`."""
    if name == "app":
        return create_worker_app()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


async def main() -> None:
    app = create_worker_app()
    async with app.open_async():
        await app.run_worker_async()


if __name__ == "__main__":
    asyncio.run(main())

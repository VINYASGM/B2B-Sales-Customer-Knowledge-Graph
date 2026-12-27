"""Procrastinate worker entry point (`python -m app.workers.runner`)."""
from __future__ import annotations

import asyncio

from procrastinate import PsycopgConnector

from app.core.config import get_settings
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
    return build_procrastinate_app(connector, schema=PROCRASTINATE_SCHEMA)


async def main() -> None:
    app = create_worker_app()
    async with app.open_async():
        await app.run_worker_async()


if __name__ == "__main__":
    asyncio.run(main())

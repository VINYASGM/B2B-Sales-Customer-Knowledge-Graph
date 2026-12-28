"""Async SQLAlchemy 2.0 session management, transaction-scoped RLS, and Procrastinate deferral."""
from __future__ import annotations

import json
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import Settings, get_settings


@dataclass(frozen=True, slots=True)
class RLSContext:
    """Transaction-scoped Row-Level Security parameters set via SET LOCAL."""

    tenant_id: str
    user_id: str
    territories: tuple[str, ...] = field(default_factory=tuple)
    bypass_territory_scope: bool = False

    def territories_csv(self) -> str:
        return ",".join(t.strip() for t in self.territories if t.strip())


def build_async_engine(settings: Settings | None = None) -> AsyncEngine:
    cfg = settings or get_settings()
    return create_async_engine(
        cfg.database_url,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20,
    )


def build_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False, autoflush=False)


async def apply_rls_context(session: AsyncSession, ctx: RLSContext) -> None:
    """Bind tenant, user, and territory scope to the current Postgres transaction using SET LOCAL."""
    if not ctx.tenant_id:
        raise ValueError("RLSContext.tenant_id must be non-empty.")

    await session.execute(
        text(
            """
            SELECT
                set_config('app.current_tenant_id', :tenant_id, true),
                set_config('app.current_user_id', :user_id, true),
                set_config('app.current_territories', :territories, true),
                set_config('app.bypass_territory_scope', :bypass_territory, true)
            """
        ),
        {
            "tenant_id": ctx.tenant_id,
            "user_id": ctx.user_id,
            "territories": ctx.territories_csv(),
            "bypass_territory": "true" if ctx.bypass_territory_scope else "false",
        },
    )


@asynccontextmanager
async def get_rls_session(
    session_factory: async_sessionmaker[AsyncSession],
    ctx: RLSContext,
) -> AsyncIterator[AsyncSession]:
    """Yield an AsyncSession inside a transaction with RLS variables applied."""
    async with session_factory() as session:
        async with session.begin():
            await apply_rls_context(session, ctx)
            yield session


async def defer_procrastinate_job(
    session: AsyncSession,
    task_name: str,
    args: dict[str, Any],
    *,
    queue: str = "default",
    priority: int = 0,
    lock: str | None = None,
    queueing_lock: str | None = None,
) -> int:
    """Enqueue a Procrastinate job atomically inside the active SQLAlchemy AsyncSession.

    Per ADR-0010, this invokes Procrastinate's SQL defer function directly on the open
    session rather than using PsycopgConnector's pool, preventing early commits or closes.
    """
    await session.execute(
        text("SELECT set_config('search_path', 'procrastinate, public', true)")
    )
    result = await session.execute(
        text(
            """
            SELECT unnest(
                procrastinate.procrastinate_defer_jobs_v2(
                    ARRAY[
                        ROW(
                            CAST(:queue_name AS character varying),
                            CAST(:task_name AS character varying),
                            CAST(:priority AS integer),
                            CAST(:lock AS text),
                            CAST(:queueing_lock AS text),
                            CAST(:args AS jsonb),
                            CAST(NULL AS timestamp with time zone),
                            CAST('ordered' AS procrastinate.procrastinate_lock_mode)
                        )::procrastinate.procrastinate_job_to_defer_v2
                    ]
                )
            )
            """
        ),
        {
            "queue_name": queue,
            "task_name": task_name,
            "priority": priority,
            "lock": lock,
            "queueing_lock": queueing_lock,
            "args": json.dumps(args, separators=(",", ":"), sort_keys=True),
        },
    )
    job_id = result.scalar_one()
    return int(job_id)


def build_rls_set_local_statements(ctx: RLSContext) -> Sequence[tuple[str, str]]:
    """Return deterministic (setting_name, value) pairs for testing or inspection."""
    return (
        ("app.current_tenant_id", ctx.tenant_id),
        ("app.current_user_id", ctx.user_id),
        ("app.current_territories", ctx.territories_csv()),
        ("app.bypass_territory_scope", "true" if ctx.bypass_territory_scope else "false"),
    )

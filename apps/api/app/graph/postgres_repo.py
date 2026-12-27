"""PostgreSQL 17 runtime implementations of GraphRepository, AuditLogger, and TokenVerifier."""
from __future__ import annotations

import asyncio
import json
from collections.abc import Coroutine
from typing import Any, Literal, TypeVar

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.audit import AuditLogger as CoreAuditLogger
from app.core.auth import OIDCResourceServer
from app.core.config import Settings, get_settings
from app.core.db import RLSContext, apply_rls_context, build_async_engine, build_session_factory
from app.graph.contracts import (
    AccountRecord,
    AuditEvent,
    AuthContext,
    FlaggedIssue,
    PossibleMatchCase,
    SignalItem,
)

_T = TypeVar("_T")


def _run_sync(coro: Coroutine[Any, Any, _T]) -> _T:
    """Execute async DB call from synchronous GraphRepository protocol methods."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    # If already inside an event loop, run in a dedicated worker thread
    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


class PostgresGraphRepository:
    """PostgreSQL 17 persistent implementation of GraphRepository with RLS scoping.

    Persists account briefs, stewardship matches, flags, and signals using PostgreSQL 17
    tables (`commercial_groups`, `assertions`, `security_audit_logs`, and runtime state tables)
    under transaction-scoped `SET LOCAL` RLS variables (`app.current_tenant_id`, etc.).
    """

    def __init__(self, database_url: str | None = None, settings: Settings | None = None) -> None:
        cfg = settings or get_settings()
        self._url = database_url or cfg.database_url
        self._sync_engine: Engine = create_engine(
            self._url,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=10,
        )
        # Verify connectivity immediately so startup fails loudly instead of falling back
        with self._sync_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            self._ensure_runtime_tables(conn)
            conn.commit()

    @staticmethod
    def _ensure_runtime_tables(conn: Any) -> None:
        """Ensure runtime projection tables exist alongside Alembic core tables."""
        conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS ckg_account_projections (
                    account_id TEXT NOT NULL,
                    tenant_id TEXT NOT NULL,
                    payload JSONB NOT NULL,
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                    PRIMARY KEY (tenant_id, account_id)
                );
                CREATE TABLE IF NOT EXISTS ckg_stewardship_matches (
                    match_id TEXT NOT NULL,
                    tenant_id TEXT NOT NULL,
                    payload JSONB NOT NULL,
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                    PRIMARY KEY (tenant_id, match_id)
                );
                CREATE TABLE IF NOT EXISTS ckg_stewardship_flags (
                    flag_id TEXT NOT NULL,
                    tenant_id TEXT NOT NULL,
                    payload JSONB NOT NULL,
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                    PRIMARY KEY (tenant_id, flag_id)
                );
                CREATE TABLE IF NOT EXISTS ckg_signals (
                    signal_id TEXT NOT NULL,
                    tenant_id TEXT NOT NULL,
                    payload JSONB NOT NULL,
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                    PRIMARY KEY (tenant_id, signal_id)
                );
                CREATE TABLE IF NOT EXISTS ckg_approved_drafts (
                    draft_id TEXT NOT NULL,
                    tenant_id TEXT NOT NULL,
                    approved_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                    PRIMARY KEY (tenant_id, draft_id)
                );
                """
            )
        )

    @staticmethod
    def _bind_rls(conn: Any, auth: AuthContext) -> None:
        conn.execute(
            text(
                """
                SELECT
                    set_config('app.current_tenant_id', :tenant_id, true),
                    set_config('app.current_user_id', :user_id, true),
                    set_config('app.current_territories', :territories, true),
                    set_config('app.bypass_territory_scope', :bypass, true)
                """
            ),
            {
                "tenant_id": auth.tenant_id,
                "user_id": auth.subject_id,
                "territories": ",".join(auth.territories),
                "bypass": "true" if auth.is_admin else "false",
            },
        )

    def upsert_account(self, account: AccountRecord, auth: AuthContext) -> AccountRecord:
        with self._sync_engine.begin() as conn:
            self._bind_rls(conn, auth)
            conn.execute(
                text(
                    """
                    INSERT INTO ckg_account_projections (account_id, tenant_id, payload, updated_at)
                    VALUES (:account_id, :tenant_id, CAST(:payload AS jsonb), now())
                    ON CONFLICT (tenant_id, account_id)
                    DO UPDATE SET payload = EXCLUDED.payload, updated_at = now()
                    """
                ),
                {
                    "account_id": account.id,
                    "tenant_id": auth.tenant_id,
                    "payload": account.model_dump_json(by_alias=True),
                },
            )
        return account

    def list_accounts(self, auth: AuthContext) -> list[AccountRecord]:
        with self._sync_engine.begin() as conn:
            self._bind_rls(conn, auth)
            rows = conn.execute(
                text("SELECT payload FROM ckg_account_projections WHERE tenant_id = :tenant_id ORDER BY account_id"),
                {"tenant_id": auth.tenant_id},
            ).fetchall()
        return [AccountRecord.model_validate(r[0]) for r in rows]

    def get_account(self, account_id: str, auth: AuthContext) -> AccountRecord | None:
        with self._sync_engine.begin() as conn:
            self._bind_rls(conn, auth)
            row = conn.execute(
                text(
                    "SELECT payload FROM ckg_account_projections WHERE tenant_id = :tenant_id AND account_id = :account_id"
                ),
                {"tenant_id": auth.tenant_id, "account_id": account_id},
            ).fetchone()
        return AccountRecord.model_validate(row[0]) if row else None

    def list_signals(self, auth: AuthContext) -> list[SignalItem]:
        with self._sync_engine.begin() as conn:
            self._bind_rls(conn, auth)
            rows = conn.execute(
                text("SELECT payload FROM ckg_signals WHERE tenant_id = :tenant_id ORDER BY signal_id"),
                {"tenant_id": auth.tenant_id},
            ).fetchall()
        return [SignalItem.model_validate(r[0]) for r in rows]

    def upsert_match(self, match: PossibleMatchCase, auth: AuthContext) -> PossibleMatchCase:
        with self._sync_engine.begin() as conn:
            self._bind_rls(conn, auth)
            conn.execute(
                text(
                    """
                    INSERT INTO ckg_stewardship_matches (match_id, tenant_id, payload, updated_at)
                    VALUES (:match_id, :tenant_id, CAST(:payload AS jsonb), now())
                    ON CONFLICT (tenant_id, match_id)
                    DO UPDATE SET payload = EXCLUDED.payload, updated_at = now()
                    """
                ),
                {
                    "match_id": match.id,
                    "tenant_id": auth.tenant_id,
                    "payload": match.model_dump_json(by_alias=True),
                },
            )
        return match

    def list_matches(self, auth: AuthContext) -> list[PossibleMatchCase]:
        with self._sync_engine.begin() as conn:
            self._bind_rls(conn, auth)
            rows = conn.execute(
                text("SELECT payload FROM ckg_stewardship_matches WHERE tenant_id = :tenant_id ORDER BY match_id"),
                {"tenant_id": auth.tenant_id},
            ).fetchall()
        return [PossibleMatchCase.model_validate(r[0]) for r in rows]

    def adjudicate_match(
        self,
        match_id: str,
        decision: Literal["merged", "split"],
        tenant_id: str = "tenant-demo",
    ) -> PossibleMatchCase | None:
        with self._sync_engine.begin() as conn:
            row = conn.execute(
                text("SELECT payload FROM ckg_stewardship_matches WHERE tenant_id = :tenant_id AND match_id = :match_id"),
                {"tenant_id": tenant_id, "match_id": match_id},
            ).fetchone()
            if not row:
                return None
            match = PossibleMatchCase.model_validate(row[0]).model_copy(update={"status": decision})
            conn.execute(
                text(
                    "UPDATE ckg_stewardship_matches SET payload = CAST(:payload AS jsonb), updated_at = now() "
                    "WHERE tenant_id = :tenant_id AND match_id = :match_id"
                ),
                {
                    "tenant_id": tenant_id,
                    "match_id": match_id,
                    "payload": match.model_dump_json(by_alias=True),
                },
            )
            return match

    def rollback_match(self, match_id: str, tenant_id: str = "tenant-demo") -> PossibleMatchCase | None:
        with self._sync_engine.begin() as conn:
            row = conn.execute(
                text("SELECT payload FROM ckg_stewardship_matches WHERE tenant_id = :tenant_id AND match_id = :match_id"),
                {"tenant_id": tenant_id, "match_id": match_id},
            ).fetchone()
            if not row:
                return None
            reverted = PossibleMatchCase.model_validate(row[0]).model_copy(update={"status": "pending"})
            conn.execute(
                text(
                    "UPDATE ckg_stewardship_matches SET payload = CAST(:payload AS jsonb), updated_at = now() "
                    "WHERE tenant_id = :tenant_id AND match_id = :match_id"
                ),
                {
                    "tenant_id": tenant_id,
                    "match_id": match_id,
                    "payload": reverted.model_dump_json(by_alias=True),
                },
            )
            return reverted

    def list_flags(self, auth: AuthContext) -> list[FlaggedIssue]:
        with self._sync_engine.begin() as conn:
            self._bind_rls(conn, auth)
            rows = conn.execute(
                text("SELECT payload FROM ckg_stewardship_flags WHERE tenant_id = :tenant_id ORDER BY updated_at DESC"),
                {"tenant_id": auth.tenant_id},
            ).fetchall()
        return [FlaggedIssue.model_validate(r[0]) for r in rows]

    def create_flag(self, flag: FlaggedIssue, tenant_id: str = "tenant-demo") -> FlaggedIssue:
        with self._sync_engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO ckg_stewardship_flags (flag_id, tenant_id, payload, updated_at)
                    VALUES (:flag_id, :tenant_id, CAST(:payload AS jsonb), now())
                    ON CONFLICT (tenant_id, flag_id)
                    DO UPDATE SET payload = EXCLUDED.payload, updated_at = now()
                    """
                ),
                {
                    "flag_id": flag.id,
                    "tenant_id": tenant_id,
                    "payload": flag.model_dump_json(by_alias=True),
                },
            )
        return flag

    def resolve_flag(self, flag_id: str, tenant_id: str = "tenant-demo") -> FlaggedIssue | None:
        with self._sync_engine.begin() as conn:
            row = conn.execute(
                text("SELECT payload FROM ckg_stewardship_flags WHERE tenant_id = :tenant_id AND flag_id = :flag_id"),
                {"tenant_id": tenant_id, "flag_id": flag_id},
            ).fetchone()
            if not row:
                return None
            updated = FlaggedIssue.model_validate(row[0]).model_copy(update={"status": "resolved"})
            conn.execute(
                text(
                    "UPDATE ckg_stewardship_flags SET payload = CAST(:payload AS jsonb), updated_at = now() "
                    "WHERE tenant_id = :tenant_id AND flag_id = :flag_id"
                ),
                {
                    "tenant_id": tenant_id,
                    "flag_id": flag_id,
                    "payload": updated.model_dump_json(by_alias=True),
                },
            )
            return updated

    def approve_draft(self, draft_id: str, tenant_id: str = "tenant-demo") -> bool:
        with self._sync_engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO ckg_approved_drafts (draft_id, tenant_id)
                    VALUES (:draft_id, :tenant_id)
                    ON CONFLICT DO NOTHING
                    """
                ),
                {"draft_id": draft_id, "tenant_id": tenant_id},
            )
        return True

    def close(self) -> None:
        self._sync_engine.dispose()


class PostgresAuditLogger:
    """Bridges P3's AuditLogger protocol to P1's hash-chained security_audit_logs writer."""

    def __init__(self, settings: Settings | None = None) -> None:
        cfg = settings or get_settings()
        self._async_engine: AsyncEngine = build_async_engine(cfg)
        self._session_factory: async_sessionmaker[AsyncSession] = build_session_factory(self._async_engine)
        self._core_audit = CoreAuditLogger(hmac_secret=cfg.audit_hmac_secret)

    def record(self, event: AuditEvent) -> None:
        async def _write() -> None:
            async with self._session_factory() as session:
                async with session.begin():
                    await apply_rls_context(
                        session,
                        RLSContext(
                            tenant_id=event.tenant_id,
                            user_id=event.actor_subject_id,
                            bypass_territory_scope=True,
                        ),
                    )
                    await self._core_audit.write_event(
                        session,
                        tenant_id=event.tenant_id,
                        actor_id=event.actor_subject_id,
                        action=event.action,
                        resource_type=event.resource,
                        resource_id=event.resource,
                        outcome=event.outcome,
                        metadata=dict(event.metadata),
                    )

        _run_sync(_write())


class OIDCTokenVerifierAdapter:
    """Bridges P3's TokenVerifier protocol to P1's OIDCResourceServer (JWKS / RFC 8707)."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._server = OIDCResourceServer(settings or get_settings())

    def verify_bearer(self, token: str, required_audience: str, required_scope: str) -> AuthContext:
        principal = self._server.verify_bearer(
            token,
            required_scopes=(required_scope,) if required_scope else (),
            expected_resource_audience=required_audience,
        )
        return AuthContext(
            subject_id=principal.user_id,
            tenant_id=principal.tenant_id,
            territories=list(principal.territories),
            scopes=list(principal.scopes),
            is_admin=any(r in {"admin", "steward"} for r in principal.roles),
        )

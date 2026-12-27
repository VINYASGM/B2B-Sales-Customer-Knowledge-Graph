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
    PossibleMatchSide,
    SignalItem,
    apply_match_decision_to_account,
)

_T = TypeVar("_T")

_RUNTIME_PROJECTION_TABLES: tuple[str, ...] = (
    "ckg_account_projections",
    "ckg_stewardship_matches",
    "ckg_match_snapshots",
    "ckg_stewardship_flags",
    "ckg_signals",
    "ckg_approved_drafts",
)


def _account_territories(account: AccountRecord) -> set[str]:
    territories: set[str] = set()
    if account.territory and account.territory.strip():
        territories.add(account.territory.strip())
    for node in account.graph_nodes:
        if node.territory and node.territory.strip():
            territories.add(node.territory.strip())
    return territories


def _is_account_allowed(account: AccountRecord, auth: AuthContext) -> bool:
    if account.tenant_id != auth.tenant_id:
        return False
    if auth.is_admin or auth.allow_unrestricted_territories:
        return True
    allowed = {t.strip() for t in auth.territories if t and t.strip()}
    if not allowed:
        return False
    acc_territories = _account_territories(account)
    if not acc_territories:
        return False
    return bool(acc_territories & allowed)


def _is_match_allowed(match: PossibleMatchCase, allowed_account_ids: set[str], auth: AuthContext) -> bool:
    if auth.is_admin or auth.allow_unrestricted_territories:
        return True
    linked_ids = [
        aid
        for aid in (match.left.account_id, match.right.account_id)
        if aid and aid.strip()
    ]
    if not linked_ids:
        return False
    return any(aid in allowed_account_ids for aid in linked_ids)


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

    def __init__(
        self,
        database_url: str | None = None,
        settings: Settings | None = None,
        *,
        ensure_schema: bool = False,
    ) -> None:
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
            if ensure_schema:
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
                CREATE TABLE IF NOT EXISTS ckg_match_snapshots (
                    match_id TEXT NOT NULL,
                    tenant_id TEXT NOT NULL,
                    payload JSONB NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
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
        for table in _RUNTIME_PROJECTION_TABLES:
            policy_name = f"p_tenant_isolation_{table}"
            rls_state = conn.execute(
                text(
                    """
                    SELECT c.relrowsecurity, c.relforcerowsecurity
                    FROM pg_class c
                    JOIN pg_namespace n ON n.oid = c.relnamespace
                    WHERE n.nspname = current_schema()
                      AND c.relname = :table_name
                    """
                ),
                {"table_name": table},
            ).fetchone()
            has_rls = bool(rls_state and rls_state[0])
            has_force_rls = bool(rls_state and rls_state[1])
            has_policy = (
                conn.execute(
                    text(
                        """
                        SELECT 1
                        FROM pg_policies
                        WHERE schemaname = current_schema()
                          AND tablename = :table_name
                          AND policyname = :policy_name
                        """
                    ),
                    {"table_name": table, "policy_name": policy_name},
                ).fetchone()
                is not None
            )
            if not has_rls:
                conn.execute(text(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;"))
            if not has_force_rls:
                conn.execute(text(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY;"))
            if not has_policy:
                conn.execute(
                    text(
                        f"""
                        CREATE POLICY {policy_name} ON {table}
                            USING (tenant_id = nullif(current_setting('app.current_tenant_id', true), ''))
                            WITH CHECK (tenant_id = nullif(current_setting('app.current_tenant_id', true), ''));
                        """
                    )
                )

        terr_policy = "p_territory_scope_ckg_account_projections"
        has_terr_policy = (
            conn.execute(
                text(
                    """
                    SELECT 1
                    FROM pg_policies
                    WHERE schemaname = current_schema()
                      AND tablename = 'ckg_account_projections'
                      AND policyname = :policy_name
                    """
                ),
                {"policy_name": terr_policy},
            ).fetchone()
            is not None
        )
        if not has_terr_policy:
            conn.execute(
                text(
                    f"""
                    CREATE POLICY {terr_policy} ON ckg_account_projections
                        AS RESTRICTIVE
                        USING (
                            coalesce(nullif(current_setting('app.bypass_territory_scope', true), ''), 'false') = 'true'
                            OR (
                                coalesce(nullif(current_setting('app.territory_filter_active', true), ''), 'false') = 'false'
                                AND nullif(btrim(current_setting('app.current_territories', true)), '') IS NULL
                            )
                            OR nullif(btrim(payload->>'territory'), '') = ANY (
                                string_to_array(coalesce(current_setting('app.current_territories', true), ''), ',')
                            )
                            OR EXISTS (
                                SELECT 1
                                FROM jsonb_array_elements(coalesce(payload->'graphNodes', '[]'::jsonb)) AS n
                                WHERE nullif(btrim(n->>'territory'), '') = ANY (
                                    string_to_array(coalesce(current_setting('app.current_territories', true), ''), ',')
                                )
                            )
                        );
                    """
                )
            )

        conn.execute(
            text(
                """
                DO $$
                BEGIN
                    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ckg_app') THEN
                        GRANT SELECT, INSERT, UPDATE, DELETE ON ckg_match_snapshots TO ckg_app;
                    END IF;
                END
                $$;
                """
            )
        )

    @staticmethod
    def _bind_rls(conn: Any, auth: AuthContext) -> None:
        if auth is None or not auth.tenant_id or not auth.tenant_id.strip():
            raise ValueError("Authenticated tenant_id is required for repository operations.")
        normalized_territories = [t.strip() for t in auth.territories if t and t.strip()]
        territory_filter_active = (
            "false" if (auth.is_admin or auth.allow_unrestricted_territories) else "true"
        )
        conn.execute(
            text(
                """
                SELECT
                    set_config('app.current_tenant_id', :tenant_id, true),
                    set_config('app.current_user_id', :user_id, true),
                    set_config('app.current_territories', :territories, true),
                    set_config('app.bypass_territory_scope', :bypass, true),
                    set_config('app.territory_filter_active', :territory_filter_active, true)
                """
            ),
            {
                "tenant_id": auth.tenant_id.strip(),
                "user_id": auth.subject_id,
                "territories": ",".join(normalized_territories),
                "bypass": "true" if auth.is_admin else "false",
                "territory_filter_active": territory_filter_active,
            },
        )

    @staticmethod
    def _list_accounts_on_conn(conn: Any, auth: AuthContext) -> list[AccountRecord]:
        rows = conn.execute(
            text("SELECT payload FROM ckg_account_projections WHERE tenant_id = :tenant_id ORDER BY account_id"),
            {"tenant_id": auth.tenant_id},
        ).fetchall()
        accounts = [AccountRecord.model_validate(r[0]) for r in rows]
        return [a for a in accounts if _is_account_allowed(a, auth)]

    def upsert_account(self, account: AccountRecord, auth: AuthContext) -> AccountRecord:
        scoped_account = (
            account
            if account.tenant_id == auth.tenant_id
            else account.model_copy(update={"tenant_id": auth.tenant_id})
        )
        if not _is_account_allowed(scoped_account, auth):
            raise PermissionError(f"Not authorized for territory of account {scoped_account.id!r}")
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
                    "account_id": scoped_account.id,
                    "tenant_id": auth.tenant_id,
                    "payload": scoped_account.model_dump_json(by_alias=True),
                },
            )
        return scoped_account

    def list_accounts(self, auth: AuthContext) -> list[AccountRecord]:
        with self._sync_engine.begin() as conn:
            self._bind_rls(conn, auth)
            return self._list_accounts_on_conn(conn, auth)

    def get_account(self, account_id: str, auth: AuthContext) -> AccountRecord | None:
        with self._sync_engine.begin() as conn:
            self._bind_rls(conn, auth)
            row = conn.execute(
                text(
                    "SELECT payload FROM ckg_account_projections WHERE tenant_id = :tenant_id AND account_id = :account_id"
                ),
                {"tenant_id": auth.tenant_id, "account_id": account_id},
            ).fetchone()
        if not row:
            return None
        account = AccountRecord.model_validate(row[0])
        return account if _is_account_allowed(account, auth) else None

    def list_signals(self, auth: AuthContext) -> list[SignalItem]:
        with self._sync_engine.begin() as conn:
            self._bind_rls(conn, auth)
            allowed_ids = {a.id for a in self._list_accounts_on_conn(conn, auth)}
            rows = conn.execute(
                text("SELECT payload FROM ckg_signals WHERE tenant_id = :tenant_id ORDER BY signal_id"),
                {"tenant_id": auth.tenant_id},
            ).fetchall()
        signals = [SignalItem.model_validate(r[0]) for r in rows]
        return [s for s in signals if s.account_id in allowed_ids]

    def upsert_match(self, match: PossibleMatchCase, auth: AuthContext) -> PossibleMatchCase:
        with self._sync_engine.begin() as conn:
            self._bind_rls(conn, auth)
            if not auth.is_admin and not auth.allow_unrestricted_territories:
                allowed_ids = {a.id for a in self._list_accounts_on_conn(conn, auth)}
                if not _is_match_allowed(match, allowed_ids, auth):
                    raise PermissionError(f"Not authorized for territory of match {match.id!r}")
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
            allowed_ids = (
                {a.id for a in self._list_accounts_on_conn(conn, auth)}
                if (not auth.is_admin and not auth.allow_unrestricted_territories)
                else set()
            )
            rows = conn.execute(
                text("SELECT payload FROM ckg_stewardship_matches WHERE tenant_id = :tenant_id ORDER BY match_id"),
                {"tenant_id": auth.tenant_id},
            ).fetchall()
        matches = [PossibleMatchCase.model_validate(r[0]) for r in rows]
        return [m for m in matches if _is_match_allowed(m, allowed_ids, auth)]

    @staticmethod
    def _find_account_for_side_on_conn(
        conn: Any,
        side: PossibleMatchSide,
        tenant_id: str,
    ) -> AccountRecord | None:
        if side.account_id:
            row = conn.execute(
                text(
                    "SELECT payload FROM ckg_account_projections "
                    "WHERE tenant_id = :tenant_id AND account_id = :account_id"
                ),
                {"tenant_id": tenant_id, "account_id": side.account_id},
            ).fetchone()
            if row:
                return AccountRecord.model_validate(row[0])
        if side.pan and side.pan != "UNKNOWN":
            row = conn.execute(
                text(
                    "SELECT payload FROM ckg_account_projections "
                    "WHERE tenant_id = :tenant_id AND payload->'hierarchy'->>'pan' = :pan "
                    "LIMIT 1"
                ),
                {"tenant_id": tenant_id, "pan": side.pan},
            ).fetchone()
            if row:
                return AccountRecord.model_validate(row[0])
        return None

    def adjudicate_match(
        self,
        match_id: str,
        decision: Literal["merged", "split"],
        auth: AuthContext,
    ) -> PossibleMatchCase | None:
        with self._sync_engine.begin() as conn:
            self._bind_rls(conn, auth)
            row = conn.execute(
                text("SELECT payload FROM ckg_stewardship_matches WHERE tenant_id = :tenant_id AND match_id = :match_id"),
                {"tenant_id": auth.tenant_id, "match_id": match_id},
            ).fetchone()
            if not row:
                return None
            existing = PossibleMatchCase.model_validate(row[0])
            if not auth.is_admin and not auth.allow_unrestricted_territories:
                allowed_ids = {a.id for a in self._list_accounts_on_conn(conn, auth)}
                if not _is_match_allowed(existing, allowed_ids, auth):
                    return None

            left_acc = self._find_account_for_side_on_conn(conn, existing.left, auth.tenant_id)
            right_acc = self._find_account_for_side_on_conn(conn, existing.right, auth.tenant_id)

            snapshot_payload = {
                "match": existing.model_dump(mode="json", by_alias=True),
                "leftAccount": left_acc.model_dump(mode="json", by_alias=True) if left_acc else None,
                "rightAccount": right_acc.model_dump(mode="json", by_alias=True) if right_acc else None,
            }
            conn.execute(
                text(
                    """
                    INSERT INTO ckg_match_snapshots (match_id, tenant_id, payload, created_at)
                    VALUES (:match_id, :tenant_id, CAST(:payload AS jsonb), now())
                    ON CONFLICT (tenant_id, match_id) DO NOTHING
                    """
                ),
                {
                    "match_id": match_id,
                    "tenant_id": auth.tenant_id,
                    "payload": json.dumps(snapshot_payload),
                },
            )

            if left_acc is not None:
                updated_left = apply_match_decision_to_account(left_acc, existing, decision)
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
                        "account_id": updated_left.id,
                        "tenant_id": auth.tenant_id,
                        "payload": updated_left.model_dump_json(by_alias=True),
                    },
                )
                if decision == "merged" and right_acc is not None and right_acc.id != left_acc.id:
                    conn.execute(
                        text(
                            "DELETE FROM ckg_account_projections "
                            "WHERE tenant_id = :tenant_id AND account_id = :account_id"
                        ),
                        {"tenant_id": auth.tenant_id, "account_id": right_acc.id},
                    )

            match = existing.model_copy(update={"status": decision})
            conn.execute(
                text(
                    "UPDATE ckg_stewardship_matches SET payload = CAST(:payload AS jsonb), updated_at = now() "
                    "WHERE tenant_id = :tenant_id AND match_id = :match_id"
                ),
                {
                    "tenant_id": auth.tenant_id,
                    "match_id": match_id,
                    "payload": match.model_dump_json(by_alias=True),
                },
            )
            return match

    def rollback_match(self, match_id: str, auth: AuthContext) -> PossibleMatchCase | None:
        with self._sync_engine.begin() as conn:
            self._bind_rls(conn, auth)
            row = conn.execute(
                text("SELECT payload FROM ckg_stewardship_matches WHERE tenant_id = :tenant_id AND match_id = :match_id"),
                {"tenant_id": auth.tenant_id, "match_id": match_id},
            ).fetchone()
            if not row:
                return None
            existing = PossibleMatchCase.model_validate(row[0])
            if not auth.is_admin and not auth.allow_unrestricted_territories:
                allowed_ids = {a.id for a in self._list_accounts_on_conn(conn, auth)}
                if not _is_match_allowed(existing, allowed_ids, auth):
                    return None
            if existing.status == "pending":
                return existing

            snap_row = conn.execute(
                text("SELECT payload FROM ckg_match_snapshots WHERE tenant_id = :tenant_id AND match_id = :match_id"),
                {"tenant_id": auth.tenant_id, "match_id": match_id},
            ).fetchone()

            if not snap_row:
                raise ValueError(
                    f"Rollback unavailable for match {match_id!r}: no recoverable pre-merge snapshot exists."
                )

            snap = snap_row[0] if isinstance(snap_row[0], dict) else json.loads(snap_row[0])
            accounts_to_restore: list[AccountRecord] = []
            for key in ("leftAccount", "rightAccount"):
                raw_acc = snap.get(key)
                if raw_acc is None:
                    continue
                acc = AccountRecord.model_validate(raw_acc)
                if not _is_account_allowed(acc, auth):
                    raise PermissionError(f"Not authorized for territory of account {acc.id!r}")
                accounts_to_restore.append(acc)

            conn.execute(
                text("DELETE FROM ckg_match_snapshots WHERE tenant_id = :tenant_id AND match_id = :match_id"),
                {"tenant_id": auth.tenant_id, "match_id": match_id},
            )
            for acc in accounts_to_restore:
                restored_acc = acc.model_copy(
                    update={
                        "contested_cluster": acc.contested_cluster.model_copy(
                            update={
                                "resolution_version": acc.contested_cluster.resolution_version + 2
                            }
                        )
                    }
                )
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
                        "account_id": restored_acc.id,
                        "tenant_id": auth.tenant_id,
                        "payload": restored_acc.model_dump_json(by_alias=True),
                    },
                )
            prev_match = PossibleMatchCase.model_validate(snap["match"])
            reverted = prev_match.model_copy(update={"status": "pending"})

            conn.execute(
                text(
                    "UPDATE ckg_stewardship_matches SET payload = CAST(:payload AS jsonb), updated_at = now() "
                    "WHERE tenant_id = :tenant_id AND match_id = :match_id"
                ),
                {
                    "tenant_id": auth.tenant_id,
                    "match_id": match_id,
                    "payload": reverted.model_dump_json(by_alias=True),
                },
            )
            return reverted

    def list_flags(self, auth: AuthContext) -> list[FlaggedIssue]:
        with self._sync_engine.begin() as conn:
            self._bind_rls(conn, auth)
            allowed_ids = (
                {a.id for a in self._list_accounts_on_conn(conn, auth)}
                if (not auth.is_admin and not auth.allow_unrestricted_territories)
                else set()
            )
            rows = conn.execute(
                text("SELECT payload FROM ckg_stewardship_flags WHERE tenant_id = :tenant_id ORDER BY updated_at DESC"),
                {"tenant_id": auth.tenant_id},
            ).fetchall()
        flags = [FlaggedIssue.model_validate(r[0]) for r in rows]
        if auth.is_admin or auth.allow_unrestricted_territories:
            return flags
        return [f for f in flags if f.account_id in allowed_ids]

    def create_flag(self, flag: FlaggedIssue, auth: AuthContext) -> FlaggedIssue:
        with self._sync_engine.begin() as conn:
            self._bind_rls(conn, auth)
            if not auth.is_admin and not auth.allow_unrestricted_territories:
                allowed_ids = {a.id for a in self._list_accounts_on_conn(conn, auth)}
                if flag.account_id not in allowed_ids:
                    raise PermissionError(f"Not authorized for territory of account {flag.account_id!r}")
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
                    "tenant_id": auth.tenant_id,
                    "payload": flag.model_dump_json(by_alias=True),
                },
            )
        return flag

    def resolve_flag(self, flag_id: str, auth: AuthContext) -> FlaggedIssue | None:
        with self._sync_engine.begin() as conn:
            self._bind_rls(conn, auth)
            row = conn.execute(
                text("SELECT payload FROM ckg_stewardship_flags WHERE tenant_id = :tenant_id AND flag_id = :flag_id"),
                {"tenant_id": auth.tenant_id, "flag_id": flag_id},
            ).fetchone()
            if not row:
                return None
            existing = FlaggedIssue.model_validate(row[0])
            if not auth.is_admin and not auth.allow_unrestricted_territories:
                allowed_ids = {a.id for a in self._list_accounts_on_conn(conn, auth)}
                if existing.account_id not in allowed_ids:
                    return None
            updated = existing.model_copy(update={"status": "resolved"})
            conn.execute(
                text(
                    "UPDATE ckg_stewardship_flags SET payload = CAST(:payload AS jsonb), updated_at = now() "
                    "WHERE tenant_id = :tenant_id AND flag_id = :flag_id"
                ),
                {
                    "tenant_id": auth.tenant_id,
                    "flag_id": flag_id,
                    "payload": updated.model_dump_json(by_alias=True),
                },
            )
            return updated

    def approve_draft(self, draft_id: str, auth: AuthContext) -> bool:
        with self._sync_engine.begin() as conn:
            self._bind_rls(conn, auth)
            if not auth.is_admin and not auth.allow_unrestricted_territories:
                allowed_ids = {a.id for a in self._list_accounts_on_conn(conn, auth)}
                is_allowed = draft_id in allowed_ids
                if not is_allowed:
                    sig_row = conn.execute(
                        text(
                            "SELECT payload->>'accountId' FROM ckg_signals "
                            "WHERE tenant_id = :tenant_id AND signal_id = :signal_id"
                        ),
                        {"tenant_id": auth.tenant_id, "signal_id": draft_id},
                    ).fetchone()
                    is_allowed = bool(sig_row and sig_row[0] in allowed_ids)
                if not is_allowed:
                    raise PermissionError(f"Not authorized for territory of draft {draft_id!r}")
            conn.execute(
                text(
                    """
                    INSERT INTO ckg_approved_drafts (draft_id, tenant_id)
                    VALUES (:draft_id, :tenant_id)
                    ON CONFLICT DO NOTHING
                    """
                ),
                {"draft_id": draft_id, "tenant_id": auth.tenant_id},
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

    def list_events(self, tenant_id: str, *, limit: int = 100, offset: int = 0) -> list[AuditEvent]:
        async def _read() -> list[AuditEvent]:
            async with self._session_factory() as session:
                async with session.begin():
                    await apply_rls_context(
                        session,
                        RLSContext(
                            tenant_id=tenant_id,
                            user_id="audit-reader",
                            bypass_territory_scope=True,
                        ),
                    )
                    res = await session.execute(
                        text(
                            """
                            SELECT audit_id, tenant_id, actor_pseudonym, action, resource_type,
                                   outcome, metadata, created_at
                            FROM security_audit_logs
                            WHERE tenant_id = :tenant_id
                            ORDER BY created_at DESC
                            LIMIT :limit OFFSET :offset
                            """
                        ),
                        {"tenant_id": tenant_id, "limit": limit, "offset": offset},
                    )
                    rows = res.mappings().all()
                    events: list[AuditEvent] = []
                    for row in rows:
                        raw_meta = row["metadata"]
                        if isinstance(raw_meta, dict):
                            meta = raw_meta
                        elif isinstance(raw_meta, str) and raw_meta:
                            meta = json.loads(raw_meta)
                        else:
                            meta = {}
                        created_at = row["created_at"]
                        ts = created_at.isoformat() if hasattr(created_at, "isoformat") else str(created_at)
                        events.append(
                            AuditEvent(
                                event_id=str(row["audit_id"]),
                                tenant_id=str(row["tenant_id"]),
                                actor_subject_id=str(row["actor_pseudonym"]),
                                action=str(row["action"]),
                                resource=str(row["resource_type"]),
                                outcome=row["outcome"],
                                timestamp=ts,
                                metadata=meta,
                            )
                        )
                    return events

        return _run_sync(_read())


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
            allow_unrestricted_territories=False,
        )

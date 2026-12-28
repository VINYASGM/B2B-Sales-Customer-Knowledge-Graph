"""Phase 5 write-back plans + Phase 6 collaboration snapshots, notes & decision logs with RLS.

Expand-only migration (zero destructive alterations on existing tables).
All tables enforce ENABLE + FORCE ROW LEVEL SECURITY scoped to app.current_tenant_id.

Revision ID: 0007_writebacks_and_phase6_rls
Revises: 0006_compliance_and_scim_tables
Create Date: 2026-12-29 00:00:00+00:00
"""
from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0007_writebacks_and_phase6_rls"
down_revision: str | Sequence[str] | None = "0006_compliance_and_scim_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NEW_RLS_TABLES: tuple[str, ...] = (
    "ckg_writeback_plans",
    "ckg_brief_snapshots",
    "ckg_account_notes",
    "ckg_decision_logs",
)


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS ckg_writeback_plans (
            tenant_id TEXT NOT NULL,
            plan_id TEXT NOT NULL,
            account_id TEXT NOT NULL,
            target_system TEXT NOT NULL,
            status TEXT NOT NULL CHECK (status IN ('previewed', 'approved', 'blocked', 'executed')),
            plan_sha256 TEXT NOT NULL,
            payload JSONB NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            PRIMARY KEY (tenant_id, plan_id)
        );
        CREATE INDEX IF NOT EXISTS idx_ckg_writeback_plans_account
            ON ckg_writeback_plans (tenant_id, account_id, created_at DESC);
        """
    )

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS ckg_brief_snapshots (
            tenant_id TEXT NOT NULL,
            snapshot_id TEXT NOT NULL,
            account_id TEXT NOT NULL,
            resolution_version INTEGER NOT NULL,
            payload JSONB NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            expires_at TIMESTAMPTZ,
            PRIMARY KEY (tenant_id, snapshot_id)
        );
        CREATE INDEX IF NOT EXISTS idx_ckg_brief_snapshots_account
            ON ckg_brief_snapshots (tenant_id, account_id, created_at DESC);
        """
    )

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS ckg_account_notes (
            tenant_id TEXT NOT NULL,
            note_id TEXT NOT NULL,
            account_id TEXT NOT NULL,
            author_id TEXT NOT NULL,
            payload JSONB NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            PRIMARY KEY (tenant_id, note_id)
        );
        CREATE INDEX IF NOT EXISTS idx_ckg_account_notes_account
            ON ckg_account_notes (tenant_id, account_id, created_at DESC);
        """
    )

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS ckg_decision_logs (
            tenant_id TEXT NOT NULL,
            decision_id TEXT NOT NULL,
            account_id TEXT NOT NULL,
            outcome TEXT NOT NULL,
            signal_bucket TEXT,
            payload JSONB NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            PRIMARY KEY (tenant_id, decision_id)
        );
        CREATE INDEX IF NOT EXISTS idx_ckg_decision_logs_bucket
            ON ckg_decision_logs (tenant_id, signal_bucket, created_at DESC);
        """
    )

    for table in NEW_RLS_TABLES:
        policy_name = f"p_tenant_isolation_{table}"
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY;")
        op.execute(
            f"""
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1
                    FROM pg_policies
                    WHERE schemaname = current_schema()
                      AND tablename = '{table}'
                      AND policyname = '{policy_name}'
                ) THEN
                    CREATE POLICY {policy_name} ON {table}
                        USING (tenant_id = nullif(current_setting('app.current_tenant_id', true), ''))
                        WITH CHECK (tenant_id = nullif(current_setting('app.current_tenant_id', true), ''));
                END IF;
            END
            $$;
            """
        )

    all_grants = ", ".join(NEW_RLS_TABLES)
    op.execute(
        f"""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ckg_app') THEN
                GRANT SELECT, INSERT, UPDATE, DELETE ON {all_grants} TO ckg_app;
            END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    for table in reversed(NEW_RLS_TABLES):
        policy_name = f"p_tenant_isolation_{table}"
        op.execute(f"DROP POLICY IF EXISTS {policy_name} ON {table};")
        op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY;")
        op.execute(f"DROP TABLE IF EXISTS {table};")

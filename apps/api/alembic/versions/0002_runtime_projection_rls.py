"""Enable and force PostgreSQL RLS on runtime projection tables.

Revision ID: 0002_runtime_projection_rls
Revises: 0001_initial_schema_and_rls
Create Date: 2026-12-27 00:00:00+00:00
"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op

revision: str = "0002_runtime_projection_rls"
down_revision: Union[str, Sequence[str], None] = "0001_initial_schema_and_rls"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

RUNTIME_PROJECTION_TABLES: tuple[str, ...] = (
    "ckg_account_projections",
    "ckg_stewardship_matches",
    "ckg_stewardship_flags",
    "ckg_signals",
    "ckg_approved_drafts",
)


def upgrade() -> None:
    op.execute(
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

    for table in RUNTIME_PROJECTION_TABLES:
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

    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ckg_app') THEN
                GRANT SELECT, INSERT, UPDATE, DELETE ON
                    ckg_account_projections,
                    ckg_stewardship_matches,
                    ckg_stewardship_flags,
                    ckg_signals,
                    ckg_approved_drafts
                TO ckg_app;
            END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    for table in RUNTIME_PROJECTION_TABLES:
        policy_name = f"p_tenant_isolation_{table}"
        op.execute(f"DROP POLICY IF EXISTS {policy_name} ON {table};")
        op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY;")

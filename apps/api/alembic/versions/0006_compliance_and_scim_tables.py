"""Extend existing compliance/SCIM schema and add LLM spend ledger + connector sync cursors.

Reuses tables created in 0001_initial_schema_and_rls.py (global_suppressions,
suppression_tombstones, dpdp_notices, grievance_requests, erasure_jobs,
scim_users, scim_groups, scim_territories) without duplicating them.

Revision ID: 0006_compliance_and_scim_tables
Revises: 0005_match_snapshots
Create Date: 2026-12-28 00:00:00+00:00
"""
from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0006_compliance_and_scim_tables"
down_revision: str | Sequence[str] | None = "0005_match_snapshots"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NEW_RLS_TABLES: tuple[str, ...] = (
    "scim_group_members",
    "llm_spend_ledger",
    "connector_sync_cursors",
)

EXISTING_COMPLIANCE_SCIM_TABLES: tuple[str, ...] = (
    "global_suppressions",
    "suppression_tombstones",
    "dpdp_notices",
    "grievance_requests",
    "erasure_jobs",
    "scim_users",
    "scim_groups",
    "scim_territories",
)


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE erasure_jobs
            ADD COLUMN IF NOT EXISTS identifier_type TEXT NOT NULL DEFAULT 'email'
            CHECK (identifier_type IN ('email', 'phone', 'pan', 'external_id'));
        """
    )

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS scim_group_members (
            tenant_id TEXT NOT NULL,
            group_id UUID NOT NULL REFERENCES scim_groups(group_id) ON DELETE CASCADE,
            member_external_id TEXT NOT NULL,
            added_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            PRIMARY KEY (tenant_id, group_id, member_external_id)
        );
        """
    )

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS llm_spend_ledger (
            entry_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id TEXT NOT NULL,
            provider TEXT NOT NULL,
            model TEXT NOT NULL,
            region TEXT NOT NULL,
            tier TEXT NOT NULL,
            cost_inr NUMERIC(12, 4) NOT NULL CHECK (cost_inr >= 0),
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE INDEX IF NOT EXISTS idx_llm_spend_ledger_tenant_created
            ON llm_spend_ledger (tenant_id, created_at DESC);
        """
    )

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS connector_sync_cursors (
            tenant_id TEXT NOT NULL,
            source_system TEXT NOT NULL,
            cursor_value TEXT,
            last_synced_at TIMESTAMPTZ,
            last_record_count INTEGER NOT NULL DEFAULT 0,
            last_error TEXT,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            PRIMARY KEY (tenant_id, source_system)
        );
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

    all_grants = ", ".join((*EXISTING_COMPLIANCE_SCIM_TABLES, *NEW_RLS_TABLES))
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
    op.execute("ALTER TABLE erasure_jobs DROP COLUMN IF EXISTS identifier_type;")

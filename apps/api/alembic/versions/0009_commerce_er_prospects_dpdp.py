"""Expand-only migration: extensible entity types, public prospects, source health, and DPDP IP/device IDs.

Revision ID: 0009_commerce_er_prospects_dpdp
Revises: 0008_evidence_reviews_docs
Create Date: 2026-12-29 00:00:00+00:00
"""
from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0009_commerce_er_prospects_dpdp"
down_revision: str | Sequence[str] | None = "0008_evidence_reviews_docs"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NEW_RLS_TABLES: tuple[str, ...] = (
    "ckg_entity_types",
    "ckg_custom_entities",
    "ckg_public_prospects",
    "ckg_source_health",
)


def _replace_identifier_type_check(table: str, constraint_name: str, allowed_values_sql: str) -> None:
    op.execute(
        f"""
        DO $$
        DECLARE
            rec RECORD;
        BEGIN
            FOR rec IN
                SELECT c.conname
                FROM pg_constraint c
                JOIN pg_class t ON t.oid = c.conrelid
                JOIN pg_namespace n ON n.oid = t.relnamespace
                WHERE n.nspname = current_schema()
                  AND t.relname = '{table}'
                  AND c.contype = 'c'
                  AND pg_get_constraintdef(c.oid) ILIKE '%identifier_type%'
            LOOP
                EXECUTE format('ALTER TABLE %I.%I DROP CONSTRAINT IF EXISTS %I', current_schema(), '{table}', rec.conname);
            END LOOP;
        END
        $$;
        """
    )
    op.execute(
        f"ALTER TABLE {table} ADD CONSTRAINT {constraint_name} CHECK (identifier_type IN ({allowed_values_sql}));"
    )


def upgrade() -> None:
    op.execute("SET lock_timeout = '2s';")

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS ckg_entity_types (
            tenant_id TEXT NOT NULL,
            type_key TEXT NOT NULL,
            payload JSONB NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            PRIMARY KEY (tenant_id, type_key)
        );
        """
    )

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS ckg_custom_entities (
            tenant_id TEXT NOT NULL,
            entity_id TEXT NOT NULL,
            type_key TEXT NOT NULL,
            account_id TEXT,
            payload JSONB NOT NULL,
            valid_from TEXT NOT NULL,
            ingested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            PRIMARY KEY (tenant_id, entity_id)
        );
        CREATE INDEX IF NOT EXISTS idx_ckg_custom_entities_lookup
            ON ckg_custom_entities (tenant_id, type_key, account_id);
        """
    )

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS ckg_public_prospects (
            tenant_id TEXT NOT NULL,
            prospect_id TEXT NOT NULL,
            payload JSONB NOT NULL,
            order_count INT NOT NULL DEFAULT 0 CHECK (order_count = 0),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            PRIMARY KEY (tenant_id, prospect_id)
        );
        """
    )

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS ckg_source_health (
            tenant_id TEXT NOT NULL,
            source_system TEXT NOT NULL,
            status TEXT NOT NULL CHECK (status IN ('healthy', 'degraded', 'unreachable')),
            penalty NUMERIC(4, 3) NOT NULL DEFAULT 0.000 CHECK (penalty >= 0.000 AND penalty <= 1.000),
            last_checked_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            error_detail TEXT,
            PRIMARY KEY (tenant_id, source_system)
        );
        """
    )

    op.execute(
        """
        ALTER TABLE raw_episodes
            ADD COLUMN IF NOT EXISTS purpose TEXT NOT NULL DEFAULT 'b2b_account_intelligence',
            ADD COLUMN IF NOT EXISTS lawful_basis TEXT NOT NULL DEFAULT 'legitimate_interest',
            ADD COLUMN IF NOT EXISTS retention_until TIMESTAMPTZ;
        """
    )

    widened = "'email', 'phone', 'pan', 'external_id', 'ip_address', 'device_id'"
    _replace_identifier_type_check("suppression_tombstones", "chk_suppression_tombstones_id_type", widened)
    _replace_identifier_type_check("erasure_jobs", "chk_erasure_jobs_id_type", widened)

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
    op.execute("DELETE FROM suppression_tombstones WHERE identifier_type IN ('ip_address', 'device_id');")
    op.execute("DELETE FROM erasure_jobs WHERE identifier_type IN ('ip_address', 'device_id');")
    original = "'email', 'phone', 'pan', 'external_id'"
    _replace_identifier_type_check("suppression_tombstones", "chk_suppression_tombstones_id_type", original)
    _replace_identifier_type_check("erasure_jobs", "chk_erasure_jobs_id_type", original)

    op.execute(
        """
        ALTER TABLE raw_episodes
            DROP COLUMN IF EXISTS retention_until,
            DROP COLUMN IF EXISTS lawful_basis,
            DROP COLUMN IF EXISTS purpose;
        """
    )

    for table in reversed(NEW_RLS_TABLES):
        policy_name = f"p_tenant_isolation_{table}"
        op.execute(f"DROP POLICY IF EXISTS {policy_name} ON {table};")
        op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY;")
        op.execute(f"DROP TABLE IF EXISTS {table};")

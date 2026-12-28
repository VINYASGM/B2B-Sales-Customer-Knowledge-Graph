"""Evidence reviews and source document previews with RLS.

Expand-only migration (zero destructive alterations on existing tables).
Both tables enforce ENABLE + FORCE ROW LEVEL SECURITY scoped to app.current_tenant_id.

Revision ID: 0008_evidence_reviews_docs
Revises: 0007_writebacks_and_phase6_rls
Create Date: 2026-12-29 00:00:00+00:00
"""
from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0008_evidence_reviews_docs"
down_revision: str | Sequence[str] | None = "0007_writebacks_and_phase6_rls"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NEW_RLS_TABLES: tuple[str, ...] = (
    "ckg_evidence_reviews",
    "ckg_source_documents",
)


def upgrade() -> None:
    op.execute("SET lock_timeout = '2s';")
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS ckg_evidence_reviews (
            tenant_id TEXT NOT NULL,
            review_id TEXT NOT NULL,
            account_id TEXT NOT NULL,
            provenance_id TEXT NOT NULL,
            action TEXT NOT NULL CHECK (action IN ('verified', 'conflict_resolved', 'disputed')),
            winning_source TEXT,
            note TEXT,
            actor_id TEXT NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            PRIMARY KEY (tenant_id, review_id)
        );
        CREATE INDEX IF NOT EXISTS idx_ckg_evidence_reviews_lookup
            ON ckg_evidence_reviews (tenant_id, account_id, provenance_id, created_at DESC);
        """
    )

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS ckg_source_documents (
            tenant_id TEXT NOT NULL,
            doc_id TEXT NOT NULL,
            episode_id TEXT,
            source_system TEXT NOT NULL,
            title TEXT NOT NULL,
            mime_type TEXT NOT NULL DEFAULT 'text/plain',
            body_text TEXT NOT NULL,
            payload_hash TEXT NOT NULL,
            valid_from TEXT NOT NULL,
            ingested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            PRIMARY KEY (tenant_id, doc_id)
        );
        CREATE INDEX IF NOT EXISTS idx_ckg_source_documents_episode
            ON ckg_source_documents (tenant_id, episode_id);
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

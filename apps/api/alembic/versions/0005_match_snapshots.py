"""Create ckg_match_snapshots table with forced tenant RLS and ckg_app grants.

Revision ID: 0005_match_snapshots
Revises: 0004_merge_heads
Create Date: 2026-12-27 21:26:00+00:00
"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op

revision: str = "0005_match_snapshots"
down_revision: Union[str, Sequence[str], None] = "0004_merge_heads"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABLE_NAME = "ckg_match_snapshots"
POLICY_NAME = "p_tenant_isolation_ckg_match_snapshots"
OWNERSHIP_MARKER = "ckg:managed_by=0005_match_snapshots"


def upgrade() -> None:
    # 1. Create table if absent, or validate pre-existing table before any RLS/grant changes.
    op.execute(
        f"""
        DO $$
        DECLARE
            pre_existing BOOLEAN := to_regclass(format('%I.%I', current_schema(), '{TABLE_NAME}')) IS NOT NULL;
            col_rec RECORD;
            pk_cols TEXT[];
        BEGIN
            IF NOT pre_existing THEN
                CREATE TABLE ckg_match_snapshots (
                    match_id TEXT NOT NULL,
                    tenant_id TEXT NOT NULL,
                    payload JSONB NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                    PRIMARY KEY (tenant_id, match_id)
                );
                COMMENT ON TABLE ckg_match_snapshots IS '{OWNERSHIP_MARKER}';
            ELSE
                -- Validate columns: name, data_type, NOT NULL, and created_at default
                FOR col_rec IN
                    SELECT
                        req.col_name,
                        req.expected_type,
                        c.data_type,
                        c.is_nullable,
                        c.column_default
                    FROM (
                        VALUES
                            ('match_id', 'text'),
                            ('tenant_id', 'text'),
                            ('payload', 'jsonb'),
                            ('created_at', 'timestamp with time zone')
                    ) AS req(col_name, expected_type)
                    LEFT JOIN information_schema.columns c
                      ON c.table_schema = current_schema()
                     AND c.table_name = '{TABLE_NAME}'
                     AND c.column_name = req.col_name
                LOOP
                    IF col_rec.data_type IS NULL THEN
                        RAISE EXCEPTION 'Existing % table is incompatible: missing column %', '{TABLE_NAME}', col_rec.col_name;
                    END IF;
                    IF col_rec.data_type <> col_rec.expected_type THEN
                        RAISE EXCEPTION 'Existing % table column % has type %, expected %',
                            '{TABLE_NAME}', col_rec.col_name, col_rec.data_type, col_rec.expected_type;
                    END IF;
                    IF col_rec.is_nullable <> 'NO' THEN
                        RAISE EXCEPTION 'Existing % table column % must be NOT NULL', '{TABLE_NAME}', col_rec.col_name;
                    END IF;
                    IF col_rec.col_name = 'created_at'
                       AND (col_rec.column_default IS NULL OR lower(col_rec.column_default) NOT LIKE '%now()%') THEN
                        RAISE EXCEPTION 'Existing % table column created_at must default to now(), got %',
                            '{TABLE_NAME}', col_rec.column_default;
                    END IF;
                END LOOP;

                -- Validate PRIMARY KEY exactly on (tenant_id, match_id) in that order
                SELECT array_agg(a.attname::text ORDER BY k.ord)
                INTO pk_cols
                FROM pg_constraint con
                JOIN LATERAL unnest(con.conkey) WITH ORDINALITY AS k(attnum, ord) ON true
                JOIN pg_attribute a
                  ON a.attrelid = con.conrelid
                 AND a.attnum = k.attnum
                WHERE con.conrelid = to_regclass(format('%I.%I', current_schema(), '{TABLE_NAME}'))
                  AND con.contype = 'p';

                IF pk_cols IS DISTINCT FROM ARRAY['tenant_id', 'match_id'] THEN
                    RAISE EXCEPTION 'Existing % table must have PRIMARY KEY (tenant_id, match_id), got %',
                        '{TABLE_NAME}', pk_cols;
                END IF;
            END IF;
        END
        $$;
        """
    )

    # 2. Apply RLS, tenant policy, and least-privilege grants after validation succeeds.
    op.execute(f"ALTER TABLE {TABLE_NAME} ENABLE ROW LEVEL SECURITY;")
    op.execute(f"ALTER TABLE {TABLE_NAME} FORCE ROW LEVEL SECURITY;")
    op.execute(
        f"""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1
                FROM pg_policies
                WHERE schemaname = current_schema()
                  AND tablename = '{TABLE_NAME}'
                  AND policyname = '{POLICY_NAME}'
            ) THEN
                CREATE POLICY {POLICY_NAME} ON {TABLE_NAME}
                    USING (tenant_id = nullif(current_setting('app.current_tenant_id', true), ''))
                    WITH CHECK (tenant_id = nullif(current_setting('app.current_tenant_id', true), ''));
            END IF;
        END
        $$;
        """
    )

    op.execute(
        f"""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ckg_app') THEN
                GRANT SELECT, INSERT, UPDATE, DELETE ON {TABLE_NAME} TO ckg_app;
            END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    op.execute(
        f"""
        DO $$
        DECLARE
            tbl_oid OID := to_regclass(format('%I.%I', current_schema(), '{TABLE_NAME}'));
            marker TEXT;
        BEGIN
            IF tbl_oid IS NULL THEN
                RETURN;
            END IF;

            marker := obj_description(tbl_oid, 'pg_class');
            IF marker IS NOT DISTINCT FROM '{OWNERSHIP_MARKER}' THEN
                DROP POLICY IF EXISTS {POLICY_NAME} ON {TABLE_NAME};
                ALTER TABLE {TABLE_NAME} NO FORCE ROW LEVEL SECURITY;
                ALTER TABLE {TABLE_NAME} DISABLE ROW LEVEL SECURITY;
                DROP TABLE IF EXISTS {TABLE_NAME};
            END IF;
        END
        $$;
        """
    )

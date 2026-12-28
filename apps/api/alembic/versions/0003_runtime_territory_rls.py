"""Add restrictive territory-scope RLS policy on ckg_account_projections.

Revision ID: 0003_runtime_territory_rls
Revises: 0002_runtime_projection_rls
Create Date: 2026-12-27 00:00:00+00:00
"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op

revision: str = "0003_runtime_territory_rls"
down_revision: Union[str, Sequence[str], None] = "0002_runtime_projection_rls"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

POLICY_NAME = "p_territory_scope_ckg_account_projections"


def upgrade() -> None:
    op.execute(
        f"""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1
                FROM pg_policies
                WHERE schemaname = current_schema()
                  AND tablename = 'ckg_account_projections'
                  AND policyname = '{POLICY_NAME}'
            ) THEN
                CREATE POLICY {POLICY_NAME} ON ckg_account_projections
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
            END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    op.execute(f"DROP POLICY IF EXISTS {POLICY_NAME} ON ckg_account_projections;")

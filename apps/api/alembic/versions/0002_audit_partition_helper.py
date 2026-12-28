"""Add monthly partition creation helper for security_audit_logs.

Revision ID: 0002_audit_partition_helper
Revises: 0001_initial_schema_and_rls
Create Date: 2026-12-26 00:05:00+00:00
"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op

revision: str = "0002_audit_partition_helper"
down_revision: Union[str, Sequence[str], None] = "0001_initial_schema_and_rls"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        CREATE OR REPLACE FUNCTION ensure_security_audit_partition(month_start DATE)
        RETURNS TEXT AS $$
        DECLARE
            part_name TEXT := format('security_audit_logs_%s', to_char(month_start, 'YYYY_MM'));
            start_ts TIMESTAMPTZ := date_trunc('month', month_start)::timestamptz;
            end_ts TIMESTAMPTZ := (date_trunc('month', month_start) + interval '1 month')::timestamptz;
        BEGIN
            IF to_regclass(part_name) IS NULL THEN
                EXECUTE format(
                    'CREATE TABLE %I PARTITION OF security_audit_logs FOR VALUES FROM (%L) TO (%L)',
                    part_name,
                    start_ts,
                    end_ts
                );
            END IF;
            RETURN part_name;
        END;
        $$ LANGUAGE plpgsql;
        """
    )


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS ensure_security_audit_partition(DATE);")

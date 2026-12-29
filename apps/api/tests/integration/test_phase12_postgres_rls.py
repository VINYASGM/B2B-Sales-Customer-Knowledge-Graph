"""Phase 12 PostgreSQL 17 RLS integration tests for ckg_app (rolbypassrls = false).

Runs when CKG_INTEGRATION_TESTS=1 and Postgres 17 is reachable on DATABASE_URL.
"""
from __future__ import annotations

import os
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text

pytestmark = pytest.mark.skipif(
    os.getenv("CKG_INTEGRATION_TESTS") != "1",
    reason="Set CKG_INTEGRATION_TESTS=1 with live PostgreSQL 17 to execute RLS integration suite.",
)


def _db_url() -> str:
    return os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://ckg_app:ckg_app_dev_only@localhost:5432/ckg",
    )


def test_phase12_tables_rls_and_widened_constraints() -> None:
    engine = create_engine(_db_url(), pool_pre_ping=True)
    t_a = f"tenant-rls-a-{uuid4().hex[:6]}"
    t_b = f"tenant-rls-b-{uuid4().hex[:6]}"
    try:
        with engine.begin() as conn:
            role_row = conn.execute(
                text("SELECT rolbypassrls FROM pg_roles WHERE rolname = current_user")
            ).fetchone()
            assert role_row is not None and bool(role_row[0]) is False

            conn.execute(text("SELECT set_config('app.current_tenant_id', :t, true)"), {"t": t_a})
            conn.execute(
                text(
                    "INSERT INTO ckg_entity_types (tenant_id, type_key, payload) "
                    "VALUES (:t, 'cert_rls', '{\"typeKey\":\"cert_rls\"}'::jsonb)"
                ),
                {"t": t_a},
            )
            conn.execute(
                text(
                    "INSERT INTO ckg_custom_entities (tenant_id, entity_id, type_key, payload, valid_from) "
                    "VALUES (:t, 'ce-rls-1', 'cert_rls', '{\"entityId\":\"ce-rls-1\"}'::jsonb, '2026-12-29')"
                ),
                {"t": t_a},
            )
            conn.execute(
                text(
                    "INSERT INTO ckg_public_prospects (tenant_id, prospect_id, payload, order_count) "
                    "VALUES (:t, 'pr-rls-1', '{\"id\":\"pr-rls-1\"}'::jsonb, 0)"
                ),
                {"t": t_a},
            )
            conn.execute(
                text(
                    "INSERT INTO ckg_source_health (tenant_id, source_system, status, penalty) "
                    "VALUES (:t, 'probe42', 'degraded', 0.200)"
                ),
                {"t": t_a},
            )
            # Widened CHECK constraints accept ip_address & device_id
            conn.execute(
                text(
                    "INSERT INTO suppression_tombstones (tenant_id, identifier_hash, identifier_type, reason) "
                    "VALUES (:t, :h, 'ip_address', 'rls_test')"
                ),
                {"t": t_a, "h": "a" * 64},
            )
            conn.execute(
                text(
                    "INSERT INTO erasure_jobs (tenant_id, principal_hash, identifier_type, status, execute_after) "
                    "VALUES (:t, :h, 'device_id', 'scheduled_notice', now() + interval '48 hours')"
                ),
                {"t": t_a, "h": "b" * 64},
            )

        with engine.begin() as conn:
            conn.execute(text("SELECT set_config('app.current_tenant_id', :t, true)"), {"t": t_b})
            for table in ("ckg_entity_types", "ckg_custom_entities", "ckg_public_prospects", "ckg_source_health"):
                cnt = conn.execute(text(f"SELECT count(*) FROM {table}")).scalar()
                assert cnt == 0, f"Cross-tenant RLS leak on {table}: saw {cnt} rows"
    finally:
        with engine.begin() as conn:
            conn.execute(text("SELECT set_config('app.current_tenant_id', :t, true)"), {"t": t_a})
            conn.execute(text("DELETE FROM ckg_custom_entities WHERE tenant_id = :t"), {"t": t_a})
            conn.execute(text("DELETE FROM ckg_entity_types WHERE tenant_id = :t"), {"t": t_a})
            conn.execute(text("DELETE FROM ckg_public_prospects WHERE tenant_id = :t"), {"t": t_a})
            conn.execute(text("DELETE FROM ckg_source_health WHERE tenant_id = :t"), {"t": t_a})
            conn.execute(text("DELETE FROM suppression_tombstones WHERE tenant_id = :t"), {"t": t_a})
            conn.execute(text("DELETE FROM erasure_jobs WHERE tenant_id = :t"), {"t": t_a})
        engine.dispose()

"""PostgreSQL 17 persistence & restart-survival integration tests.

Requires a disposable PostgreSQL 17 database URL in `TEST_POSTGRES_URL`.
"""
from __future__ import annotations

import os

import pytest

from app.graph.contracts import AuditEvent, AuthContext, FlaggedIssue
from app.graph.postgres_repo import PostgresAuditLogger, PostgresGraphRepository

TEST_PG_URL = os.getenv("TEST_POSTGRES_URL", "")


@pytest.mark.skipif(not TEST_PG_URL, reason="Requires live PostgreSQL 17 TEST_POSTGRES_URL")
def test_postgres_persistence_across_repo_restart() -> None:
    auth = AuthContext(
        subject_id="judge-1",
        tenant_id="tenant-pg-test",
        territories=["KA-BLR"],
        scopes=["ckg:read"],
        is_admin=True,
    )
    repo1 = PostgresGraphRepository(database_url=TEST_PG_URL)
    flag = FlaggedIssue(
        id="flag-pg-persist-1",
        account_id="acc-pg-1",
        account_name="Test Robotics Pvt Ltd",
        claim_label="GSTIN",
        note="Verify persistence across restart",
        reported_by="judge@codered26.in",
        reported_at="2026-12-27",
        status="open",
    )
    repo1.create_flag(flag, tenant_id=auth.tenant_id)
    repo1.close()

    # Simulate FastAPI restart with fresh repository instance
    repo2 = PostgresGraphRepository(database_url=TEST_PG_URL)
    flags = repo2.list_flags(auth)
    assert any(f.id == "flag-pg-persist-1" for f in flags)
    resolved = repo2.resolve_flag("flag-pg-persist-1", tenant_id=auth.tenant_id)
    assert resolved is not None and resolved.status == "resolved"
    repo2.close()

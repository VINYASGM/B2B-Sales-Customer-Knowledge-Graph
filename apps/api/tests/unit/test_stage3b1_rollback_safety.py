"""Stage 3B.1 tests for cross-territory rollback authorization, legacy snapshot rejection, and snapshot RLS."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.graph.contracts import AuthContext, TokenVerifier
from app.graph.postgres_repo import PostgresGraphRepository
from app.graph.seed import InMemoryGraphRepository
from app.main import create_app
from app.mcp.auth import InMemoryAuditLogger
from tests.unit.test_stage3b_reversible_rollback import (
    _FakePgStore,
    _make_account,
    _make_match,
    _make_mocked_pg_repo,
)


def _admin_auth(tenant_id: str = "tenant-alpha") -> AuthContext:
    return AuthContext(
        subject_id="admin-1",
        tenant_id=tenant_id,
        scopes=["ckg:read", "ckg:steward"],
        is_admin=True,
        allow_unrestricted_territories=True,
    )


def _steward_auth(territories: list[str], tenant_id: str = "tenant-alpha") -> AuthContext:
    return AuthContext(
        subject_id="steward-terr",
        tenant_id=tenant_id,
        territories=territories,
        scopes=["ckg:read", "ckg:steward"],
        is_admin=False,
        allow_unrestricted_territories=False,
    )


def test_same_territory_merge_and_rollback_mocked() -> None:
    store = _FakePgStore()
    repo = _make_mocked_pg_repo(store)
    west_steward = _steward_auth(["West"])

    left = _make_account("acc-left", "tenant-alpha", "AABCK1122M", "27AABCK1122M1ZP", territory="West")
    right = _make_account("acc-right", "tenant-alpha", "AABCK8877P", "29AABCK8877P1ZJ", territory="West")
    repo.upsert_account(left, west_steward)
    repo.upsert_account(right, west_steward)
    repo.upsert_match(_make_match("match-1", left, right), west_steward)

    merged = repo.adjudicate_match("match-1", "merged", west_steward)
    assert merged is not None and merged.status == "merged"

    reverted = repo.rollback_match("match-1", west_steward)
    assert reverted is not None and reverted.status == "pending"
    assert repo.get_account("acc-left", west_steward) is not None
    assert repo.get_account("acc-right", west_steward) is not None


def test_cross_territory_merge_authorized_and_unauthorized_rollback_mocked() -> None:
    store = _FakePgStore()
    repo = _make_mocked_pg_repo(store)
    admin = _admin_auth()
    west_only = _steward_auth(["West"])
    west_and_south = _steward_auth(["West", "South"])

    left = _make_account("acc-left", "tenant-alpha", "AABCK1122M", "27AABCK1122M1ZP", territory="West")
    right = _make_account("acc-right", "tenant-alpha", "AABCK8877P", "29AABCK8877P1ZJ", territory="South")
    repo.upsert_account(left, admin)
    repo.upsert_account(right, admin)
    repo.upsert_match(_make_match("match-cross", left, right), admin)
    repo.adjudicate_match("match-cross", "merged", admin)

    # Steward authorized for only West cannot roll back West+South merge; no state changes occur
    with pytest.raises(PermissionError, match="acc-right"):
        repo.rollback_match("match-cross", west_only)

    assert ("tenant-alpha", "match-cross") in store.snapshots
    assert repo.list_matches(admin)[0].status == "merged"
    assert repo.get_account("acc-right", admin) is None
    assert repo.get_account("acc-left", admin) is not None
    assert len(repo.get_account("acc-left", admin).graph_nodes) == 2

    # Steward authorized for both West and South can roll back
    reverted = repo.rollback_match("match-cross", west_and_south)
    assert reverted is not None and reverted.status == "pending"
    assert repo.get_account("acc-left", admin) is not None
    assert repo.get_account("acc-right", admin) is not None
    assert ("tenant-alpha", "match-cross") not in store.snapshots


def test_cross_territory_admin_rollback_and_tenant_isolation_mocked() -> None:
    store = _FakePgStore()
    repo = _make_mocked_pg_repo(store)
    alpha_admin = _admin_auth("tenant-alpha")
    beta_admin = _admin_auth("tenant-beta")

    left = _make_account("acc-left", "tenant-alpha", "AABCK1122M", "27AABCK1122M1ZP", territory="West")
    right = _make_account("acc-right", "tenant-alpha", "AABCK8877P", "29AABCK8877P1ZJ", territory="South")
    repo.upsert_account(left, alpha_admin)
    repo.upsert_account(right, alpha_admin)
    repo.upsert_match(_make_match("match-cross", left, right), alpha_admin)
    repo.adjudicate_match("match-cross", "merged", alpha_admin)

    # Cross-tenant admin cannot roll back
    assert repo.rollback_match("match-cross", beta_admin) is None
    assert repo.list_matches(alpha_admin)[0].status == "merged"

    # Same-tenant admin can roll back cross-territory merge
    reverted = repo.rollback_match("match-cross", alpha_admin)
    assert reverted is not None and reverted.status == "pending"
    assert repo.get_account("acc-right", alpha_admin) is not None


@pytest.mark.parametrize("legacy_status", ["merged", "split"])
def test_legacy_match_without_snapshot_rejected_without_state_change_mocked(legacy_status: str) -> None:
    store = _FakePgStore()
    repo = _make_mocked_pg_repo(store)
    admin = _admin_auth()

    left = _make_account("acc-left", "tenant-alpha", "AABCK1122M", "27AABCK1122M1ZP")
    right = _make_account("acc-right", "tenant-alpha", "AABCK8877P", "29AABCK8877P1ZJ")
    repo.upsert_account(left, admin)
    repo.upsert_account(right, admin)
    legacy_match = _make_match("match-legacy", left, right).model_copy(update={"status": legacy_status})
    repo.upsert_match(legacy_match, admin)

    with pytest.raises(ValueError, match="no recoverable pre-merge snapshot exists"):
        repo.rollback_match("match-legacy", admin)

    assert repo.list_matches(admin)[0].status == legacy_status
    assert ("tenant-alpha", "match-legacy") not in store.snapshots
    assert repo.get_account("acc-left", admin) is not None
    assert repo.get_account("acc-right", admin) is not None


def test_api_rollback_maps_cross_territory_403_and_legacy_409_and_preserves_audit() -> None:
    class _StubVerifier(TokenVerifier):
        def verify_bearer(self, token: str, required_audience: str, required_scope: str) -> AuthContext:
            if token == "west-only":
                return _steward_auth(["West"], tenant_id="tenant-demo")
            return _admin_auth("tenant-demo")

    repo = InMemoryGraphRepository()
    audit_logger = InMemoryAuditLogger()
    app = create_app(
        repo=repo,
        audit_logger=audit_logger,
        token_verifier=_StubVerifier(),
        storage_backend="memory",
        require_auth=True,
    )
    client = TestClient(app)

    admin = _admin_auth("tenant-demo")
    left = _make_account("acc-w", "tenant-demo", "AABCK1122M", "27AABCK1122M1ZP", territory="West")
    right = _make_account("acc-s", "tenant-demo", "AABCK8877P", "29AABCK8877P1ZJ", territory="South")
    repo.upsert_account(left, admin)
    repo.upsert_account(right, admin)
    repo.upsert_match(_make_match("m-cross", left, right), admin)
    legacy = _make_match("m-legacy", left, right).model_copy(update={"status": "merged"})
    repo.upsert_match(legacy, admin)

    # Merge cross-territory match as admin
    assert (
        client.post(
            "/api/stewardship/matches/m-cross/adjudicate",
            json={"decision": "merged"},
            headers={"Authorization": "Bearer admin"},
        ).status_code
        == 200
    )
    audit_count_before = len(audit_logger.events)

    # West-only steward gets 403 Forbidden; no audit rollback event added
    resp_403 = client.post(
        "/api/stewardship/matches/m-cross/rollback",
        headers={"Authorization": "Bearer west-only"},
    )
    assert resp_403.status_code == 403
    assert len(audit_logger.events) == audit_count_before

    # Legacy match without snapshot gets 409 Conflict; status remains merged
    resp_409 = client.post(
        "/api/stewardship/matches/m-legacy/rollback",
        headers={"Authorization": "Bearer admin"},
    )
    assert resp_409.status_code == 409
    assert "no recoverable pre-merge snapshot exists" in resp_409.json()["detail"]
    assert len(audit_logger.events) == audit_count_before

    # Admin rollback of m-cross succeeds, and repeated rollback is idempotent
    assert (
        client.post(
            "/api/stewardship/matches/m-cross/rollback",
            headers={"Authorization": "Bearer admin"},
        ).status_code
        == 200
    )
    repeat_resp = client.post(
        "/api/stewardship/matches/m-cross/rollback",
        headers={"Authorization": "Bearer admin"},
    )
    assert repeat_resp.status_code == 200
    assert repeat_resp.json()["status"] == "pending"


def test_ensure_runtime_tables_configures_snapshot_rls_and_grants() -> None:
    executed_sql: list[str] = []

    def _exec(stmt, params=None):
        executed_sql.append(str(stmt))
        res = MagicMock()
        res.fetchone.return_value = None
        return res

    conn = MagicMock()
    conn.execute.side_effect = _exec

    PostgresGraphRepository._ensure_runtime_tables(conn)
    combined = "\n".join(executed_sql)

    assert "CREATE TABLE IF NOT EXISTS ckg_match_snapshots" in combined
    assert "ALTER TABLE ckg_match_snapshots ENABLE ROW LEVEL SECURITY;" in combined
    assert "ALTER TABLE ckg_match_snapshots FORCE ROW LEVEL SECURITY;" in combined
    assert "CREATE POLICY p_tenant_isolation_ckg_match_snapshots ON ckg_match_snapshots" in combined
    assert "GRANT SELECT, INSERT, UPDATE, DELETE ON ckg_match_snapshots TO ckg_app;" in combined

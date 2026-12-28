"""Stage 3B tests for complete reversible entity resolution rollback (mocked Postgres + in-memory)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.mcp.auth import InMemoryAuditLogger, InsufficientScopeError
from app.graph.contracts import (
    AccountRecord,
    ActiveFireInfo,
    AuthContext,
    ContestedClusterInfo,
    DraftOutreach,
    EpistemicKind,
    GraphEdgeData,
    GraphNodeData,
    HierarchyInfo,
    HierarchyTier,
    PossibleMatchCase,
    PossibleMatchSide,
    TokenVerifier,
)
from app.graph.postgres_repo import PostgresGraphRepository
from app.graph.seed import InMemoryGraphRepository
from app.main import create_app


def _make_account(account_id: str, tenant_id: str, pan: str, gstin: str, territory: str = "West") -> AccountRecord:
    return AccountRecord(
        id=account_id,
        tenant_id=tenant_id,
        name=f"Account {account_id}",
        industry="Industrial Automation",
        region="West",
        territory=territory,
        owner="rep-1",
        arr_inr_lakhs=45.0,
        active_fire=ActiveFireInfo(has_fire=False),
        draft_outreach=DraftOutreach(subject="Check-in", body="Hello", target_stakeholder_id="sh-1"),
        hierarchy=HierarchyInfo(
            commercial_group=f"Group {account_id}",
            legal_entity=f"Legal {account_id}",
            pan=pan,
            gstin=gstin,
            site_name=f"Site {account_id}",
        ),
        contested_cluster=ContestedClusterInfo(is_contested=False, reason=None, resolution_version=1),
        graph_nodes=[
            GraphNodeData(
                id=f"{account_id}-legal",
                label=f"Legal {account_id}",
                tier=HierarchyTier.LEGAL_ENTITY,
                statutory_id=pan,
                hop=0,
                relationship="self",
                provenance_id="prov-1",
                tenant_id=tenant_id,
                territory=territory,
            )
        ],
        graph_edges=[],
    )


def _make_match(match_id: str, left_acc: AccountRecord, right_acc: AccountRecord) -> PossibleMatchCase:
    return PossibleMatchCase(
        id=match_id,
        confidence=0.88,
        reason="Shared domain and similar name",
        survivorship_winner="left",
        status="pending",
        left=PossibleMatchSide(
            account_id=left_acc.id,
            name=left_acc.name,
            source="crm",
            pan=left_acc.hierarchy.pan,
            gstin=left_acc.hierarchy.gstin,
            email="left@kalyani.in",
            city="Pune",
        ),
        right=PossibleMatchSide(
            account_id=right_acc.id,
            name=right_acc.name,
            source="billing",
            pan=right_acc.hierarchy.pan,
            gstin=right_acc.hierarchy.gstin,
            email="right@kalyani.in",
            city="Mumbai",
        ),
    )


@dataclass
class _FakePgStore:
    """In-memory transactional simulator for PostgresGraphRepository unit tests."""

    accounts: dict[tuple[str, str], dict[str, Any]] = field(default_factory=dict)
    matches: dict[tuple[str, str], dict[str, Any]] = field(default_factory=dict)
    snapshots: dict[tuple[str, str], dict[str, Any]] = field(default_factory=dict)
    fail_on_match_update_status: str | None = None

    def make_engine(self) -> MagicMock:
        store = self

        class _TxConn:
            def __init__(self) -> None:
                self._backup: tuple[dict, dict, dict] | None = None

            def __enter__(self) -> _TxConn:
                self._backup = (
                    dict(store.accounts),
                    dict(store.matches),
                    dict(store.snapshots),
                )
                return self

            def __exit__(self, exc_type, exc, tb) -> None:
                if exc_type is not None and self._backup is not None:
                    store.accounts, store.matches, store.snapshots = self._backup

            def commit(self) -> None:
                pass

            def execute(self, stmt, params=None):
                sql = str(stmt)
                params = params or {}
                res = MagicMock()

                if "SELECT 1" in sql or "set_config" in sql:
                    return res

                if "FROM ckg_account_projections" in sql and "SELECT payload" in sql:
                    if "account_id = :account_id" in sql:
                        row = store.accounts.get((params["tenant_id"], params["account_id"]))
                        res.fetchone.return_value = (row,) if row is not None else None
                    elif "hierarchy" in sql:
                        pan = params["pan"]
                        found = next(
                            (
                                v
                                for (t, _), v in store.accounts.items()
                                if t == params["tenant_id"] and v.get("hierarchy", {}).get("pan") == pan
                            ),
                            None,
                        )
                        res.fetchone.return_value = (found,) if found is not None else None
                    else:
                        rows = [
                            (v,)
                            for (t, _), v in sorted(store.accounts.items())
                            if t == params["tenant_id"]
                        ]
                        res.fetchall.return_value = rows
                    return res

                if "INSERT INTO ckg_account_projections" in sql:
                    store.accounts[(params["tenant_id"], params["account_id"])] = json.loads(params["payload"])
                    return res

                if "DELETE FROM ckg_account_projections" in sql:
                    store.accounts.pop((params["tenant_id"], params["account_id"]), None)
                    return res

                if "FROM ckg_stewardship_matches" in sql and "SELECT payload" in sql:
                    if "match_id = :match_id" in sql:
                        row = store.matches.get((params["tenant_id"], params["match_id"]))
                        res.fetchone.return_value = (row,) if row is not None else None
                    else:
                        res.fetchall.return_value = [
                            (v,)
                            for (t, _), v in sorted(store.matches.items())
                            if t == params["tenant_id"]
                        ]
                    return res

                if "INSERT INTO ckg_stewardship_matches" in sql:
                    store.matches[(params["tenant_id"], params["match_id"])] = json.loads(params["payload"])
                    return res

                if "UPDATE ckg_stewardship_matches" in sql:
                    payload = json.loads(params["payload"])
                    if store.fail_on_match_update_status and payload.get("status") == store.fail_on_match_update_status:
                        raise RuntimeError("Simulated DB failure during match update")
                    store.matches[(params["tenant_id"], params["match_id"])] = payload
                    return res

                if "INSERT INTO ckg_match_snapshots" in sql:
                    key = (params["tenant_id"], params["match_id"])
                    if key not in store.snapshots:
                        store.snapshots[key] = json.loads(params["payload"])
                    return res

                if "FROM ckg_match_snapshots" in sql and "SELECT payload" in sql:
                    row = store.snapshots.get((params["tenant_id"], params["match_id"]))
                    res.fetchone.return_value = (row,) if row is not None else None
                    return res

                if "DELETE FROM ckg_match_snapshots" in sql:
                    store.snapshots.pop((params["tenant_id"], params["match_id"]), None)
                    return res

                return res

        engine = MagicMock()
        engine.connect.return_value = _TxConn()
        engine.begin.return_value = _TxConn()
        return engine


def _make_mocked_pg_repo(store: _FakePgStore) -> PostgresGraphRepository:
    engine = store.make_engine()
    with (
        patch("app.graph.postgres_repo.create_engine", return_value=engine),
        patch.object(PostgresGraphRepository, "_ensure_runtime_tables", return_value=None),
    ):
        return PostgresGraphRepository(database_url="postgresql://mock/test")


def test_postgres_merge_and_complete_rollback_restores_all_records_mocked() -> None:
    store = _FakePgStore()
    repo = _make_mocked_pg_repo(store)
    auth = AuthContext(
        subject_id="steward-1",
        tenant_id="tenant-alpha",
        scopes=["ckg:read", "ckg:steward"],
        is_admin=True,
        allow_unrestricted_territories=True,
    )

    left = _make_account("acc-left", "tenant-alpha", "AABCK1122M", "27AABCK1122M1ZP")
    right = _make_account("acc-right", "tenant-alpha", "AABCK8877P", "29AABCK8877P1ZJ")
    match = _make_match("match-1", left, right)

    repo.upsert_account(left, auth)
    repo.upsert_account(right, auth)
    repo.upsert_match(match, auth)

    # Merge: right account is deleted, left account gains TAX_UNIT node + edge, snapshot is saved
    merged = repo.adjudicate_match("match-1", "merged", auth)
    assert merged is not None
    assert merged.status == "merged"
    assert repo.get_account("acc-right", auth) is None
    merged_left = repo.get_account("acc-left", auth)
    assert merged_left is not None
    assert len(merged_left.graph_nodes) == 2
    assert len(merged_left.graph_edges) == 1
    assert merged_left.contested_cluster.resolution_version == 2
    assert ("tenant-alpha", "match-1") in store.snapshots

    # Rollback: restores both left (pre-merge nodes/edges) and right account, bumps resolution_version, deletes snapshot
    reverted = repo.rollback_match("match-1", auth)
    assert reverted is not None
    assert reverted.status == "pending"
    assert ("tenant-alpha", "match-1") not in store.snapshots

    restored_left = repo.get_account("acc-left", auth)
    restored_right = repo.get_account("acc-right", auth)
    assert restored_left is not None
    assert restored_right is not None
    assert len(restored_left.graph_nodes) == 1
    assert len(restored_left.graph_edges) == 0
    assert restored_left.contested_cluster.resolution_version == 3
    assert restored_right.hierarchy.pan == "AABCK8877P"


def test_postgres_repeated_rollback_is_idempotent_mocked() -> None:
    store = _FakePgStore()
    repo = _make_mocked_pg_repo(store)
    auth = AuthContext(
        subject_id="steward-1",
        tenant_id="tenant-alpha",
        scopes=["ckg:read", "ckg:steward"],
        is_admin=True,
        allow_unrestricted_territories=True,
    )

    left = _make_account("acc-left", "tenant-alpha", "AABCK1122M", "27AABCK1122M1ZP")
    right = _make_account("acc-right", "tenant-alpha", "AABCK8877P", "29AABCK8877P1ZJ")
    repo.upsert_account(left, auth)
    repo.upsert_account(right, auth)
    repo.upsert_match(_make_match("match-1", left, right), auth)

    repo.adjudicate_match("match-1", "merged", auth)
    first = repo.rollback_match("match-1", auth)
    second = repo.rollback_match("match-1", auth)

    assert first is not None and first.status == "pending"
    assert second is not None and second.status == "pending"
    restored_left = repo.get_account("acc-left", auth)
    assert restored_left is not None
    # Second rollback did not re-bump resolution_version
    assert restored_left.contested_cluster.resolution_version == 3


def test_postgres_cross_tenant_and_territory_rollback_rejected_mocked() -> None:
    store = _FakePgStore()
    repo = _make_mocked_pg_repo(store)
    alpha_admin = AuthContext(
        subject_id="steward-alpha",
        tenant_id="tenant-alpha",
        scopes=["ckg:read", "ckg:steward"],
        is_admin=True,
        allow_unrestricted_territories=True,
    )
    beta_admin = AuthContext(
        subject_id="steward-beta",
        tenant_id="tenant-beta",
        scopes=["ckg:read", "ckg:steward"],
        is_admin=True,
        allow_unrestricted_territories=True,
    )
    alpha_other_territory = AuthContext(
        subject_id="steward-south",
        tenant_id="tenant-alpha",
        territories=["South"],
        scopes=["ckg:read", "ckg:steward"],
        is_admin=False,
        allow_unrestricted_territories=False,
    )

    left = _make_account("acc-left", "tenant-alpha", "AABCK1122M", "27AABCK1122M1ZP", territory="West")
    right = _make_account("acc-right", "tenant-alpha", "AABCK8877P", "29AABCK8877P1ZJ", territory="West")
    repo.upsert_account(left, alpha_admin)
    repo.upsert_account(right, alpha_admin)
    repo.upsert_match(_make_match("match-1", left, right), alpha_admin)
    repo.adjudicate_match("match-1", "merged", alpha_admin)

    # Cross-tenant rollback must be rejected (returns None)
    assert repo.rollback_match("match-1", beta_admin) is None
    # Out-of-territory rollback must be rejected (returns None)
    assert repo.rollback_match("match-1", alpha_other_territory) is None
    # Match remains merged
    assert repo.list_matches(alpha_admin)[0].status == "merged"


def test_postgres_rollback_transaction_atomicity_on_failure_mocked() -> None:
    store = _FakePgStore()
    repo = _make_mocked_pg_repo(store)
    auth = AuthContext(
        subject_id="steward-1",
        tenant_id="tenant-alpha",
        scopes=["ckg:read", "ckg:steward"],
        is_admin=True,
        allow_unrestricted_territories=True,
    )

    left = _make_account("acc-left", "tenant-alpha", "AABCK1122M", "27AABCK1122M1ZP")
    right = _make_account("acc-right", "tenant-alpha", "AABCK8877P", "29AABCK8877P1ZJ")
    repo.upsert_account(left, auth)
    repo.upsert_account(right, auth)
    repo.upsert_match(_make_match("match-1", left, right), auth)
    repo.adjudicate_match("match-1", "merged", auth)

    store.fail_on_match_update_status = "pending"
    with pytest.raises(RuntimeError, match="Simulated DB failure"):
        repo.rollback_match("match-1", auth)

    # Transaction rolled back: snapshot, merged left account, absent right account, and merged match status remain intact
    assert ("tenant-alpha", "match-1") in store.snapshots
    assert repo.get_account("acc-right", auth) is None
    assert repo.list_matches(auth)[0].status == "merged"


def test_unauthorized_rollback_and_audit_preservation_in_memory() -> None:
    class _ScopeTokenVerifier(TokenVerifier):
        def verify_bearer(self, token: str, required_audience: str, required_scope: str) -> AuthContext:
            is_steward = token != "read-only"
            scopes = ["ckg:read", "ckg:steward"] if is_steward else ["ckg:read"]
            if required_scope and required_scope not in scopes:
                raise InsufficientScopeError(f"Missing required scope: {required_scope}")
            return AuthContext(
                subject_id="user-1",
                tenant_id="tenant-demo",
                roles=["steward"] if is_steward else ["viewer"],
                scopes=scopes,
                is_admin=is_steward,
                allow_unrestricted_territories=True,
            )

    audit_logger = InMemoryAuditLogger()
    repo = InMemoryGraphRepository()
    app = create_app(
        repo=repo,
        audit_logger=audit_logger,
        token_verifier=_ScopeTokenVerifier(),
        storage_backend="memory",
        require_auth=True,
    )
    client = TestClient(app)
    match_id = client.get("/api/stewardship/matches", headers={"Authorization": "Bearer steward"}).json()[0]["id"]

    # Unauthorized viewer cannot roll back even with a read token
    unauth_resp = client.post(
        f"/api/stewardship/matches/{match_id}/rollback",
        headers={"Authorization": "Bearer read-only"},
    )
    assert unauth_resp.status_code == 403

    # Authorized merge + rollback preserves both audit events
    assert (
        client.post(
            f"/api/stewardship/matches/{match_id}/adjudicate",
            json={"decision": "merged"},
            headers={"Authorization": "Bearer steward"},
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/stewardship/matches/{match_id}/rollback",
            headers={"Authorization": "Bearer steward"},
        ).status_code
        == 200
    )
    actions = [ev["action"] for ev in client.get("/api/stewardship/audit", headers={"Authorization": "Bearer steward"}).json()]
    assert "stewardship.match.merged" in actions
    assert "stewardship.match.rollback" in actions

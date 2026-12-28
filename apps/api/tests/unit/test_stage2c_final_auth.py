"""Stage 2C final territory (unassigned account) and draft approval authorization tests."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.core.auth import LocalOIDCDevStub
from app.core.config import Settings
from app.graph.contracts import (
    AccountRecord,
    ActiveFireInfo,
    AuthContext,
    ContestedClusterInfo,
    DraftOutreach,
    EpistemicKind,
    GraphNodeData,
    HierarchyInfo,
    HierarchyTier,
    SignalItem,
)
from app.graph.postgres_repo import OIDCTokenVerifierAdapter, _is_account_allowed
from app.graph.seed import InMemoryGraphRepository
from app.main import create_app


def _make_account(
    account_id: str,
    *,
    tenant_id: str = "tenant-a",
    territory: str | None = None,
    node_territories: tuple[str | None, ...] = (),
) -> AccountRecord:
    nodes = [
        GraphNodeData(
            id=f"{account_id}-n-{idx}",
            label=f"Node {idx}",
            tier=HierarchyTier.SITE_OR_LAB,
            hop=1,
            relationship="site",
            provenance_id="prov-1",
            tenant_id=tenant_id,
            territory=terr,
        )
        for idx, terr in enumerate(node_territories)
    ]
    return AccountRecord(
        id=account_id,
        name=f"Account {account_id}",
        industry="Industrial Automation",
        region="India",
        owner="Rep",
        arr_inr_lakhs=15.0,
        tenant_id=tenant_id,
        territory=territory,
        hierarchy=HierarchyInfo(
            commercial_group="Group",
            legal_entity=f"Account {account_id} Pvt Ltd",
            pan="AAACT1234A",
            gstin="27AAACT1234A1Z1",
            site_name="Main Site",
        ),
        active_fire=ActiveFireInfo(has_fire=False),
        contested_cluster=ContestedClusterInfo(is_contested=False),
        graph_nodes=nodes,
        draft_outreach=DraftOutreach(
            subject="Subject",
            body="Body",
            target_stakeholder_id="stk-1",
        ),
    )


def _make_signal(signal_id: str, account_id: str) -> SignalItem:
    return SignalItem(
        id=signal_id,
        account_id=account_id,
        account_name=f"Account {account_id}",
        title="Signal",
        bucket="Expansion",
        owner="Rep",
        detected_at="2026-12-27",
        actionable=True,
        suppressed_by_fire=False,
        suppressed_by_dpdp=False,
        epistemic=EpistemicKind.OBSERVED_FACT,
        recommended_action="Reach out",
        draft_subject="Draft Subject",
        draft_body="Draft Body",
        provenance_summary="Tally",
    )


def _make_auth_client(repo: InMemoryGraphRepository) -> tuple[TestClient, LocalOIDCDevStub]:
    settings = Settings(
        environment="development",
        airgapped_mode=True,
        oidc_issuer="https://localhost/.well-known/oidc-dev",
        oidc_audience="ckg-api",
        oidc_dev_stub_enabled=True,
        oidc_dev_stub_secret="test-secret-for-stage2c-final-auth",
    )
    app = create_app(
        repo=repo,
        token_verifier=OIDCTokenVerifierAdapter(settings=settings),
        storage_backend="memory",
        require_auth=True,
    )
    return TestClient(app), LocalOIDCDevStub(settings=settings)


def test_unassigned_accounts_denied_to_restricted_user_but_allowed_for_admin_and_unrestricted_dev() -> None:
    repo = InMemoryGraphRepository(seed=False)
    admin_auth = AuthContext(
        subject_id="admin-1",
        tenant_id="tenant-a",
        scopes=["ckg:read", "ckg:steward"],
        is_admin=True,
    )
    blr_rep = AuthContext(
        subject_id="rep-blr",
        tenant_id="tenant-a",
        territories=["KA-BLR"],
        scopes=["ckg:read"],
        is_admin=False,
    )
    unrestricted_dev = AuthContext(
        subject_id="dev-user",
        tenant_id="tenant-a",
        territories=[],
        scopes=["ckg:read"],
        is_admin=False,
        allow_unrestricted_territories=True,
    )

    acc_none = _make_account("acc-none", territory=None, node_territories=())
    acc_empty = _make_account("acc-empty", territory="", node_territories=())
    acc_ws = _make_account("acc-ws", territory="   ", node_territories=("", "   "))
    acc_empty_nodes = _make_account("acc-empty-nodes", territory=None, node_territories=(None, "", "  "))
    acc_blr = _make_account("acc-blr", territory="KA-BLR")
    acc_bom = _make_account("acc-bom", territory="MH-BOM")
    acc_multi = _make_account("acc-multi", territory="MH-BOM", node_territories=("  KA-BLR  ",))

    for acc in (acc_none, acc_empty, acc_ws, acc_empty_nodes, acc_blr, acc_bom, acc_multi):
        repo.upsert_account(acc, admin_auth)

    # Restricted Bengaluru rep sees ONLY KA-BLR and multi-territory containing KA-BLR
    assert {a.id for a in repo.list_accounts(blr_rep)} == {"acc-blr", "acc-multi"}
    for denied_acc in (acc_none, acc_empty, acc_ws, acc_empty_nodes, acc_bom):
        assert repo.get_account(denied_acc.id, blr_rep) is None
        assert _is_account_allowed(denied_acc, blr_rep) is False

    assert _is_account_allowed(acc_blr, blr_rep) is True
    assert _is_account_allowed(acc_multi, blr_rep) is True

    # Admin and explicitly unrestricted dev retain access to unassigned accounts
    assert len(repo.list_accounts(admin_auth)) == 7
    assert len(repo.list_accounts(unrestricted_dev)) == 7


def test_draft_approval_enforces_territory_via_account_and_signal_resolution() -> None:
    repo = InMemoryGraphRepository(seed=False)
    admin_auth = AuthContext(
        subject_id="admin-1",
        tenant_id="tenant-a",
        scopes=["ckg:read", "ckg:steward"],
        is_admin=True,
    )
    repo.upsert_account(_make_account("acc-blr", territory="KA-BLR"), admin_auth)
    repo.upsert_account(_make_account("acc-bom", territory="MH-BOM"), admin_auth)
    repo._signals.extend(
        [
            _make_signal("sig-blr", "acc-blr"),
            _make_signal("sig-bom", "acc-bom"),
        ]
    )

    client, stub = _make_auth_client(repo)
    blr_token = stub.issue_token(
        user_id="rep-blr",
        tenant_id="tenant-a",
        roles=["rep"],
        territories=["KA-BLR"],
        scopes=["ckg:read", "ckg:draft:approve"],
    )
    admin_token = stub.issue_token(
        user_id="admin-1",
        tenant_id="tenant-a",
        roles=["admin"],
        scopes=["ckg:read", "ckg:draft:approve"],
    )

    # Bengaluru user approving Bengaluru account & signal drafts -> 200
    assert client.post("/api/drafts/acc-blr/approve", headers={"Authorization": f"Bearer {blr_token}"}).status_code == 200
    assert client.post("/api/drafts/sig-blr/approve", headers={"Authorization": f"Bearer {blr_token}"}).status_code == 200
    assert ("tenant-a", "acc-blr") in repo._approved_drafts
    assert ("tenant-a", "sig-blr") in repo._approved_drafts

    # Bengaluru user approving Mumbai account, Mumbai signal, or unknown draft -> 403 and no approval persisted
    for forbidden_id in ("acc-bom", "sig-bom", "unknown-draft-id"):
        resp = client.post(
            f"/api/drafts/{forbidden_id}/approve",
            headers={"Authorization": f"Bearer {blr_token}"},
        )
        assert resp.status_code == 403, f"Expected 403 for {forbidden_id}, got {resp.status_code}"
        assert ("tenant-a", forbidden_id) not in repo._approved_drafts

    # Admin can approve Mumbai draft
    assert client.post("/api/drafts/acc-bom/approve", headers={"Authorization": f"Bearer {admin_token}"}).status_code == 200
    assert ("tenant-a", "acc-bom") in repo._approved_drafts

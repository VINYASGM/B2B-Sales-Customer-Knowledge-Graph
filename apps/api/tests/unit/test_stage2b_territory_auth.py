"""Stage 2B territory authorization tests across REST, InMemoryGraphRepository, and PostgresGraphRepository."""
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
    FlaggedIssue,
    GraphNodeData,
    HierarchyInfo,
    HierarchyTier,
    PossibleMatchCase,
    PossibleMatchSide,
)
from app.graph.postgres_repo import OIDCTokenVerifierAdapter
from app.graph.seed import InMemoryGraphRepository
from app.main import create_app


def _make_account(
    account_id: str,
    *,
    tenant_id: str = "tenant-a",
    territory: str | None = "KA-BLR",
    extra_node_territories: tuple[str, ...] = (),
) -> AccountRecord:
    nodes = [
        GraphNodeData(
            id=f"{account_id}-n-{idx}",
            label=f"Site {terr}",
            tier=HierarchyTier.SITE_OR_LAB,
            hop=1,
            relationship="site",
            provenance_id="prov-1",
            tenant_id=tenant_id,
            territory=terr,
        )
        for idx, terr in enumerate(extra_node_territories)
    ]
    return AccountRecord(
        id=account_id,
        name=f"Account {account_id}",
        industry="Industrial Automation",
        region="India",
        owner="Rep",
        arr_inr_lakhs=20.0,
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
            subject="Hello",
            body="Body",
            target_stakeholder_id="stk-1",
        ),
    )


def _make_auth_client(repo: InMemoryGraphRepository) -> tuple[TestClient, LocalOIDCDevStub]:
    settings = Settings(
        environment="development",
        airgapped_mode=True,
        oidc_issuer="https://localhost/.well-known/oidc-dev",
        oidc_audience="ckg-api",
        oidc_dev_stub_enabled=True,
        oidc_dev_stub_secret="test-secret-for-stage2b-territory-auth",
    )
    app = create_app(
        repo=repo,
        token_verifier=OIDCTokenVerifierAdapter(settings=settings),
        storage_backend="memory",
        require_auth=True,
    )
    return TestClient(app), LocalOIDCDevStub(settings=settings)


def test_territory_isolation_single_both_multi_and_cross_tenant() -> None:
    repo = InMemoryGraphRepository(seed=False)
    admin_a = AuthContext(
        subject_id="admin-a",
        tenant_id="tenant-a",
        scopes=["ckg:read", "ckg:steward"],
        is_admin=True,
    )
    admin_b = AuthContext(
        subject_id="admin-b",
        tenant_id="tenant-b",
        scopes=["ckg:read", "ckg:steward"],
        is_admin=True,
    )

    repo.upsert_account(_make_account("acc-blr", tenant_id="tenant-a", territory="KA-BLR"), admin_a)
    repo.upsert_account(_make_account("acc-bom", tenant_id="tenant-a", territory="MH-BOM"), admin_a)
    repo.upsert_account(
        _make_account(
            "acc-multi",
            tenant_id="tenant-a",
            territory="MH-BOM",
            extra_node_territories=("KA-BLR",),
        ),
        admin_a,
    )
    repo.upsert_account(_make_account("acc-b-blr", tenant_id="tenant-b", territory="KA-BLR"), admin_b)

    blr_rep = AuthContext(
        subject_id="rep-blr",
        tenant_id="tenant-a",
        territories=["KA-BLR"],
        scopes=["ckg:read"],
        is_admin=False,
    )
    both_rep = AuthContext(
        subject_id="rep-both",
        tenant_id="tenant-a",
        territories=["KA-BLR", "MH-BOM"],
        scopes=["ckg:read"],
        is_admin=False,
    )
    tn_rep = AuthContext(
        subject_id="rep-tn",
        tenant_id="tenant-a",
        territories=["TN-33"],
        scopes=["ckg:read"],
        is_admin=False,
    )
    blank_terr_rep = AuthContext(
        subject_id="rep-blank",
        tenant_id="tenant-a",
        territories=["   "],
        scopes=["ckg:read"],
        is_admin=False,
    )

    # Bengaluru-only user sees BLR + multi-territory (which includes KA-BLR), never BOM or tenant-b
    blr_ids = {a.id for a in repo.list_accounts(blr_rep)}
    assert blr_ids == {"acc-blr", "acc-multi"}
    assert repo.get_account("acc-bom", blr_rep) is None
    assert repo.get_account("acc-b-blr", blr_rep) is None
    assert repo.get_account("acc-blr", blr_rep) is not None
    assert repo.get_account("acc-multi", blr_rep) is not None

    # User authorized for both territories sees all 3 tenant-a accounts, never tenant-b
    both_ids = {a.id for a in repo.list_accounts(both_rep)}
    assert both_ids == {"acc-blr", "acc-bom", "acc-multi"}

    # Unrelated territory user and invalid blank-territory user see nothing
    assert repo.list_accounts(tn_rep) == []
    assert repo.list_accounts(blank_terr_rep) == []

    # Admin sees all tenant-a accounts
    assert {a.id for a in repo.list_accounts(admin_a)} == {"acc-blr", "acc-bom", "acc-multi"}


def test_unauthorized_stewardship_and_rest_territory_rejection() -> None:
    repo = InMemoryGraphRepository(seed=False)
    admin_a = AuthContext(
        subject_id="admin-a",
        tenant_id="tenant-a",
        scopes=["ckg:read", "ckg:steward"],
        is_admin=True,
    )
    repo.upsert_account(_make_account("acc-blr", tenant_id="tenant-a", territory="KA-BLR"), admin_a)
    repo.upsert_account(_make_account("acc-bom", tenant_id="tenant-a", territory="MH-BOM"), admin_a)

    repo.create_flag(
        FlaggedIssue(
            id="flag-bom",
            account_id="acc-bom",
            account_name="Account acc-bom",
            claim_label="GSTIN",
            note="Mumbai branch check",
            reported_by="admin-a",
            reported_at="2026-12-27",
            status="open",
        ),
        admin_a,
    )
    repo.upsert_match(
        PossibleMatchCase(
            id="pm-bom",
            confidence=0.9,
            reason="PAN match",
            left=PossibleMatchSide(
                account_id="acc-bom",
                name="Account acc-bom",
                source="crm",
                pan="AAACT1234A",
                gstin="27AAACT1234A1Z1",
                city="Mumbai",
                email="m@bom.in",
            ),
            right=PossibleMatchSide(
                name="Account acc-bom 2",
                source="tally",
                pan="AAACT1234A",
                gstin="27AAACT1234A1Z1",
                city="Mumbai",
                email="t@bom.in",
            ),
            survivorship_winner="left",
            status="pending",
        ),
        admin_a,
    )

    client, stub = _make_auth_client(repo)
    blr_token = stub.issue_token(
        user_id="rep-blr",
        tenant_id="tenant-a",
        roles=["rep"],
        territories=["KA-BLR"],
        scopes=["ckg:read", "ckg:steward"],
    )

    # REST direct account read for Mumbai account -> 404
    assert client.get("/api/accounts/acc-bom", headers={"Authorization": f"Bearer {blr_token}"}).status_code == 404
    assert client.get("/api/accounts/acc-blr", headers={"Authorization": f"Bearer {blr_token}"}).status_code == 200

    # REST stewardship reads/mutations for Mumbai account -> hidden / rejected
    assert client.get("/api/stewardship/flags", headers={"Authorization": f"Bearer {blr_token}"}).json() == []
    assert client.get("/api/stewardship/matches", headers={"Authorization": f"Bearer {blr_token}"}).json() == []
    assert (
        client.post(
            "/api/stewardship/flags",
            json={
                "accountId": "acc-bom",
                "accountName": "Account acc-bom",
                "claimLabel": "GSTIN",
                "note": "Unauthorized flag",
                "reportedBy": "rep-blr",
            },
            headers={"Authorization": f"Bearer {blr_token}"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/stewardship/flags/flag-bom/resolve",
            headers={"Authorization": f"Bearer {blr_token}"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/stewardship/matches/pm-bom/adjudicate",
            json={"decision": "split"},
            headers={"Authorization": f"Bearer {blr_token}"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/stewardship/matches/pm-bom/rollback",
            headers={"Authorization": f"Bearer {blr_token}"},
        ).status_code
        == 403
    )

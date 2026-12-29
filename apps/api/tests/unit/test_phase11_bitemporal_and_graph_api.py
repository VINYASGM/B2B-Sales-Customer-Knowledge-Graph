"""Phase 11 TDD: Dual bi-temporal query engine, /api/graph & Evidence Review API tests."""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.auth import LocalOIDCDevStub, RoleType
from app.core.config import Settings
from app.graph.contracts import AuthContext, EpistemicKind
from app.graph.postgres_repo import OIDCTokenVerifierAdapter, PostgresGraphRepository
from app.graph.seed import InMemoryGraphRepository
from app.main import create_app


def _make_auth_headers(
    *,
    role: RoleType = "rep",
    tenant_id: str = "tenant-demo",
    territories: list[str] | None = None,
    subject_id: str = "user-rep-1",
    allow_unrestricted: bool = True,
) -> tuple[TestClient, dict[str, str]]:
    repo = InMemoryGraphRepository(seed=True)
    settings = Settings(
        environment="development",
        airgapped_mode=True,
        oidc_issuer="https://localhost/realms/thinkgraph",
        oidc_audience="ckg-api",
        oidc_dev_stub_enabled=True,
        oidc_dev_stub_secret="phase11-bitemporal-test-secret-0123456789",
        audit_hmac_secret="phase11-bitemporal-audit-secret-0123456789",
    )
    app = create_app(
        repo=repo,
        token_verifier=OIDCTokenVerifierAdapter(settings=settings),
        storage_backend="memory",
        require_auth=True,
    )
    stub = LocalOIDCDevStub(settings=settings)
    tok = stub.issue_token(
        user_id=subject_id,
        tenant_id=tenant_id,
        roles=[role],
        territories=territories or (["*"] if allow_unrestricted else ["MH-27", "TN-33"]),
        scopes=["ckg:read", "ckg:write", "ckg:steward"] if role in {"admin", "steward"} else ["ckg:read", "ckg:write"],
        expires_minutes=60,
    )
    return TestClient(app), {"Authorization": f"Bearer {tok}"}


def test_global_graph_endpoint_returns_company_and_person_nodes_with_filters() -> None:
    client, headers = _make_auth_headers(role="admin", subject_id="admin-1")
    resp = client.get("/api/graph", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["totalCompanyNodes"] >= 3
    assert data["totalPersonNodes"] >= 2
    kinds = {n["entityKind"] for n in data["nodes"]}
    assert "company" in kinds and "person" in kinds
    assert all(e.get("provenanceId") for e in data["edges"])

    only_people = client.get("/api/graph?entity_kind=person", headers=headers).json()
    assert all(n["entityKind"] == "person" for n in only_people["nodes"])

    only_observed = client.get(f"/api/graph?epistemic={EpistemicKind.OBSERVED_FACT.value}", headers=headers).json()
    assert all(e["epistemic"] == "OBSERVED_FACT" for e in only_observed["edges"])

    only_fires = client.get("/api/graph?only_fires=true", headers=headers).json()
    assert only_fires["nodes"]
    assert all(n.get("activeFire") for n in only_fires["nodes"])

    # Verify confidence, epistemic, conflict, group, and connector enrichment
    scored_nodes = [n for n in data["nodes"] if n.get("confidence") is not None]
    assert len(scored_nodes) == len(data["nodes"])
    assert all(0.0 <= n["confidence"] <= 1.0 for n in scored_nodes)
    assert all(n.get("commercialGroup") for n in data["nodes"] if n["entityKind"] == "company")
    assert any(n.get("epistemic") == "OBSERVED_FACT" for n in data["nodes"])
    assert all(0.0 <= e["confidence"] <= 1.0 for e in data["edges"])


def test_dual_bitemporal_valid_time_and_system_time_travel() -> None:
    client, headers = _make_auth_headers(role="admin", subject_id="admin-1")

    # 1) Valid Time 2025-05-01 (before KA-29 branch valid_from 2025-10-08!)
    past_valid = client.get(
        "/api/accounts/bajaj-precision-robotics?as_of=2025-05-01",
        headers=headers,
    )
    assert past_valid.status_code == 200
    body_pv = past_valid.json()
    node_ids_pv = {n["id"] for n in body_pv["graphNodes"]}
    assert "bpr-gst-ka" not in node_ids_pv
    # Historical FY24 timeline event IS visible in 2025-05-01!
    tl_ids_pv = {t["id"] for t in body_pv["timeline"]}
    assert "tl-bpr-0" in tl_ids_pv
    # ARR dynamically recalculated for 2025-05-01 (pre-FY26 renewal)
    assert body_pv["arrInrLakhs"] < 48.5

    # 2) Dual System Time: 2025-05-01 valid time BUT recorded time 2025-01-01 (before retroactive ingest 2025-07-15!)
    before_retro = client.get(
        "/api/accounts/bajaj-precision-robotics?as_of=2025-05-01&system_as_of=2025-01-01",
        headers=headers,
    )
    assert before_retro.status_code == 200
    tl_ids_br = {t["id"] for t in before_retro.json()["timeline"]}
    assert "tl-bpr-0" not in tl_ids_br

    # 3) Present valid time with compare_as_of produces diff badges
    diff_graph = client.get(
        "/api/graph?as_of=2026-12-29&system_as_of=2026-12-29&compare_as_of=2025-05-01",
        headers=headers,
    )
    assert diff_graph.status_code == 200
    ds = diff_graph.json()["diffSummary"]
    assert ds["added"] >= 1


def test_evidence_bundle_separates_direct_and_inherited_and_edge_provenance() -> None:
    client, headers = _make_auth_headers(role="admin", subject_id="admin-1")

    node_ev = client.get(
        "/api/accounts/bajaj-precision-robotics/evidence?node_id=bpr-legal",
        headers=headers,
    )
    assert node_ev.status_code == 200
    nb = node_ev.json()
    assert nb["subjectKind"] == "node"
    assert nb["sources"][0]["id"] == "prov-bpr-node-leg"
    assert nb["inheritedFromNodeId"] == "bpr-group"

    edge_ev = client.get(
        "/api/accounts/bajaj-precision-robotics/evidence?edge_id=e-bpr-2",
        headers=headers,
    )
    assert edge_ev.status_code == 200
    eb = edge_ev.json()
    assert eb["subjectKind"] == "edge"
    assert eb["sources"][0]["id"] == "prov-bpr-node-gst-ka"


def test_global_graph_marks_recorded_data_added_milestones_and_four_tiers() -> None:
    client, headers = _make_auth_headers(role="admin", subject_id="admin-1")
    resp = client.get("/api/graph?entity_kind=company", headers=headers)
    assert resp.status_code == 200
    data = resp.json()

    recorded = [m for m in data["milestones"] if m.get("kind") == "recorded"]
    assert recorded, "Expected recorded/data-added milestone markers from ingested_at dates"
    assert all(m.get("count", 0) >= 1 for m in recorded)

    tiers = {n["tier"] for n in data["nodes"]}
    assert {"COMMERCIAL_GROUP", "LEGAL_ENTITY", "TAX_UNIT", "SITE_OR_LAB"}.issubset(tiers)
    assert all(n["entityKind"] == "company" for n in data["nodes"])

    # Historical system_as_of before bulk seed ingestion must NOT fabricate ghost tier-group nodes
    early = client.get("/api/graph?entity_kind=company&system_as_of=2025-10-10", headers=headers).json()
    assert not any("-tier-group" in n["id"] for n in early["nodes"])

    # Upsert timestamp guard fills missing ingested_at / valid_from on nodes & edges
    sample_acc = InMemoryGraphRepository(seed=True).list_accounts(
        AuthContext(subject_id="u", tenant_id="tenant-demo", is_admin=True)
    )[0]
    stripped = sample_acc.model_copy(
        update={
            "graph_nodes": [
                sample_acc.graph_nodes[0].model_copy(update={"ingested_at": None, "valid_from": None})
            ],
            "graph_edges": [
                sample_acc.graph_edges[0].model_copy(update={"ingested_at": None, "valid_from": None})
            ],
        }
    )
    stamped = PostgresGraphRepository._ensure_ingested_timestamps(stripped)
    assert stamped.graph_nodes[0].ingested_at is not None
    assert stamped.graph_nodes[0].valid_from is not None
    assert stamped.graph_edges[0].ingested_at is not None
    assert stamped.graph_edges[0].valid_from is not None


def test_evidence_review_persistence_rbac_and_tenant_isolation() -> None:
    rep_client, rep_headers = _make_auth_headers(
        role="rep",
        subject_id="rep-rohan",
        territories=["MH-27", "TN-33"],
        allow_unrestricted=False,
    )

    # rep can verify evidence
    ok = rep_client.post(
        "/api/accounts/bajaj-precision-robotics/evidence/prov-bpr-node-leg/review",
        headers=rep_headers,
        json={"action": "verified", "note": "Confirmed against MCA PDF"},
    )
    assert ok.status_code in {200, 201}
    assert ok.json()["actorId"] == "rep-rohan"

    # review persists on GET /evidence
    ev_after = rep_client.get(
        "/api/accounts/bajaj-precision-robotics/evidence?node_id=bpr-legal",
        headers=rep_headers,
    )
    assert ev_after.status_code == 200
    assert any(r["action"] == "verified" and r["actorId"] == "rep-rohan" for r in ev_after.json()["reviews"])

    # rep gets 403 attempting conflict_resolved
    denied = rep_client.post(
        "/api/accounts/bajaj-precision-robotics/evidence/prov-bpr-2/review",
        headers=rep_headers,
        json={"action": "conflict_resolved", "winningSource": "Tally Prime"},
    )
    assert denied.status_code == 403

    # steward succeeds resolving conflicts
    stw_client, stw_headers = _make_auth_headers(role="steward", subject_id="steward-vikram")
    res_ok = stw_client.post(
        "/api/accounts/bajaj-precision-robotics/evidence/prov-bpr-2/review",
        headers=stw_headers,
        json={"action": "conflict_resolved", "winningSource": "Tally Prime", "note": "Ledger authoritative"},
    )
    assert res_ok.status_code in {200, 201}
    assert res_ok.json()["winningSource"] == "Tally Prime"

    # cross-tenant fails closed (404)
    other_client, other_headers = _make_auth_headers(
        role="admin",
        tenant_id="tenant-other",
        subject_id="other-admin",
    )
    cross = other_client.get(
        "/api/accounts/bajaj-precision-robotics/evidence?node_id=bpr-legal",
        headers=other_headers,
    )
    assert cross.status_code == 404

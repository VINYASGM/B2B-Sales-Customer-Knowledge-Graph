"""Phase 12 tests: unified lookup, territory structured ranking, public lead discovery, next needs & source health."""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.graph.contracts import AuthContext
from app.main import create_app
from app.workflows.lead_discovery import discover_public_lookalikes


def test_account_lookup_all_four_methods_and_brief() -> None:
    app = create_app(storage_backend="memory")
    client = TestClient(app)
    accounts = client.get("/api/accounts").json()
    bajaj = next(a for a in accounts if a["id"] == "bajaj-precision-robotics")
    gstin = bajaj["hierarchy"]["gstin"]
    domain = bajaj["emailDomains"][0]
    phone = bajaj["phones"][0]

    for query, expected_kind in [
        ("Bajaj Precision", "name"),
        (gstin, "gstin"),
        (domain, "email_domain"),
        (phone, "phone"),
    ]:
        resp = client.get("/api/accounts/lookup", params={"q": query})
        assert resp.status_code == 200
        hits = resp.json()
        assert hits, f"Expected match for {query}"
        assert hits[0]["accountId"] == "bajaj-precision-robotics"
        assert hits[0]["matchedBy"] == expected_kind

    brief = client.get("/api/accounts/bajaj-precision-robotics/brief").json()
    assert brief["whoAndWhere"]["gstin"] == gstin
    assert brief["purchaseHistory"]["totalOrders"] == 6
    assert brief["browsingActivity"]["sessionCount"] >= 1
    assert len(brief["publicProjects"]) >= 1
    assert brief["whatToPitch"]["suppressedByFire"] is True


def test_territory_structured_filters_and_rank_order() -> None:
    app = create_app(storage_backend="memory")
    client = TestClient(app)

    resp = client.post(
        "/api/territory/query",
        json={
            "query": "",
            "filters": {"pinCode": "411026", "productCategory": "Servo Drives"},
            "hops": 2,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["totalCount"] >= 1
    rows = body["rankedRows"]
    assert rows[0]["primaryPin"] == "411026"
    scores = [r["rankScore"] for r in rows]
    assert scores == sorted(scores, reverse=True)


def test_public_lead_discovery_excludes_existing_and_ordered() -> None:
    app = create_app(storage_backend="memory")
    repo = app.state.repo
    auth = AuthContext(subject_id="u", tenant_id="tenant-demo", is_admin=True, allow_unrestricted_territories=True)
    accounts = repo.list_accounts(auth)
    prospects = repo.list_prospects(auth)
    assert len(prospects) == 10

    # Inject duplicate existing customer PAN & an ordered prospect
    ordered_trap = prospects[0].model_copy(update={"id": "trap-ordered", "order_count": 2})
    dup_pan_trap = prospects[1].model_copy(update={"id": "trap-pan", "pan": accounts[0].hierarchy.pan})
    res = discover_public_lookalikes(accounts, [*prospects, ordered_trap, dup_pan_trap], top_k=20)
    assert res.excluded_existing_or_ordered == 2
    assert all(lead.order_count == 0 and lead.never_ordered_verified for lead in res.leads)
    assert all(lead.evidence_reasons for lead in res.leads)


def test_next_needs_and_source_health_degradation() -> None:
    app = create_app(storage_backend="memory")
    client = TestClient(app)

    nn = client.get("/api/accounts/kavach-ev-powertrains/next-needs")
    assert nn.status_code == 200
    data = nn.json()
    assert data["buyingStage"]
    assert "own_history" in data["evidencePillarsUsed"]

    # Mark source unreachable -> brief stays 200 OK with degradedSources populated
    r_down = client.put(
        "/api/compliance/source-health/gem_public_tenders",
        json={"status": "unreachable", "errorDetail": "Simulated outage"},
    )
    assert r_down.status_code == 200
    brief_deg = client.get("/api/accounts/kavach-ev-powertrains/brief")
    assert brief_deg.status_code == 200
    assert "gem_public_tenders" in brief_deg.json()["degradedSources"]

    # Restore healthy
    r_up = client.put(
        "/api/compliance/source-health/gem_public_tenders",
        json={"status": "healthy"},
    )
    assert r_up.status_code == 200

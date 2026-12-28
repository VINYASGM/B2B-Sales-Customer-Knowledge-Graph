"""Temporary in-memory functional workflow tests for Phase 5 end-to-end customer journeys.

NOTE: These tests run against a disposable InMemoryGraphRepository(seed=False) and
InMemoryAuditLogger. Persistent PostgreSQL 17 verification remains pending until
Docker/PostgreSQL is available in the environment.
"""
from __future__ import annotations

import json

from fastapi.testclient import TestClient

from app.graph.seed import InMemoryGraphRepository
from app.main import create_app


def _make_disposable_client() -> TestClient:
    repo = InMemoryGraphRepository(seed=False)
    app = create_app(repo=repo)
    return TestClient(app)


def test_empty_database_state_returns_empty_lists_and_zero_health() -> None:
    client = _make_disposable_client()
    assert client.get("/api/accounts").json() == []
    assert client.get("/api/signals").json() == []
    assert client.get("/api/stewardship/matches").json() == []
    assert client.get("/api/stewardship/flags").json() == []
    health = client.get("/api/stewardship/health").json()
    assert len(health) == 5
    assert health[0]["value"] == "0.0%"


def test_valid_customer_ingestion_normalizes_and_builds_4tier_graph() -> None:
    client = _make_disposable_client()

    # Dry-run preview must not mutate repository
    payload = json.dumps(
        [
            {
                "name": "  Tata Autocomp Robotics Pvt. Ltd. ",
                "pan": "aaact1234a",
                "gstin": "27AAACT1234A1Z1",
                "industry": "Automotive Robotics",
                "city": "Pune",
                "owner": "Meera Nair",
                "arr_inr_lakhs": 54.5,
                "email": "Sourcing@TataRobotics.IN",
                "phone": "9822011223",
                "payment_terms": "Net 45",
            }
        ]
    )
    preview = client.post(
        "/api/onboarding/preview",
        json={"content": payload, "format": "json", "sourceSystem": "tally_prime"},
    )
    assert preview.status_code == 200
    assert preview.json()["zeroMutations"] is True
    assert preview.json()["recordsAccepted"] == 1
    assert client.get("/api/accounts").json() == []

    # Live ingestion
    ingest = client.post(
        "/api/onboarding/ingest",
        json={"content": payload, "format": "json", "sourceSystem": "tally_prime"},
    )
    assert ingest.status_code == 200
    data = ingest.json()
    assert data["recordsAccepted"] == 1
    assert data["newAccountsCreated"] == 1

    accounts = client.get("/api/accounts").json()
    assert len(accounts) == 1
    acc = accounts[0]
    assert acc["hierarchy"]["pan"] == "AAACT1234A"
    assert acc["hierarchy"]["gstin"] == "27AAACT1234A1Z1"
    assert acc["stakeholders"][0]["email"] == "sourcing@tatarobotics.in"
    assert acc["stakeholders"][0]["phone"] == "+919822011223"

    tiers = {n["tier"] for n in acc["graphNodes"]}
    assert tiers == {"COMMERCIAL_GROUP", "LEGAL_ENTITY", "TAX_UNIT", "SITE_OR_LAB"}
    assert len(acc["graphEdges"]) == 3


def test_invalid_customer_rejection_preserves_empty_repo() -> None:
    client = _make_disposable_client()

    # Invalid GSTIN checksum & invalid PAN
    bad_payload = json.dumps(
        [
            {"name": "Bad GSTIN Co", "gstin": "27AAACT1234A1Z9"},
            {"name": "Bad PAN Co", "pan": "12345"},
            {"pan": "AAACT1234A"},  # Missing name
        ]
    )
    resp = client.post(
        "/api/onboarding/ingest",
        json={"content": bad_payload, "format": "json", "sourceSystem": "csv_upload"},
    )
    assert resp.status_code == 422
    assert len(resp.json()["detail"]["errors"]) == 3
    assert client.get("/api/accounts").json() == []


def test_dynamic_matching_conflict_detection_and_non_matching_records() -> None:
    client = _make_disposable_client()

    # 1. Seed first customer via POST /api/accounts
    r1 = client.post(
        "/api/accounts",
        json={
            "name": "Apex Precision Drives Pvt. Ltd.",
            "pan": "AABCA9988K",
            "gstin": "27AABCA9988K1ZX",
            "city": "Pune",
            "owner": "Rohan Deshmukh",
            "arrInrLakhs": 30.0,
            "email": "ops@apexdrives.in",
            "paymentTerms": "Net 45",
        },
    )
    assert r1.status_code == 201

    # 2. Ingest same PAN in another state (KA-29) with conflicting payment terms (Net 60) -> AUTO_MERGE + conflict
    csv_branch = (
        "name,pan,gstin,city,payment_terms\n"
        "Apex Precision Drives Pvt. Ltd.,AABCA9988K,29AABCA9988K1ZT,Bengaluru,Net 60\n"
        "Completely Unrelated Systems Ltd.,AADCU5544M,33AADCU5544M1Z2,Chennai,Net 30\n"
    )
    r2 = client.post(
        "/api/onboarding/ingest",
        json={"content": csv_branch, "format": "csv", "sourceSystem": "tally_prime"},
    )
    assert r2.status_code == 200
    summary = r2.json()
    assert summary["accountsMerged"] == 1
    assert summary["newAccountsCreated"] == 1
    assert summary["conflictsFlagged"] >= 1

    accounts = client.get("/api/accounts").json()
    assert len(accounts) == 2
    apex = next(a for a in accounts if a["hierarchy"]["pan"] == "AABCA9988K")
    tax_units = [n for n in apex["graphNodes"] if n["tier"] == "TAX_UNIT"]
    assert len(tax_units) == 2

    flags = client.get("/api/stewardship/flags").json()
    assert any("Payment Terms" in f["claimLabel"] for f in flags)


def test_possible_match_merge_rollback_and_audit_history() -> None:
    client = _make_disposable_client()

    # Two records with same corporate domain & similar name but different PAN -> POSSIBLE_MATCH
    r1 = client.post(
        "/api/accounts",
        json={
            "name": "Kalyani Motion Systems Pvt. Ltd.",
            "pan": "AABCK1122M",
            "gstin": "27AABCK1122M1ZP",
            "city": "Pune",
            "email": "cto@kalyanimotion.in",
        },
    )
    assert r1.status_code == 201

    r2 = client.post(
        "/api/accounts",
        json={
            "name": "Kalyani Motion Controls",
            "pan": "AABCK8877P",
            "gstin": "27AABCK8877P1ZJ",
            "city": "Pune",
            "email": "sales@kalyanimotion.in",
        },
    )
    assert r2.status_code == 201

    matches = client.get("/api/stewardship/matches").json()
    assert len(matches) == 1
    match_id = matches[0]["id"]
    assert matches[0]["status"] == "pending"

    # Merge
    m_resp = client.post(f"/api/stewardship/matches/{match_id}/adjudicate", json={"decision": "merged"})
    assert m_resp.status_code == 200
    assert m_resp.json()["status"] == "merged"
    assert len(client.get("/api/accounts").json()) == 1

    # Rollback
    rb_resp = client.post(f"/api/stewardship/matches/{match_id}/rollback")
    assert rb_resp.status_code == 200
    assert rb_resp.json()["status"] == "pending"
    assert len(client.get("/api/accounts").json()) == 2

    # Audit history recorded all operations
    audit = client.get("/api/stewardship/audit").json()
    actions = [ev["action"] for ev in audit]
    assert "stewardship.match.merged" in actions
    assert "stewardship.match.rollback" in actions
    assert "account.create" in actions


def test_bitemporal_as_of_filtering() -> None:
    client = _make_disposable_client()
    client.post(
        "/api/accounts",
        json={
            "name": "Deccan Servo Works Pvt. Ltd.",
            "pan": "AABCD1122K",
            "gstin": "27AABCD1122K1Z0",
            "city": "Pune",
        },
    )
    acc_id = client.get("/api/accounts").json()[0]["id"]
    past = client.get(f"/api/accounts/{acc_id}?as_of=2020-01-01").json()
    assert past["asOf"] == "2020-01-01"
    assert past["timeline"] == []
    assert past["claims"] == []


def test_bug1_aether_and_demo_accounts_ingested_and_accessible() -> None:
    import json

    client = _make_disposable_client()
    payload = [
        {
            "name": "Aether EV Powertrain Systems Ltd",
            "pan": "AABCA5678K",
            "gstin": "29AABCA5678K1Z6",
            "industry": "Electric Mobility & Battery Pack OEM",
            "city": "Bengaluru",
            "territory": "KA-BLR",
            "owner": "Ananya Iyer",
            "arr_inr_lakhs": 62.0,
        },
        {
            "name": "Bajaj Precision Robotics Pvt Ltd",
            "pan": "AAACB1234F",
            "gstin": "27AAACB1234F1Z9",
            "city": "Pune",
            "territory": "MH-27",
            "arr_inr_lakhs": 48.5,
        },
    ]
    res = client.post(
        "/api/onboarding/ingest",
        json={"content": json.dumps(payload), "format": "json", "sourceSystem": "demo_seed"},
    )
    assert res.status_code == 200
    assert res.json()["newAccountsCreated"] == 2
    accounts = client.get("/api/accounts").json()
    ids = {a["id"] for a in accounts}
    assert "aether-ev-powertrain-systems-ltd" in ids
    assert client.get("/api/accounts/aether-ev-powertrain-systems-ltd").status_code == 200


def test_bug2_onboarding_edited_payload_updates_record_and_rejects_empty() -> None:
    import json

    client = _make_disposable_client()
    empty_res = client.post(
        "/api/onboarding/ingest",
        json={"content": "   ", "format": "json", "sourceSystem": "tally_prime"},
    )
    assert empty_res.status_code == 422

    initial = [
        {
            "name": "Bharat Forge Robotics Pvt. Ltd.",
            "pan": "AAACB4123D",
            "gstin": "27AAACB4123D1ZB",
            "city": "Pune",
            "owner": "Rohan Deshmukh",
            "arr_inr_lakhs": 34.0,
            "contact_name": "Deepak Kulkarni",
            "email": "procurement@bharatforgerobotics.in",
        }
    ]
    r1 = client.post(
        "/api/onboarding/ingest",
        json={"content": json.dumps(initial), "format": "json", "sourceSystem": "tally_prime"},
    )
    assert r1.status_code == 200
    assert r1.json()["newAccountsCreated"] == 1

    edited = [
        {
            "name": "Bharat Forge Robotics Pvt. Ltd.",
            "pan": "AAACB4123D",
            "gstin": "27AAACB4123D1ZB",
            "city": "Mumbai",
            "owner": "Ananya Iyer",
            "arr_inr_lakhs": 75.5,
            "contact_name": "Siddharth Rao",
            "email": "procurement@bharatforgerobotics.in",
        }
    ]
    r2 = client.post(
        "/api/onboarding/ingest",
        json={"content": json.dumps(edited), "format": "json", "sourceSystem": "tally_prime"},
    )
    assert r2.status_code == 200
    body = r2.json()
    assert body["accountsMerged"] == 1
    assert "bharat-forge-robotics-pvt-ltd" in body["mergedAccountIds"]

    updated = client.get("/api/accounts/bharat-forge-robotics-pvt-ltd").json()
    assert updated["arrInrLakhs"] == 75.5
    assert updated["owner"] == "Ananya Iyer"
    assert "Mumbai" in updated["region"]
    assert any(s["name"] == "Siddharth Rao" for s in updated["stakeholders"])


def test_territory_query_contract_returns_chips_and_results() -> None:
    import json

    client = _make_disposable_client()
    client.post(
        "/api/onboarding/ingest",
        json={
            "content": json.dumps([
                {
                    "name": "Bajaj Precision Robotics Pvt Ltd",
                    "pan": "AAACB1234F",
                    "gstin": "27AAACB1234F1Z9",
                    "city": "Pune",
                    "region": "Maharashtra (27)",
                    "arr_inr_lakhs": 48.5,
                }
            ]),
            "format": "json",
            "sourceSystem": "tally_prime",
        },
    )
    tq = client.post(
        "/api/territory/query",
        json={"query": "Maharashtra accounts with no active fire", "hops": 2},
    )
    assert tq.status_code == 200
    data = tq.json()
    assert "chips" in data and len(data["chips"]) >= 1
    assert "results" in data and len(data["results"]) == 1
    assert data["totalCount"] == 1

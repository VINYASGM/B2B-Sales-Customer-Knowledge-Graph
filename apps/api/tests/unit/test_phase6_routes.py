"""RED tests for Phase 6 REST API routes (FR-A1..FR-A7 + Domain 10)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import create_app


def test_hardware_design_in_routes() -> None:
    client = TestClient(create_app(storage_backend="memory"))
    r = client.get("/api/accounts/bajaj-precision-robotics/hardware-design-in")
    assert r.status_code == 200
    data = r.json()
    assert data["accountId"] == "bajaj-precision-robotics"
    assert data["upsellPausedByFire"] is True

    bom = client.post(
        "/api/accounts/kavach-ev-powertrains/hardware-design-in/bom-check",
        json={"parts": [{"partNumber": "JETSON-AGX-XAVIER", "quantity": 5}]},
    )
    assert bom.status_code == 200
    assert bom.json()["obsolescenceAlerts"][0]["replacementPart"] == "JETSON-AGX-ORIN-64"


def test_collaboration_snapshots_and_notes_routes() -> None:
    client = TestClient(create_app(storage_backend="memory"))
    s_post = client.post(
        "/api/accounts/kavach-ev-powertrains/snapshots",
        json={"summary": "Q1 handoff snapshot", "ttlHours": 48},
    )
    assert s_post.status_code == 201
    assert s_post.json()["epistemic"] == "SNAPSHOT_POINT_IN_TIME"

    s_list = client.get("/api/accounts/kavach-ev-powertrains/snapshots")
    assert s_list.status_code == 200
    assert len(s_list.json()) == 1

    n_post = client.post(
        "/api/accounts/kavach-ev-powertrains/notes",
        json={"body": "@karthik check connector pinout with @support"},
    )
    assert n_post.status_code == 201
    n_data = n_post.json()
    assert n_data["epistemic"] == "INTERNAL_NOTE"
    assert n_data["mentions"] == ["karthik", "support"]

    n_list = client.get("/api/accounts/kavach-ev-powertrains/notes")
    assert n_list.status_code == 200
    assert len(n_list.json()) == 1


def test_warm_intros_and_readiness_coach_routes() -> None:
    client = TestClient(create_app(storage_backend="memory"))
    wi = client.get("/api/accounts/bajaj-precision-robotics/warm-intros")
    assert wi.status_code == 200
    assert "complianceNote" in wi.json()

    coach = client.get("/api/accounts/bajaj-precision-robotics/readiness-coach")
    assert coach.status_code == 200
    c_data = coach.json()
    assert c_data["epistemic"] == "AI_INFERENCE"
    assert c_data["status"] == "ready"
    assert any("fire" in o["topic"].lower() for o in c_data["objections"])


def test_territory_simulate_route() -> None:
    client = TestClient(create_app(storage_backend="memory"))
    r = client.post(
        "/api/territory/simulate",
        json={
            "reassignments": {"kavach-ev-powertrains": "Ananya"},
            "repAccountCeiling": 2,
            "repQuotaInrLakhs": 50.0,
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert data["reassignedCount"] == 1
    assert any(row["owner"] == "Ananya" for row in data["simulated"])


def test_decision_logs_and_calibration_routes() -> None:
    client = TestClient(create_app(storage_backend="memory"))
    d_post = client.post(
        "/api/signals/decisions",
        json={
            "accountId": "kavach-ev-powertrains",
            "outcome": "meeting_booked",
            "signalBucket": "Expansion",
            "note": "Demo scheduled",
        },
    )
    assert d_post.status_code == 201
    assert d_post.json()["outcome"] == "meeting_booked"

    d_list = client.get("/api/signals/decisions")
    assert d_list.status_code == 200
    assert len(d_list.json()) == 1

    cal = client.get("/api/signals/calibration")
    assert cal.status_code == 200
    assert cal.json()["totalDecisions"] == 1
    assert cal.json()["buckets"][0]["signalBucket"] == "Expansion"


def test_field_capture_route_parses_trade_show_note() -> None:
    client = TestClient(create_app(storage_backend="memory"))
    r = client.post(
        "/api/onboarding/field-capture",
        json={
            "captureId": "expo-01",
            "body": "Met Mechatronics lead rao@acme.in +91 98450 12345 GSTIN 29AABCB4821K1Z0 wants ORIN-NANO x 5 quote",
            "location": "Elecrama Hall 4",
        },
    )
    assert r.status_code == 201
    data = r.json()
    assert data["sourceSystem"] == "field_capture"
    assert data["messageKind"] == "rfq"
    assert data["gstins"] == ["29AABCB4821K1Z0"]
    assert data["emails"] == ["rao@acme.in"]
    assert data["bomItems"] == [{"part_number": "ORIN-NANO", "quantity": 5}]

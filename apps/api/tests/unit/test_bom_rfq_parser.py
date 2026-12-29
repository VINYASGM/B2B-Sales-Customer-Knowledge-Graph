"""TDD tests for FR-H2 informal/operational channel parser (BOM/RFQ, WhatsApp, email)."""
from __future__ import annotations

import pytest

from app.ingestion.bom_rfq import parse_channel_message
from app.ingestion.models import RawEpisode, thaw_json


def test_parse_bom_rfq_message_extracts_identifiers_parts_and_fire_flag() -> None:
    text = (
        "URGENT line down at Pune plant! Need replacement for 48V BLDC servo RMA.\n"
        "BOM items:\n"
        "SKU-BLDC-48V x 25\n"
        "DRV-PRO-200 x 10\n"
        "GSTIN: 27AABCB4821K1Z4\n"
        "Contact: ops@bajajprecision.in | +91 98765 43210\n"
    )
    ep = parse_channel_message(
        tenant_id="tenant-demo",
        channel="whatsapp_business",
        message_id="wa-msg-001",
        body=text,
        sender="procurement@bajajprecision.in",
    )
    assert isinstance(ep, RawEpisode)
    assert ep.tenant_id == "tenant-demo"
    assert ep.source_system == "whatsapp_business"
    assert ep.source_record_id == "wa-msg-001"
    payload = thaw_json(ep.raw_payload)
    assert payload["active_fire"] is True
    assert "27AABCB4821K1Z4" in payload["gstins"]
    assert "ops@bajajprecision.in" in payload["emails"]
    assert "+919876543210" in payload["phones"]
    assert {"part_number": "SKU-BLDC-48V", "quantity": 25} in payload["bom_items"]
    assert {"part_number": "DRV-PRO-200", "quantity": 10} in payload["bom_items"]

    # Deterministic content hash for identical input
    ep2 = parse_channel_message(
        tenant_id="tenant-demo",
        channel="whatsapp_business",
        message_id="wa-msg-001",
        body=text,
        sender="procurement@bajajprecision.in",
    )
    assert ep2.payload_hash == ep.payload_hash


def test_parse_channel_message_handles_routine_rfq_and_rejects_empty() -> None:
    ep = parse_channel_message(
        tenant_id="tenant-demo",
        channel="email_rfq",
        message_id="mail-002",
        body="Requesting quotation for CTRL-X1 x 5 units for Q2 pilot.",
    )
    payload = thaw_json(ep.raw_payload)
    assert payload["active_fire"] is False
    assert payload["bom_items"] == [{"part_number": "CTRL-X1", "quantity": 5}]
    assert payload["message_kind"] == "rfq"

    with pytest.raises(ValueError, match="body"):
        parse_channel_message(
            tenant_id="tenant-demo",
            channel="email_rfq",
            message_id="mail-empty",
            body="   ",
        )


def test_channel_message_endpoint_auth_validation_and_extraction() -> None:
    from fastapi.testclient import TestClient

    from app.core.auth import LocalOIDCDevStub
    from app.core.config import Settings
    from app.graph.postgres_repo import OIDCTokenVerifierAdapter
    from app.graph.seed import InMemoryGraphRepository
    from app.main import create_app

    settings = Settings(
        environment="development",
        airgapped_mode=True,
        oidc_issuer="https://localhost/.well-known/oidc-dev",
        oidc_audience="ckg-api",
        oidc_dev_stub_enabled=True,
        oidc_dev_stub_secret="test-secret-for-channel-message-only",
    )
    app = create_app(
        repo=InMemoryGraphRepository(seed=True),
        token_verifier=OIDCTokenVerifierAdapter(settings=settings),
        storage_backend="memory",
        require_auth=True,
    )
    stub = LocalOIDCDevStub(settings=settings)
    client = TestClient(app)

    payload = {
        "channel": "whatsapp_business",
        "messageId": "wa-http-101",
        "body": "URGENT line down! SKU-BLDC-48V x 8 GSTIN 27AABCB4821K1Z4 ops@acme.in +91 9876543210",
        "sender": "buyer@acme.in",
    }
    assert client.post("/api/onboarding/channel-message", json=payload).status_code == 401

    viewer_token = stub.issue_token(
        user_id="viewer-1",
        tenant_id="tenant-demo",
        roles=["viewer"],
        scopes=["ckg:read"],
    )
    assert (
        client.post(
            "/api/onboarding/channel-message",
            json=payload,
            headers={"Authorization": f"Bearer {viewer_token}"},
        ).status_code
        == 403
    )

    steward_token = stub.issue_token(
        user_id="steward-1",
        tenant_id="tenant-demo",
        roles=["steward"],
        scopes=["ckg:read", "ckg:write"],
    )
    empty = client.post(
        "/api/onboarding/channel-message",
        json={**payload, "body": "   "},
        headers={"Authorization": f"Bearer {steward_token}"},
    )
    assert empty.status_code == 422

    ok = client.post(
        "/api/onboarding/channel-message",
        json=payload,
        headers={"Authorization": f"Bearer {steward_token}"},
    )
    assert ok.status_code == 201
    data = ok.json()
    assert data["sourceSystem"] == "whatsapp_business"
    assert data["messageKind"] == "operational_fire"
    assert data["activeFire"] is True
    assert data["gstins"] == ["27AABCB4821K1Z4"]
    assert data["emails"] == ["ops@acme.in"]
    assert data["phones"] == ["+919876543210"]
    assert data["bomItems"] == [{"part_number": "SKU-BLDC-48V", "quantity": 8}]
    assert len(data["payloadHash"]) == 64

    repeat = client.post(
        "/api/onboarding/channel-message",
        json=payload,
        headers={"Authorization": f"Bearer {steward_token}"},
    )
    assert repeat.status_code == 201
    assert repeat.json()["payloadHash"] == data["payloadHash"]

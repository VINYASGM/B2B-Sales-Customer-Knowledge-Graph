"""Phase C3 RED tests: live connector cursor persistence, 429 backoff, air-gap replay, and staleness."""
from __future__ import annotations

import httpx
import pytest

from app.ingestion.connectors import (
    GemConnector,
    GstnConnector,
    HubSpotConnector,
    Probe42Connector,
    TallyPrimeConnector,
    ToflerConnector,
    ZendeskConnector,
    ZohoCrmConnector,
)
from app.workers.tasks import TASK_HANDLERS, TASK_NAMES


def test_live_connectors_handle_cursor_pagination_and_429_backoff() -> None:
    attempts = 0

    def _hs_handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        assert "crm/v3/objects/companies" in request.url.path
        if attempts == 1:
            return httpx.Response(429, headers={"Retry-After": "0"})
        if "after=cursor-2" in str(request.url):
            return httpx.Response(
                200,
                json={"results": [{"id": "hs-2", "properties": {"name": "Second Co"}}], "paging": {}},
            )
        return httpx.Response(
            200,
            json={
                "results": [{"id": "hs-1", "properties": {"name": "First Co"}}],
                "paging": {"next": {"after": "cursor-2"}},
            },
        )

    hs = HubSpotConnector(
        mode="live",
        airgapped_mode=False,
        allow_live_http=True,
        api_token="hs-test-token",
        transport=httpx.MockTransport(_hs_handler),
    )
    records = hs.fetch_raw_records()
    assert attempts == 3
    assert [r["hs_object_id"] for r in records] == ["hs-1", "hs-2"]
    assert hs.last_cursor == "cursor-2"


def test_tally_and_zoho_live_adapters_use_transport_and_block_airgapped() -> None:
    tally_blocked = TallyPrimeConnector(mode="live", airgapped_mode=True, allow_live_http=True)
    with pytest.raises(RuntimeError, match="AIRGAPPED_MODE"):
        tally_blocked.fetch_raw_records()

    def _tally_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"vouchers": [{"voucher_number": "TP-LIVE-1", "party_name": "Live Corp"}]},
        )

    tally_live = TallyPrimeConnector(
        mode="live",
        airgapped_mode=False,
        allow_live_http=True,
        endpoint_url="https://tally.internal.example/api/vouchers",
        transport=httpx.MockTransport(_tally_handler),
    )
    assert tally_live.fetch_raw_records()[0]["voucher_number"] == "TP-LIVE-1"

    def _zoho_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"data": [{"id": "zc-1", "Account_Name": "Zoho Live Co"}], "info": {"more_records": False}},
        )

    zoho_live = ZohoCrmConnector(
        mode="live",
        airgapped_mode=False,
        allow_live_http=True,
        api_token="zoho-test-token",
        transport=httpx.MockTransport(_zoho_handler),
    )
    assert zoho_live.fetch_raw_records()[0]["zoho_id"] == "zc-1"


@pytest.mark.asyncio
async def test_sync_connector_task_falls_back_to_replay_in_airgapped_and_persists_cursor() -> None:
    assert "sync_connector" in TASK_NAMES
    handler = TASK_HANDLERS[TASK_NAMES["sync_connector"]]
    saved_cursors: dict[tuple[str, str], str | None] = {}

    res = await handler(
        tenant_id="tenant-sync",
        source_system="hubspot",
        airgapped_mode=True,
        cursor_store=saved_cursors,
    )
    assert res["mode"] == "replay"
    assert res["accepted_count"] >= 1
    assert ("tenant-sync", "hubspot") in saved_cursors
    assert "is_stale" in res


def test_zendesk_live_adapter_pagination_backoff_and_airgap_guard() -> None:
    blocked = ZendeskConnector(mode="live", airgapped_mode=True, allow_live_http=True)
    with pytest.raises(RuntimeError, match="AIRGAPPED_MODE"):
        blocked.fetch_raw_records()

    attempts = 0

    def _zd_handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        assert "/api/v2/tickets.json" in request.url.path
        if attempts == 1:
            return httpx.Response(429, headers={"Retry-After": "0"})
        if "page%5Bafter%5D=zd-cursor-2" in str(request.url) or "page[after]=zd-cursor-2" in str(request.url):
            return httpx.Response(
                200,
                json={
                    "tickets": [
                        {
                            "id": 9102,
                            "subject": "Routine invoice question",
                            "priority": "normal",
                            "status": "open",
                            "updated_at": "2026-12-21T10:00:00Z",
                        }
                    ],
                    "meta": {"has_more": False},
                },
            )
        return httpx.Response(
            200,
            json={
                "tickets": [
                    {
                        "id": 9101,
                        "subject": "P1 motor controller failure",
                        "priority": "urgent",
                        "status": "open",
                        "updated_at": "2026-12-21T09:00:00Z",
                    }
                ],
                "meta": {"has_more": True, "after_cursor": "zd-cursor-2"},
            },
        )

    zd = ZendeskConnector(
        mode="live",
        airgapped_mode=False,
        allow_live_http=True,
        api_token="zd-test-token",
        endpoint_url="https://acme.zendesk.com/api/v2/tickets.json",
        transport=httpx.MockTransport(_zd_handler),
    )
    records = zd.fetch_raw_records()
    assert attempts == 3
    assert [r["ticket_id"] for r in records] == ["ZD-9101", "ZD-9102"]
    assert records[0]["active_fire"] is True
    assert records[0]["severity"] == "P1"
    assert records[1]["active_fire"] is False
    assert zd.last_cursor == "zd-cursor-2"


@pytest.mark.parametrize(
    ("cls", "endpoint", "payload_key", "item", "id_key", "expected_id"),
    [
        (
            Probe42Connector,
            "https://probe42.example/companies",
            "companies",
            {"cin": "U29299PN2015PTC156789", "legal_name": "Probe Co"},
            "cin",
            "U29299PN2015PTC156789",
        ),
        (
            ToflerConnector,
            "https://tofler.example/companies",
            "companies",
            {"cin": "U72200KA2018PTC112233", "legal_name": "Tofler Co"},
            "cin",
            "U72200KA2018PTC112233",
        ),
        (
            GstnConnector,
            "https://gstn.example/taxpayers",
            "taxpayers",
            {"gstin": "29AABCB4821K1ZM", "legal_name": "GSTN Co"},
            "gstin",
            "29AABCB4821K1ZM",
        ),
        (
            GemConnector,
            "https://gem.example/tenders",
            "tenders",
            {"tender_id": "GEM/2026/B/9990001", "buyer_org": "GeM Co"},
            "tender_id",
            "GEM/2026/B/9990001",
        ),
    ],
)
def test_indian_statutory_and_gem_live_adapters(
    cls: type[Probe42Connector | ToflerConnector | GstnConnector | GemConnector],
    endpoint: str,
    payload_key: str,
    item: dict[str, str],
    id_key: str,
    expected_id: str,
) -> None:
    blocked = cls(mode="live", airgapped_mode=True, allow_live_http=True)
    with pytest.raises(RuntimeError, match="AIRGAPPED_MODE"):
        blocked.fetch_raw_records()

    unconfigured = cls(mode="live", airgapped_mode=False, allow_live_http=True)
    with pytest.raises(NotImplementedError):
        unconfigured.fetch_raw_records()

    attempts = 0

    def _handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        assert request.headers.get("Authorization") == "Bearer test-token"
        if attempts == 1:
            return httpx.Response(429, headers={"Retry-After": "0"})
        return httpx.Response(
            200,
            json={payload_key: [item], "next_cursor": f"{payload_key}-cur-2"},
        )

    connector = cls(
        mode="live",
        airgapped_mode=False,
        allow_live_http=True,
        api_token="test-token",
        endpoint_url=endpoint,
        transport=httpx.MockTransport(_handler),
    )
    records = connector.fetch_raw_records()
    assert attempts == 2
    assert len(records) == 1
    assert records[0][id_key] == expected_id
    assert connector.last_cursor == f"{payload_key}-cur-2"

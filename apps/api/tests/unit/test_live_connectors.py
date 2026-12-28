"""Phase C3 RED tests: live connector cursor persistence, 429 backoff, air-gap replay, and staleness."""
from __future__ import annotations

import httpx
import pytest
from app.ingestion.connectors import HubSpotConnector, TallyPrimeConnector, ZohoCrmConnector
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

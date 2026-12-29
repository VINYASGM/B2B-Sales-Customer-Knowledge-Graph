"""Air-gap-safe replay and live HTTP connector adapters for Indian B2B sources."""
from __future__ import annotations

import os
import time
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

import httpx

from app.ingestion.base import BaseConnector
from app.ingestion.models import ConnectorMode

_RETRYABLE_STATUS = frozenset({429, 502, 503, 504})


class _LiveHttpMixin:
    """Shared cursor pagination + Retry-After backoff helper for live connector sync."""

    def _init_live_http(
        self,
        *,
        api_token: str | None = None,
        endpoint_url: str | None = None,
        transport: httpx.BaseTransport | None = None,
        max_retries: int = 2,
        timeout_seconds: float = 15.0,
    ) -> None:
        self.api_token = api_token
        self.endpoint_url = endpoint_url
        self._transport = transport
        self.max_retries = max_retries
        self.timeout_seconds = timeout_seconds
        self.last_cursor: str | None = None

    def _get_json_with_backoff(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        params: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        with httpx.Client(timeout=self.timeout_seconds, transport=self._transport) as client:
            for attempt in range(self.max_retries + 1):
                resp = client.get(url, headers=headers, params=params)
                if resp.status_code in _RETRYABLE_STATUS and attempt < self.max_retries:
                    retry_after_raw = resp.headers.get("Retry-After", "0")
                    try:
                        delay = min(float(retry_after_raw), 2.0)
                    except ValueError:
                        delay = 0.0
                    if delay > 0:
                        time.sleep(delay)
                    continue
                resp.raise_for_status()
                data = resp.json()
                if not isinstance(data, dict):
                    raise TypeError(f"Expected JSON object from {url}")
                return data
        raise RuntimeError(f"Exhausted retries for {url}")


class _CursorLiveConnector(_LiveHttpMixin, BaseConnector):
    """Reusable live HTTP adapter for bearer-authenticated cursor-paginated endpoints."""

    token_env_var: str = ""
    endpoint_env_var: str = ""
    default_endpoint_hint: str = ""
    payload_keys: tuple[str, ...] = ("results", "data")

    def __init__(
        self,
        *,
        mode: ConnectorMode = "replay",
        airgapped_mode: bool | None = None,
        allow_live_http: bool = False,
        stale_after_hours: float | None = None,
        fixture_path: str | Path | None = None,
        api_token: str | None = None,
        endpoint_url: str | None = None,
        transport: httpx.BaseTransport | None = None,
        max_retries: int = 2,
    ) -> None:
        super().__init__(
            mode=mode,
            airgapped_mode=airgapped_mode,
            allow_live_http=allow_live_http,
            stale_after_hours=stale_after_hours,
            fixture_path=fixture_path,
        )
        self._init_live_http(
            api_token=api_token or (os.getenv(self.token_env_var) if self.token_env_var else None),
            endpoint_url=endpoint_url
            or (os.getenv(self.endpoint_env_var) if self.endpoint_env_var else None),
            transport=transport,
            max_retries=max_retries,
        )

    def live_endpoint_hint(self) -> str:
        return self.endpoint_url or self.default_endpoint_hint

    def _fetch_live(self, *, since: datetime | None = None) -> list[dict[str, Any]]:
        if not self.endpoint_url and self._transport is None:
            raise NotImplementedError(
                f"Live HTTP transport for connector '{self.source_system}' is not configured. "
                f"Set {self.endpoint_env_var} or pass endpoint_url before disabling replay mode."
            )
        url = self.live_endpoint_hint()
        headers = {"Authorization": f"Bearer {self.api_token}"} if self.api_token else None
        params = {"since": since.isoformat()} if since is not None else None
        data = self._get_json_with_backoff(url, headers=headers, params=params)
        items: Any = []
        for key in self.payload_keys:
            if isinstance(data.get(key), list):
                items = data[key]
                break
        next_cursor = data.get("next_cursor")
        self.last_cursor = None if next_cursor is None else str(next_cursor)
        return [dict(item) for item in items if isinstance(item, dict)]


class TallyPrimeConnector(_LiveHttpMixin, BaseConnector):
    """Tally Prime ERP / GST invoice connector (replay + live HTTP export adapter)."""

    source_system = "tally_prime"
    default_stale_after_hours = 24.0
    id_field_candidates = ("voucher_number", "invoice_no", "id")

    def __init__(
        self,
        *,
        mode: ConnectorMode = "replay",
        airgapped_mode: bool | None = None,
        allow_live_http: bool = False,
        stale_after_hours: float | None = None,
        fixture_path: str | Path | None = None,
        api_token: str | None = None,
        endpoint_url: str | None = None,
        transport: httpx.BaseTransport | None = None,
        max_retries: int = 2,
    ) -> None:
        super().__init__(
            mode=mode,
            airgapped_mode=airgapped_mode,
            allow_live_http=allow_live_http,
            stale_after_hours=stale_after_hours,
            fixture_path=fixture_path,
        )
        self._init_live_http(
            api_token=api_token or os.getenv("TALLY_API_TOKEN"),
            endpoint_url=endpoint_url or os.getenv("TALLY_ENDPOINT_URL"),
            transport=transport,
            max_retries=max_retries,
        )

    def live_endpoint_hint(self) -> str:
        return self.endpoint_url or "https://tally.internal.invalid/api/vouchers"

    def _fetch_live(self, *, since: datetime | None = None) -> list[dict[str, Any]]:
        if not self.endpoint_url and self._transport is None:
            raise NotImplementedError(
                f"Live HTTP transport for connector '{self.source_system}' is not configured. "
                "Set TALLY_ENDPOINT_URL or pass endpoint_url before disabling replay mode."
            )
        url = self.live_endpoint_hint()
        headers = {"Authorization": f"Bearer {self.api_token}"} if self.api_token else None
        params = {"since": since.isoformat()} if since is not None else None
        data = self._get_json_with_backoff(url, headers=headers, params=params)
        vouchers = data.get("vouchers") or data.get("results") or []
        self.last_cursor = data.get("next_cursor")
        return [dict(v) for v in vouchers if isinstance(v, dict)]

    def replay_records(self) -> Sequence[dict[str, Any]]:
        return (
            {
                "voucher_number": "TP-2026-001",
                "party_name": "Bajaj Precision Robotics Pvt. Ltd.",
                "gstin": "27AABCB4821K1ZQ",
                "pan": "AABCB4821K",
                "city": "Pune",
                "payment_terms": "Net 60",
                "amount_inr": 485000,
                "email": "accounts@bajajprecision.in",
                "phone": "+91 20 6612 3456",
                "updated_at": "2026-12-10T10:00:00Z",
            },
            {
                "voucher_number": "TP-2026-002",
                "party_name": "Bajaj Precision Robotics Pvt Ltd",
                "gstin": "29AABCB4821K1ZM",
                "pan": "AABCB4821K",
                "city": "Bengaluru",
                "payment_terms": "Net 60",
                "amount_inr": 310000,
                "email": "ap.blr@bajajprecision.in",
                "phone": "09845012345",
                "updated_at": "2026-12-12T12:30:00Z",
            },
            {
                "voucher_number": "TP-LEGACY-003",
                "party_name": "Deccan Precision Tools Private Limited",
                "gstin": "28AADCA7192M1Z5",
                "pan": "AADCA7192M",
                "city": "Hyderabad",
                "payment_terms": "Net 45",
                "amount_inr": 195000,
                "email": "billing@deccantools.in",
                "updated_at": "2026-11-28T09:15:00Z",
            },
        )


class HubSpotConnector(_LiveHttpMixin, BaseConnector):
    """HubSpot CRM connector (replay + live v3 companies cursor pagination)."""

    source_system = "hubspot"
    default_stale_after_hours = 6.0
    id_field_candidates = ("hs_object_id", "deal_id", "id")

    def __init__(
        self,
        *,
        mode: ConnectorMode = "replay",
        airgapped_mode: bool | None = None,
        allow_live_http: bool = False,
        stale_after_hours: float | None = None,
        fixture_path: str | Path | None = None,
        api_token: str | None = None,
        endpoint_url: str | None = None,
        transport: httpx.BaseTransport | None = None,
        max_retries: int = 2,
    ) -> None:
        super().__init__(
            mode=mode,
            airgapped_mode=airgapped_mode,
            allow_live_http=allow_live_http,
            stale_after_hours=stale_after_hours,
            fixture_path=fixture_path,
        )
        self._init_live_http(
            api_token=api_token or os.getenv("HUBSPOT_API_TOKEN"),
            endpoint_url=endpoint_url or "https://api.hubapi.com/crm/v3/objects/companies",
            transport=transport,
            max_retries=max_retries,
        )

    def live_endpoint_hint(self) -> str:
        return self.endpoint_url or "https://api.hubapi.com/crm/v3/objects/companies"

    def _fetch_live(self, *, since: datetime | None = None) -> list[dict[str, Any]]:
        if not self.api_token and self._transport is None:
            raise NotImplementedError(
                f"Live HTTP transport for connector '{self.source_system}' is not configured. "
                "Set HUBSPOT_API_TOKEN before disabling replay mode."
            )
        url = self.live_endpoint_hint()
        headers = {"Authorization": f"Bearer {self.api_token}"} if self.api_token else None
        records: list[dict[str, Any]] = []
        cursor: str | None = None
        for _ in range(100):
            params: dict[str, str] = {"limit": "100"}
            if cursor:
                params["after"] = cursor
            if since is not None:
                params["updatedAfter"] = since.isoformat()
            data = self._get_json_with_backoff(url, headers=headers, params=params)
            for item in data.get("results") or []:
                if not isinstance(item, dict):
                    continue
                raw_props = item.get("properties")
                props: dict[str, Any] = dict(raw_props) if isinstance(raw_props, dict) else {}
                records.append({"hs_object_id": str(item.get("id", "")), **props})
            next_cursor = ((data.get("paging") or {}).get("next") or {}).get("after")
            if not next_cursor:
                break
            cursor = str(next_cursor)
            self.last_cursor = cursor
        return records

    def replay_records(self) -> Sequence[dict[str, Any]]:
        return (
            {
                "hs_object_id": "hs-comp-101",
                "company_name": "Bajaj Precision Robotics P. Ltd.",
                "domain": "bajajprecision.in",
                "city": "Pune",
                "payment_terms": "Net 45",
                "owner": "Rohan",
                "email": "procurement@bajajprecision.in",
                "phone": "9822011223",
                "updated_at": "2026-12-14T08:00:00Z",
            },
            {
                "hs_object_id": "hs-comp-102",
                "company_name": "Vardhman Industrial Drives",
                "domain": "gmail.com",
                "city": "Ludhiana",
                "owner": "Ananya",
                "email": "sales.india@gmail.com",
                "updated_at": "2026-12-15T11:00:00Z",
            },
        )


class ZohoCrmConnector(_LiveHttpMixin, BaseConnector):
    """Zoho CRM connector (replay + live Accounts API adapter)."""

    source_system = "zoho_crm"
    default_stale_after_hours = 6.0
    id_field_candidates = ("zoho_id", "account_id", "id")

    def __init__(
        self,
        *,
        mode: ConnectorMode = "replay",
        airgapped_mode: bool | None = None,
        allow_live_http: bool = False,
        stale_after_hours: float | None = None,
        fixture_path: str | Path | None = None,
        api_token: str | None = None,
        endpoint_url: str | None = None,
        transport: httpx.BaseTransport | None = None,
        max_retries: int = 2,
    ) -> None:
        super().__init__(
            mode=mode,
            airgapped_mode=airgapped_mode,
            allow_live_http=allow_live_http,
            stale_after_hours=stale_after_hours,
            fixture_path=fixture_path,
        )
        self._init_live_http(
            api_token=api_token or os.getenv("ZOHO_API_TOKEN"),
            endpoint_url=endpoint_url or "https://www.zohoapis.in/crm/v6/Accounts",
            transport=transport,
            max_retries=max_retries,
        )

    def live_endpoint_hint(self) -> str:
        return self.endpoint_url or "https://www.zohoapis.in/crm/v6/Accounts"

    def _fetch_live(self, *, since: datetime | None = None) -> list[dict[str, Any]]:
        if not self.api_token and self._transport is None:
            raise NotImplementedError(
                f"Live HTTP transport for connector '{self.source_system}' is not configured. "
                "Set ZOHO_API_TOKEN before disabling replay mode."
            )
        url = self.live_endpoint_hint()
        headers = {"Authorization": f"Zoho-oauthtoken {self.api_token}"} if self.api_token else None
        records: list[dict[str, Any]] = []
        page = 1
        for _ in range(100):
            params: dict[str, str] = {"page": str(page)}
            if since is not None:
                params["If-Modified-Since"] = since.isoformat()
            data = self._get_json_with_backoff(url, headers=headers, params=params)
            for item in data.get("data") or []:
                if not isinstance(item, dict):
                    continue
                records.append({"zoho_id": str(item.get("id", "")), **item})
            info = data.get("info") or {}
            if not info.get("more_records"):
                self.last_cursor = str(page)
                break
            page += 1
            self.last_cursor = str(page)
        return records

    def replay_records(self) -> Sequence[dict[str, Any]]:
        return (
            {
                "zoho_id": "zcrm-201",
                "account_name": "Vardhman Drives & Controls LLP",
                "domain": "vardhmandrives.co.in",
                "city": "Ludhiana",
                "owner": "Ananya",
                "email": "sales.india@gmail.com",
                "updated_at": "2026-12-16T09:45:00Z",
            },
        )


class ZendeskConnector(_LiveHttpMixin, BaseConnector):
    """Zendesk helpdesk connector surfacing active operational fire signals (replay + live)."""

    source_system = "zendesk"
    default_stale_after_hours = 1.0
    id_field_candidates = ("ticket_id", "id")

    def __init__(
        self,
        *,
        mode: ConnectorMode = "replay",
        airgapped_mode: bool | None = None,
        allow_live_http: bool = False,
        stale_after_hours: float | None = None,
        fixture_path: str | Path | None = None,
        api_token: str | None = None,
        endpoint_url: str | None = None,
        transport: httpx.BaseTransport | None = None,
        max_retries: int = 2,
    ) -> None:
        super().__init__(
            mode=mode,
            airgapped_mode=airgapped_mode,
            allow_live_http=allow_live_http,
            stale_after_hours=stale_after_hours,
            fixture_path=fixture_path,
        )
        self._init_live_http(
            api_token=api_token or os.getenv("ZENDESK_API_TOKEN"),
            endpoint_url=endpoint_url or os.getenv("ZENDESK_ENDPOINT_URL"),
            transport=transport,
            max_retries=max_retries,
        )

    def live_endpoint_hint(self) -> str:
        return self.endpoint_url or "https://zendesk.internal.invalid/api/v2/tickets.json"

    def _fetch_live(self, *, since: datetime | None = None) -> list[dict[str, Any]]:
        if not self.endpoint_url and self._transport is None:
            raise NotImplementedError(
                f"Live HTTP transport for connector '{self.source_system}' is not configured. "
                "Set ZENDESK_ENDPOINT_URL or pass endpoint_url before disabling replay mode."
            )
        url = self.live_endpoint_hint()
        headers = {"Authorization": f"Bearer {self.api_token}"} if self.api_token else None
        results: list[dict[str, Any]] = []
        cursor: str | None = None
        for _ in range(50):
            params: dict[str, str] = {}
            if cursor:
                params["page[after]"] = cursor
            elif since is not None:
                params["since"] = since.isoformat()
            data = self._get_json_with_backoff(url, headers=headers, params=params or None)
            tickets = data.get("tickets") or []
            for ticket in tickets:
                if not isinstance(ticket, dict):
                    continue
                priority = str(ticket.get("priority") or "").lower()
                ticket_status = str(ticket.get("status") or "").lower()
                is_open = ticket_status not in {"solved", "closed"}
                is_urgent = priority in {"urgent", "p1"}
                raw_id = ticket.get("id")
                results.append(
                    {
                        **ticket,
                        "ticket_id": f"ZD-{raw_id}" if raw_id is not None else ticket.get("ticket_id"),
                        "severity": "P1" if is_urgent else str(ticket.get("severity") or priority or "normal"),
                        "active_fire": bool(ticket.get("active_fire", is_open and is_urgent)),
                    }
                )
            meta = data.get("meta") if isinstance(data.get("meta"), dict) else {}
            next_cursor = meta.get("after_cursor") if isinstance(meta, dict) else None
            if next_cursor:
                self.last_cursor = str(next_cursor)
            if not (isinstance(meta, dict) and meta.get("has_more") and next_cursor):
                break
            cursor = str(next_cursor)
        return results

    def replay_records(self) -> Sequence[dict[str, Any]]:
        return (
            {
                "ticket_id": "ZD-9042",
                "organization_name": "Bajaj Precision Robotics Pvt. Ltd.",
                "domain": "bajajprecision.in",
                "subject": "Urgent servo drive RMA dispute on Pune Line 3",
                "severity": "P1",
                "status": "open",
                "active_fire": True,
                "email": "maintenance@bajajprecision.in",
                "updated_at": "2026-12-20T14:20:00Z",
            },
        )


class Probe42Connector(_CursorLiveConnector):
    """Probe42 MCA/CIN/DIN statutory registry connector (replay + live HTTP)."""

    source_system = "probe42"
    default_stale_after_hours = 168.0
    id_field_candidates = ("cin", "id")
    token_env_var = "PROBE42_API_TOKEN"
    endpoint_env_var = "PROBE42_ENDPOINT_URL"
    default_endpoint_hint = "https://api.probe42.in/probe_pro_sandbox/companies"
    payload_keys = ("companies", "results", "data")

    def replay_records(self) -> Sequence[dict[str, Any]]:
        return (
            {
                "cin": "U29299PN2015PTC156789",
                "legal_name": "Bajaj Precision Robotics Private Limited",
                "pan": "AABCB4821K",
                "status": "Active",
                "paid_up_capital_inr": 25000000,
                "registered_state": "Maharashtra",
                "updated_at": "2026-12-01T00:00:00Z",
            },
        )


class ToflerConnector(_CursorLiveConnector):
    """Tofler MCA statutory registry connector (replay + live HTTP)."""

    source_system = "tofler"
    default_stale_after_hours = 168.0
    id_field_candidates = ("cin", "id")
    token_env_var = "TOFLER_API_TOKEN"
    endpoint_env_var = "TOFLER_ENDPOINT_URL"
    default_endpoint_hint = "https://api.tofler.in/v1/companies"
    payload_keys = ("companies", "results", "data")

    def replay_records(self) -> Sequence[dict[str, Any]]:
        return (
            {
                "cin": "U29299PN2015PTC156789",
                "legal_name": "BAJAJ PRECISION ROBOTICS PRIVATE LIMITED",
                "pan": "AABCB4821K",
                "company_status": "Active",
                "director_count": 3,
                "updated_at": "2026-12-05T00:00:00Z",
            },
        )


class GstnConnector(_CursorLiveConnector):
    """GSTN tax-unit status connector (replay + live HTTP)."""

    source_system = "gstn"
    default_stale_after_hours = 72.0
    id_field_candidates = ("gstin", "id")
    token_env_var = "GSTN_API_TOKEN"
    endpoint_env_var = "GSTN_ENDPOINT_URL"
    default_endpoint_hint = "https://gstn.internal.invalid/v1/taxpayers"
    payload_keys = ("taxpayers", "results", "data")

    def replay_records(self) -> Sequence[dict[str, Any]]:
        return (
            {
                "gstin": "27AABCB4821K1ZQ",
                "legal_name": "Bajaj Precision Robotics Private Limited",
                "trade_name": "Bajaj Precision Robotics",
                "status": "Active",
                "state_code": "27",
                "updated_at": "2026-12-18T06:00:00Z",
            },
            {
                "gstin": "29AABCB4821K1ZM",
                "legal_name": "Bajaj Precision Robotics Private Limited",
                "trade_name": "Bajaj Precision Robotics BLR",
                "status": "Active",
                "state_code": "29",
                "updated_at": "2026-12-18T06:00:00Z",
            },
        )


class GemConnector(_CursorLiveConnector):
    """Government e-Marketplace (GeM) public procurement tender connector (replay + live HTTP)."""

    source_system = "gem"
    default_stale_after_hours = 4.0
    id_field_candidates = ("tender_id", "bid_number", "id")
    token_env_var = "GEM_API_TOKEN"
    endpoint_env_var = "GEM_ENDPOINT_URL"
    default_endpoint_hint = "https://gem.internal.invalid/api/v1/tenders"
    payload_keys = ("tenders", "bids", "results", "data")

    def replay_records(self) -> Sequence[dict[str, Any]]:
        return (
            {
                "tender_id": "GEM/2026/B/8841203",
                "buyer_org": "Bajaj Precision Robotics Pvt Ltd",
                "category": "Industrial Servo Actuators & Motion Controllers",
                "estimated_value_inr": 6200000,
                "closing_date": "2027-01-18",
                "updated_at": "2026-12-22T04:00:00Z",
            },
        )


class CursorStore(Protocol):
    """Protocol for tenant-scoped incremental connector sync cursors."""

    def get_cursor(self, tenant_id: str, source_system: str) -> str | None: ...

    def save_cursor(
        self,
        tenant_id: str,
        source_system: str,
        cursor_value: str | None,
        *,
        record_count: int = 0,
        error: str | None = None,
    ) -> None: ...


class PostgresCursorStore:
    """PostgreSQL 17 RLS-scoped cursor store backed by connector_sync_cursors (migration 0006)."""

    def __init__(self, *, engine: Any | None = None, database_url: str | None = None) -> None:
        if engine is not None:
            self._engine = engine
        else:
            from sqlalchemy import create_engine

            from app.core.config import get_settings

            self._engine = create_engine(
                database_url or get_settings().database_url,
                pool_pre_ping=True,
            )

    @staticmethod
    def _bind_tenant(conn: Any, tenant_id: str) -> None:
        from sqlalchemy import text

        conn.execute(
            text("SELECT set_config('app.current_tenant_id', :tenant_id, true)"),
            {"tenant_id": tenant_id},
        )

    def get_cursor(self, tenant_id: str, source_system: str) -> str | None:
        from sqlalchemy import text

        with self._engine.begin() as conn:
            self._bind_tenant(conn, tenant_id)
            row = conn.execute(
                text(
                    """
                    SELECT cursor_value FROM connector_sync_cursors
                    WHERE tenant_id = :tenant_id AND source_system = :source_system
                    """
                ),
                {"tenant_id": tenant_id, "source_system": source_system},
            ).fetchone()
        if row is None or row[0] is None:
            return None
        return str(row[0])

    def save_cursor(
        self,
        tenant_id: str,
        source_system: str,
        cursor_value: str | None,
        *,
        record_count: int = 0,
        error: str | None = None,
    ) -> None:
        from sqlalchemy import text

        with self._engine.begin() as conn:
            self._bind_tenant(conn, tenant_id)
            conn.execute(
                text(
                    """
                    INSERT INTO connector_sync_cursors (
                        tenant_id, source_system, cursor_value, last_synced_at,
                        last_record_count, last_error, updated_at
                    )
                    VALUES (
                        :tenant_id, :source_system, :cursor_value, :synced_at,
                        :record_count, :error, :synced_at
                    )
                    ON CONFLICT (tenant_id, source_system) DO UPDATE SET
                        cursor_value = EXCLUDED.cursor_value,
                        last_synced_at = EXCLUDED.last_synced_at,
                        last_record_count = EXCLUDED.last_record_count,
                        last_error = EXCLUDED.last_error,
                        updated_at = EXCLUDED.updated_at
                    """
                ),
                {
                    "tenant_id": tenant_id,
                    "source_system": source_system,
                    "cursor_value": cursor_value,
                    "synced_at": datetime.now(UTC),
                    "record_count": record_count,
                    "error": error,
                },
            )

    def list_cursors(self, tenant_id: str) -> dict[str, dict[str, Any]]:
        from sqlalchemy import text

        with self._engine.begin() as conn:
            self._bind_tenant(conn, tenant_id)
            rows = conn.execute(
                text(
                    """
                    SELECT source_system, cursor_value, last_synced_at, last_record_count, last_error
                    FROM connector_sync_cursors
                    WHERE tenant_id = :tenant_id
                    """
                ),
                {"tenant_id": tenant_id},
            ).fetchall()
        return {
            str(r[0]): {
                "cursor_value": str(r[1]) if r[1] is not None else None,
                "last_synced_at": r[2],
                "last_record_count": int(r[3] or 0),
                "last_error": str(r[4]) if r[4] is not None else None,
            }
            for r in rows
        }


def build_default_replay_connectors() -> dict[str, BaseConnector]:
    """Instantiate all default air-gap-safe replay connectors."""
    connectors: tuple[BaseConnector, ...] = (
        TallyPrimeConnector(),
        HubSpotConnector(),
        ZohoCrmConnector(),
        ZendeskConnector(),
        Probe42Connector(),
        ToflerConnector(),
        GstnConnector(),
        GemConnector(),
    )
    return {c.source_system: c for c in connectors}

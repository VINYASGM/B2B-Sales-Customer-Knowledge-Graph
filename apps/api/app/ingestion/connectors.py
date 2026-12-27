"""Air-gap-safe replay-mode connector adapters for Indian B2B internal & public sources."""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from app.ingestion.base import BaseConnector


class TallyPrimeConnector(BaseConnector):
    """Tally Prime ERP / GST invoice replay connector (includes legacy state code export sample)."""

    source_system = "tally_prime"
    default_stale_after_hours = 24.0
    id_field_candidates = ("voucher_number", "invoice_no", "id")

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


class HubSpotConnector(BaseConnector):
    """HubSpot CRM replay connector."""

    source_system = "hubspot"
    default_stale_after_hours = 6.0
    id_field_candidates = ("hs_object_id", "deal_id", "id")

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


class ZohoCrmConnector(BaseConnector):
    """Zoho CRM replay connector."""

    source_system = "zoho_crm"
    default_stale_after_hours = 6.0
    id_field_candidates = ("zoho_id", "account_id", "id")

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


class ZendeskConnector(BaseConnector):
    """Zendesk helpdesk replay connector surfacing active operational fire signals."""

    source_system = "zendesk"
    default_stale_after_hours = 1.0
    id_field_candidates = ("ticket_id", "id")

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


class Probe42Connector(BaseConnector):
    """Probe42 MCA/CIN/DIN statutory registry replay connector."""

    source_system = "probe42"
    default_stale_after_hours = 168.0
    id_field_candidates = ("cin", "id")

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


class ToflerConnector(BaseConnector):
    """Tofler MCA statutory registry replay connector."""

    source_system = "tofler"
    default_stale_after_hours = 168.0
    id_field_candidates = ("cin", "id")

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


class GstnConnector(BaseConnector):
    """GSTN tax-unit status replay connector."""

    source_system = "gstn"
    default_stale_after_hours = 72.0
    id_field_candidates = ("gstin", "id")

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


class GemConnector(BaseConnector):
    """Government e-Marketplace (GeM) public procurement tender replay connector."""

    source_system = "gem"
    default_stale_after_hours = 4.0
    id_field_candidates = ("tender_id", "bid_number", "id")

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

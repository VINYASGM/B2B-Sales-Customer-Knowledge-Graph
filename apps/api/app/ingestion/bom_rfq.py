"""FR-H2: Deterministic informal/operational channel parser (BOM/RFQ, WhatsApp Business, email)."""

from __future__ import annotations

import re
from typing import Any, Literal

from app.ingestion.models import RawEpisode

ChannelKind = Literal[
    "whatsapp_business",
    "email_rfq",
    "bom_document",
    "helpdesk_note",
    "field_capture",
]

_GSTIN_RE = re.compile(r"\b\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_IN_RE = re.compile(r"(?:\+91[\s-]?)?([6-9]\d{4}[\s-]?\d{5})\b")
_BOM_ITEM_RE = re.compile(r"\b([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+)\s*[x×:]\s*(\d{1,6})\b")
_FIRE_KEYWORDS = (
    "line down",
    "line-down",
    "rma",
    "urgent",
    "p1",
    "outage",
    "thermal fault",
    "escalation",
    "warranty claim",
)
_RFQ_KEYWORDS = ("rfq", "quotation", "quote", "pricing", "bom", "unit", "pilot")


def parse_channel_message(
    *,
    tenant_id: str,
    channel: ChannelKind,
    message_id: str,
    body: str,
    sender: str | None = None,
    received_at: str | None = None,
) -> RawEpisode:
    """Extract deterministic entities, BOM line items, and active-fire signals into a RawEpisode."""
    if not tenant_id.strip():
        raise ValueError("tenant_id must be non-empty.")
    if not message_id.strip():
        raise ValueError("message_id must be non-empty.")
    cleaned = body.strip()
    if not cleaned:
        raise ValueError("body must be non-empty.")

    lowered = cleaned.lower()
    gstins = sorted(set(_GSTIN_RE.findall(cleaned.upper())))
    emails = sorted({e.lower() for e in _EMAIL_RE.findall(cleaned)})
    phones = sorted({f"+91{re.sub(r'[\s-]', '', m)}" for m in _PHONE_IN_RE.findall(cleaned)})

    bom_items: list[dict[str, Any]] = []
    seen_pairs: set[tuple[str, int]] = set()
    for part_no, qty_raw in _BOM_ITEM_RE.findall(cleaned):
        qty = int(qty_raw)
        key = (part_no, qty)
        if key not in seen_pairs:
            seen_pairs.add(key)
            bom_items.append({"part_number": part_no, "quantity": qty})

    active_fire = any(kw in lowered for kw in _FIRE_KEYWORDS)
    if active_fire:
        message_kind = "operational_fire"
    elif bom_items or any(kw in lowered for kw in _RFQ_KEYWORDS):
        message_kind = "rfq"
    else:
        message_kind = "general"

    payload: dict[str, Any] = {
        "channel": channel,
        "message_id": message_id.strip(),
        "message_kind": message_kind,
        "body": cleaned,
        "sender": sender.strip().lower() if sender and sender.strip() else None,
        "received_at": received_at,
        "active_fire": active_fire,
        "gstins": gstins,
        "emails": emails,
        "phones": phones,
        "bom_items": bom_items,
    }
    return RawEpisode.create(
        tenant_id=tenant_id.strip(),
        source_system=channel,
        source_record_id=message_id.strip(),
        raw_payload=payload,
        connector_metadata={"parser": "bom_rfq_v1", "message_kind": message_kind},
    )

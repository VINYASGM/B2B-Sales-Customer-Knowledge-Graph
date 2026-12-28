"""Unified global suppression list, hashed erasure tombstones, and <2% pre-send hard-bounce gate."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

IdentifierType = Literal["email", "phone", "pan", "external_id"]
SuppressionChannel = Literal["all", "email", "whatsapp", "phone", "linkedin", "lead_discovery"]

MAX_HARD_BOUNCE_RATE = 0.02  # Strictly < 2% (TRD.md §6)


def normalize_identifier(identifier: str, identifier_type: IdentifierType) -> str:
    raw = identifier.strip()
    if identifier_type == "email":
        return raw.lower()
    if identifier_type == "phone":
        digits = re.sub(r"\D", "", raw)
        if len(digits) == 10:
            return f"+91{digits}"
        if digits.startswith("91") and len(digits) == 12:
            return f"+{digits}"
        return f"+{digits}" if digits else raw
    if identifier_type == "pan":
        return raw.upper()
    return raw


def hash_identifier(identifier: str, identifier_type: IdentifierType) -> str:
    """Return deterministic SHA-256 hash of normalized identifier for tombstones & suppression."""
    normalized = normalize_identifier(identifier, identifier_type)
    return hashlib.sha256(f"{identifier_type}:{normalized}".encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class SuppressionEntry:
    suppression_id: str
    tenant_id: str
    identifier_hash: str
    channel: SuppressionChannel
    source: str
    suppressed_at: datetime


@dataclass(frozen=True, slots=True)
class ErasureTombstone:
    tombstone_id: str
    tenant_id: str
    identifier_hash: str
    identifier_type: IdentifierType
    reason: str
    erased_at: datetime


@dataclass(frozen=True, slots=True)
class BounceGateResult:
    allowed: bool
    eligible_recipients: tuple[str, ...]
    suppressed_recipients: tuple[str, ...]
    predicted_bounce_rate: float
    reason: str


@dataclass
class UnifiedSuppressionStore:
    """Single globally synchronized opt-out & tombstone registry across all outreach channels."""

    suppressions: dict[tuple[str, str, SuppressionChannel], SuppressionEntry] = field(
        default_factory=dict
    )
    tombstones: dict[tuple[str, str, IdentifierType], ErasureTombstone] = field(
        default_factory=dict
    )

    def suppress(
        self,
        *,
        tenant_id: str,
        identifier: str,
        identifier_type: IdentifierType,
        channel: SuppressionChannel = "all",
        source: str = "user_opt_out",
    ) -> SuppressionEntry:
        id_hash = hash_identifier(identifier, identifier_type)
        entry = SuppressionEntry(
            suppression_id=str(uuid4()),
            tenant_id=tenant_id,
            identifier_hash=id_hash,
            channel=channel,
            source=source,
            suppressed_at=datetime.now(timezone.utc),
        )
        self.suppressions[(tenant_id, id_hash, channel)] = entry
        return entry

    def add_tombstone(
        self,
        *,
        tenant_id: str,
        identifier: str,
        identifier_type: IdentifierType,
        reason: str = "dpdp_erasure",
    ) -> ErasureTombstone:
        """Persist cryptographic tombstone after PII purge to block future re-ingestion."""
        id_hash = hash_identifier(identifier, identifier_type)
        tombstone = ErasureTombstone(
            tombstone_id=str(uuid4()),
            tenant_id=tenant_id,
            identifier_hash=id_hash,
            identifier_type=identifier_type,
            reason=reason,
            erased_at=datetime.now(timezone.utc),
        )
        self.tombstones[(tenant_id, id_hash, identifier_type)] = tombstone
        # Also block all outreach channels
        self.suppress(
            tenant_id=tenant_id,
            identifier=identifier,
            identifier_type=identifier_type,
            channel="all",
            source=f"tombstone:{reason}",
        )
        return tombstone

    def is_tombstoned(
        self,
        *,
        tenant_id: str,
        identifier: str,
        identifier_type: IdentifierType,
    ) -> bool:
        id_hash = hash_identifier(identifier, identifier_type)
        return (tenant_id, id_hash, identifier_type) in self.tombstones

    def is_suppressed(
        self,
        *,
        tenant_id: str,
        identifier: str,
        identifier_type: IdentifierType,
        channel: SuppressionChannel = "email",
    ) -> bool:
        id_hash = hash_identifier(identifier, identifier_type)
        if (tenant_id, id_hash, identifier_type) in self.tombstones:
            return True
        if (tenant_id, id_hash, "all") in self.suppressions:
            return True
        return (tenant_id, id_hash, channel) in self.suppressions

    def evaluate_pre_send_bounce_gate(
        self,
        *,
        tenant_id: str,
        recipient_emails: list[str],
        bounce_probability_by_email: dict[str, float],
        channel: SuppressionChannel = "email",
    ) -> BounceGateResult:
        """Filter suppressed/tombstoned recipients and enforce the <2% hard-bounce gate."""
        eligible: list[str] = []
        suppressed: list[str] = []

        for email in recipient_emails:
            if self.is_suppressed(
                tenant_id=tenant_id,
                identifier=email,
                identifier_type="email",
                channel=channel,
            ):
                suppressed.append(email)
            else:
                eligible.append(email)

        if not eligible:
            return BounceGateResult(
                allowed=False,
                eligible_recipients=(),
                suppressed_recipients=tuple(suppressed),
                predicted_bounce_rate=0.0,
                reason="No eligible non-suppressed recipients remain.",
            )

        # Conservative default bounce probability 0.05 if an email has never been verified
        total_risk = sum(bounce_probability_by_email.get(e, 0.05) for e in eligible)
        predicted_rate = total_risk / len(eligible)

        if predicted_rate >= MAX_HARD_BOUNCE_RATE:
            return BounceGateResult(
                allowed=False,
                eligible_recipients=tuple(eligible),
                suppressed_recipients=tuple(suppressed),
                predicted_bounce_rate=round(predicted_rate, 4),
                reason=(
                    f"Blocked by <2% hard-bounce gate: predicted rate "
                    f"{predicted_rate:.2%} >= {MAX_HARD_BOUNCE_RATE:.2%}."
                ),
            )

        return BounceGateResult(
            allowed=True,
            eligible_recipients=tuple(eligible),
            suppressed_recipients=tuple(suppressed),
            predicted_bounce_rate=round(predicted_rate, 4),
            reason="Passed unified suppression and <2% hard-bounce gate.",
        )

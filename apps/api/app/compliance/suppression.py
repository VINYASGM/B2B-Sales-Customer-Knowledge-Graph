"""Unified global suppression list, hashed erasure tombstones, and <2% pre-send hard-bounce gate."""
from __future__ import annotations

import hashlib
import ipaddress
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Literal
from uuid import uuid4

IdentifierType = Literal["email", "phone", "pan", "external_id", "ip_address", "device_id"]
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
    if identifier_type == "ip_address":
        try:
            addr = ipaddress.ip_address(raw)
            if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
                return str(addr.ipv4_mapped)
            return str(addr)
        except ValueError:
            return raw.lower()
    if identifier_type == "device_id":
        return raw.lower()
    return raw


def hash_identifier(identifier: str, identifier_type: IdentifierType) -> str:
    """Return deterministic SHA-256 hash of normalized identifier for tombstones & suppression."""
    normalized = normalize_identifier(identifier, identifier_type)
    return hashlib.sha256(f"{identifier_type}:{normalized}".encode()).hexdigest()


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
            suppressed_at=datetime.now(UTC),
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
            erased_at=datetime.now(UTC),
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

    def list_suppressions(self, tenant_id: str) -> list[SuppressionEntry]:
        return [e for e in self.suppressions.values() if e.tenant_id == tenant_id]


class PostgresSuppressionStore:
    """PostgreSQL 17 RLS-scoped suppression and tombstone registry (0001/0006 schema)."""

    def __init__(self, *, engine: object | None = None, database_url: str | None = None) -> None:
        if engine is not None:
            self._engine = engine
        else:
            from sqlalchemy import create_engine

            from app.core.config import get_settings

            self._engine = create_engine(database_url or get_settings().database_url, pool_pre_ping=True)

    @staticmethod
    def _bind_tenant(conn: object, tenant_id: str) -> None:
        from sqlalchemy import text

        conn.execute(  # type: ignore[attr-defined]
            text("SELECT set_config('app.current_tenant_id', :tenant_id, true)"),
            {"tenant_id": tenant_id},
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
        from sqlalchemy import text

        id_hash = hash_identifier(identifier, identifier_type)
        now = datetime.now(UTC)
        entry = SuppressionEntry(
            suppression_id=str(uuid4()),
            tenant_id=tenant_id,
            identifier_hash=id_hash,
            channel=channel,
            source=source,
            suppressed_at=now,
        )
        with self._engine.begin() as conn:  # type: ignore[attr-defined]
            self._bind_tenant(conn, tenant_id)
            conn.execute(
                text(
                    """
                    INSERT INTO global_suppressions
                        (suppression_id, tenant_id, identifier_hash, channel, source, suppressed_at)
                    VALUES
                        (CAST(:suppression_id AS uuid), :tenant_id, :identifier_hash, :channel, :source, :suppressed_at)
                    ON CONFLICT (tenant_id, identifier_hash, channel)
                    DO UPDATE SET source = EXCLUDED.source, suppressed_at = EXCLUDED.suppressed_at
                    """
                ),
                {
                    "suppression_id": entry.suppression_id,
                    "tenant_id": tenant_id,
                    "identifier_hash": id_hash,
                    "channel": channel,
                    "source": source,
                    "suppressed_at": now,
                },
            )
        return entry

    def add_tombstone(
        self,
        *,
        tenant_id: str,
        identifier: str,
        identifier_type: IdentifierType,
        reason: str = "dpdp_erasure",
    ) -> ErasureTombstone:
        from sqlalchemy import text

        id_hash = hash_identifier(identifier, identifier_type)
        now = datetime.now(UTC)
        tombstone = ErasureTombstone(
            tombstone_id=str(uuid4()),
            tenant_id=tenant_id,
            identifier_hash=id_hash,
            identifier_type=identifier_type,
            reason=reason,
            erased_at=now,
        )
        with self._engine.begin() as conn:  # type: ignore[attr-defined]
            self._bind_tenant(conn, tenant_id)
            conn.execute(
                text(
                    """
                    INSERT INTO suppression_tombstones
                        (tombstone_id, tenant_id, identifier_hash, identifier_type, reason, erased_at)
                    VALUES
                        (CAST(:tombstone_id AS uuid), :tenant_id, :identifier_hash, :identifier_type, :reason, :erased_at)
                    ON CONFLICT (tenant_id, identifier_hash, identifier_type) DO NOTHING
                    """
                ),
                {
                    "tombstone_id": tombstone.tombstone_id,
                    "tenant_id": tenant_id,
                    "identifier_hash": id_hash,
                    "identifier_type": identifier_type,
                    "reason": reason,
                    "erased_at": now,
                },
            )
            conn.execute(
                text(
                    """
                    INSERT INTO global_suppressions
                        (suppression_id, tenant_id, identifier_hash, channel, source, suppressed_at)
                    VALUES
                        (CAST(:suppression_id AS uuid), :tenant_id, :identifier_hash, 'all', :source, :suppressed_at)
                    ON CONFLICT (tenant_id, identifier_hash, channel)
                    DO UPDATE SET source = EXCLUDED.source, suppressed_at = EXCLUDED.suppressed_at
                    """
                ),
                {
                    "suppression_id": str(uuid4()),
                    "tenant_id": tenant_id,
                    "identifier_hash": id_hash,
                    "source": f"tombstone:{reason}",
                    "suppressed_at": now,
                },
            )
        return tombstone

    def is_tombstoned(
        self,
        *,
        tenant_id: str,
        identifier: str,
        identifier_type: IdentifierType,
    ) -> bool:
        from sqlalchemy import text

        id_hash = hash_identifier(identifier, identifier_type)
        with self._engine.begin() as conn:  # type: ignore[attr-defined]
            self._bind_tenant(conn, tenant_id)
            row = conn.execute(
                text(
                    """
                    SELECT 1 FROM suppression_tombstones
                    WHERE tenant_id = :tenant_id
                      AND identifier_hash = :identifier_hash
                      AND identifier_type = :identifier_type
                    LIMIT 1
                    """
                ),
                {
                    "tenant_id": tenant_id,
                    "identifier_hash": id_hash,
                    "identifier_type": identifier_type,
                },
            ).fetchone()
            return row is not None

    def is_suppressed(
        self,
        *,
        tenant_id: str,
        identifier: str,
        identifier_type: IdentifierType,
        channel: SuppressionChannel = "email",
    ) -> bool:
        from sqlalchemy import text

        id_hash = hash_identifier(identifier, identifier_type)
        with self._engine.begin() as conn:  # type: ignore[attr-defined]
            self._bind_tenant(conn, tenant_id)
            tomb = conn.execute(
                text(
                    """
                    SELECT 1 FROM suppression_tombstones
                    WHERE tenant_id = :tenant_id
                      AND identifier_hash = :identifier_hash
                      AND identifier_type = :identifier_type
                    LIMIT 1
                    """
                ),
                {
                    "tenant_id": tenant_id,
                    "identifier_hash": id_hash,
                    "identifier_type": identifier_type,
                },
            ).fetchone()
            if tomb is not None:
                return True
            sup = conn.execute(
                text(
                    """
                    SELECT 1 FROM global_suppressions
                    WHERE tenant_id = :tenant_id
                      AND identifier_hash = :identifier_hash
                      AND channel IN ('all', :channel)
                    LIMIT 1
                    """
                ),
                {
                    "tenant_id": tenant_id,
                    "identifier_hash": id_hash,
                    "channel": channel,
                },
            ).fetchone()
            return sup is not None

    def list_suppressions(self, tenant_id: str) -> list[SuppressionEntry]:
        from sqlalchemy import text

        with self._engine.begin() as conn:  # type: ignore[attr-defined]
            self._bind_tenant(conn, tenant_id)
            rows = conn.execute(
                text(
                    """
                    SELECT suppression_id, tenant_id, identifier_hash, channel, source, suppressed_at
                    FROM global_suppressions
                    WHERE tenant_id = :tenant_id
                    ORDER BY suppressed_at DESC
                    """
                ),
                {"tenant_id": tenant_id},
            ).fetchall()
        return [
            SuppressionEntry(
                suppression_id=str(r[0]),
                tenant_id=str(r[1]),
                identifier_hash=str(r[2]),
                channel=r[3],
                source=str(r[4]),
                suppressed_at=r[5],
            )
            for r in rows
        ]

    def evaluate_pre_send_bounce_gate(
        self,
        *,
        tenant_id: str,
        recipient_emails: list[str],
        bounce_probability_by_email: dict[str, float],
        channel: SuppressionChannel = "email",
    ) -> BounceGateResult:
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

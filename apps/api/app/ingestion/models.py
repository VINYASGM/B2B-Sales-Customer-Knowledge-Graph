"""Canonical data models and protocols for the idempotent RawEpisode ingestion pipeline."""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from types import MappingProxyType
from typing import Any, Literal, Protocol, runtime_checkable
from uuid import uuid4

ConnectorMode = Literal["replay", "live"]
EpisodeFormat = Literal["csv", "json", "ndjson"]
IdentifierType = Literal["email", "phone", "pan", "external_id"]
SuppressionChannel = Literal["all", "email", "whatsapp", "phone", "linkedin", "lead_discovery"]
QuarantineSeverity = Literal["warning", "high", "critical"]


class AirgappedViolationError(RuntimeError):
    """Raised when outbound network access is attempted while AIRGAPPED_MODE=true."""


class IngestionValidationError(ValueError):
    """Raised when an incoming episode or batch violates structural or security invariants."""


def freeze_json(value: Any) -> Any:
    """Recursively convert JSON-compatible containers into immutable read-only structures."""
    if isinstance(value, Mapping):
        return MappingProxyType({str(k): freeze_json(v) for k, v in value.items()})
    if isinstance(value, list):
        return tuple(freeze_json(v) for v in value)
    if isinstance(value, tuple):
        return tuple(freeze_json(v) for v in value)
    return value


def thaw_json(value: Any) -> Any:
    """Recursively convert frozen MappingProxyType/tuple structures back into plain dict/list."""
    if isinstance(value, Mapping):
        return {str(k): thaw_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [thaw_json(v) for v in value]
    return value


def canonical_payload_hash(payload: Mapping[str, Any]) -> str:
    """Compute a deterministic SHA-256 hex digest over canonicalized JSON payload bytes."""
    canonical = json.dumps(
        thaw_json(payload),
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
        allow_nan=False,
        default=str,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def ensure_utc(dt: datetime | None = None) -> datetime:
    """Return a timezone-aware UTC datetime."""
    if dt is None:
        return datetime.now(timezone.utc)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


@dataclass(frozen=True, slots=True)
class RawEpisode:
    """Immutable, content-hashed episode matching P1's `raw_episodes` table schema."""

    tenant_id: str
    source_system: str
    source_record_id: str
    raw_payload: Mapping[str, Any]
    payload_hash: str
    ingested_at: datetime = field(default_factory=ensure_utc)
    episode_id: str = field(default_factory=lambda: str(uuid4()))
    connector_metadata: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))

    def __post_init__(self) -> None:
        if not self.tenant_id.strip():
            raise IngestionValidationError("RawEpisode.tenant_id must be non-empty.")
        if not self.source_system.strip():
            raise IngestionValidationError("RawEpisode.source_system must be non-empty.")
        if not self.source_record_id.strip():
            raise IngestionValidationError("RawEpisode.source_record_id must be non-empty.")
        if len(self.payload_hash) != 64:
            raise IngestionValidationError("RawEpisode.payload_hash must be a 64-char SHA-256 hex digest.")
        # Guarantee deep immutability even when constructed directly (not via create()).
        object.__setattr__(self, "raw_payload", freeze_json(self.raw_payload))
        object.__setattr__(self, "connector_metadata", freeze_json(self.connector_metadata))

    @classmethod
    def create(
        cls,
        *,
        tenant_id: str,
        source_system: str,
        source_record_id: str,
        raw_payload: Mapping[str, Any],
        connector_metadata: Mapping[str, Any] | None = None,
        ingested_at: datetime | None = None,
        episode_id: str | None = None,
    ) -> RawEpisode:
        # Round-trip strictly (reject NaN/Infinity for Postgres JSONB) then deep-freeze.
        snapshot = json.loads(
            json.dumps(thaw_json(raw_payload), ensure_ascii=False, sort_keys=True, allow_nan=False, default=str)
        )
        meta_snapshot = json.loads(
            json.dumps(
                thaw_json(connector_metadata or {}),
                ensure_ascii=False,
                sort_keys=True,
                allow_nan=False,
                default=str,
            )
        )
        digest = canonical_payload_hash(snapshot)
        return cls(
            episode_id=episode_id or str(uuid4()),
            tenant_id=tenant_id.strip(),
            source_system=source_system.strip().lower(),
            source_record_id=source_record_id.strip(),
            ingested_at=ensure_utc(ingested_at),
            raw_payload=freeze_json(snapshot),
            payload_hash=digest,
            connector_metadata=freeze_json(meta_snapshot),
        )

    @property
    def idempotency_key(self) -> tuple[str, str, str, str]:
        """Matches UNIQUE (tenant_id, source_system, source_record_id, payload_hash) in P1."""
        return (self.tenant_id, self.source_system, self.source_record_id, self.payload_hash)

    def to_db_params(self) -> dict[str, Any]:
        """Return parameter dict aligned with P1's `raw_episodes` table columns."""
        return {
            "episode_id": self.episode_id,
            "tenant_id": self.tenant_id,
            "source_system": self.source_system,
            "source_record_id": self.source_record_id,
            "ingested_at": self.ingested_at,
            "raw_payload": json.dumps(
                thaw_json(self.raw_payload),
                ensure_ascii=False,
                separators=(",", ":"),
                sort_keys=True,
                allow_nan=False,
            ),
            "payload_hash": self.payload_hash,
            "connector_metadata": json.dumps(
                thaw_json(self.connector_metadata),
                ensure_ascii=False,
                separators=(",", ":"),
                sort_keys=True,
                allow_nan=False,
            ),
        }


@dataclass(frozen=True, slots=True)
class ParseError:
    """Structured parse diagnostic for malformed CSV/JSON/NDJSON input rows."""

    line_number: int
    reason: str
    raw_excerpt: str


@dataclass(frozen=True, slots=True)
class ParsedBatch:
    """Output of Shadow-Mode parsing before suppression/ghost-erasure guards."""

    episodes: tuple[RawEpisode, ...]
    duplicate_count: int
    parse_errors: tuple[ParseError, ...]


@dataclass(frozen=True, slots=True)
class ConnectorHealth:
    """Visible connector freshness and operational health metadata."""

    source_system: str
    mode: ConnectorMode
    stale_after_hours: float
    last_synced_at: datetime | None = None
    last_record_count: int = 0
    quarantined_count: int = 0
    last_error: str | None = None

    def is_stale(self, now: datetime | None = None) -> bool:
        if self.last_synced_at is None:
            return True
        ref = ensure_utc(now)
        last = ensure_utc(self.last_synced_at)
        return (ref - last) > timedelta(hours=self.stale_after_hours)

    def age_hours(self, now: datetime | None = None) -> float | None:
        if self.last_synced_at is None:
            return None
        ref = ensure_utc(now)
        last = ensure_utc(self.last_synced_at)
        return max(0.0, (ref - last).total_seconds() / 3600.0)


@dataclass(frozen=True, slots=True)
class FieldAnomaly:
    """Details of a single field exhibiting sudden nullification."""

    field_name: str
    previous_non_null_rate: float
    incoming_non_null_rate: float
    drop_ratio: float
    affected_record_count: int


@dataclass(frozen=True, slots=True)
class QuarantineRecord:
    """Quarantined record or batch blocked by the Ghost Erasure guard (EC-3)."""

    quarantine_id: str
    tenant_id: str
    source_system: str
    scope: Literal["batch", "record"]
    source_record_id: str | None
    reason: str
    severity: QuarantineSeverity
    anomalies: tuple[FieldAnomaly, ...]
    episode: RawEpisode | None = None
    detected_at: datetime = field(default_factory=ensure_utc)


@dataclass(frozen=True, slots=True)
class IngestionBatchResult:
    """Structured outcome returned by `IngestionPipeline.ingest_batch`."""

    tenant_id: str
    source_system: str
    accepted: tuple[RawEpisode, ...]
    duplicates_skipped: int
    suppressed_blocked: int
    quarantined: tuple[QuarantineRecord, ...]
    parse_errors: tuple[ParseError, ...]
    connector_health: ConnectorHealth
    batch_quarantined: bool = False


@runtime_checkable
class SuppressionChecker(Protocol):
    """Protocol satisfied directly by P1's `app.compliance.suppression.UnifiedSuppressionStore`."""

    def is_tombstoned(
        self,
        *,
        tenant_id: str,
        identifier: str,
        identifier_type: IdentifierType,
    ) -> bool: ...

    def is_suppressed(
        self,
        *,
        tenant_id: str,
        identifier: str,
        identifier_type: IdentifierType,
        channel: SuppressionChannel = "email",
    ) -> bool: ...


@runtime_checkable
class EpisodeStore(Protocol):
    """Idempotent persistence interface for immutable `RawEpisode` records."""

    def exists(self, idempotency_key: tuple[str, str, str, str]) -> bool: ...

    def insert_if_absent(self, episode: RawEpisode) -> bool: ...

    def get_latest_by_source_record(
        self,
        *,
        tenant_id: str,
        source_system: str,
        source_record_id: str,
    ) -> RawEpisode | None: ...

    def list_by_source(self, *, tenant_id: str, source_system: str) -> list[RawEpisode]: ...

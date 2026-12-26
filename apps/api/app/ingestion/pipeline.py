"""Idempotent RawEpisode ingestion pipeline and storage adapters."""
from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from app.ingestion.base import BaseConnector
from app.ingestion.ghost_erasure import GhostErasureGuard
from app.ingestion.models import (
    ConnectorHealth,
    EpisodeFormat,
    EpisodeStore,
    IdentifierType,
    IngestionBatchResult,
    ParseError,
    RawEpisode,
    SuppressionChecker,
    ensure_utc,
)
from app.ingestion.shadow_parser import parse_shadow_content

IDENTIFIER_KEY_TYPES: dict[str, IdentifierType] = {
    "email": "email",
    "emails": "email",
    "primary_email": "email",
    "contact_email": "email",
    "work_email": "email",
    "personal_email": "email",
    "phone": "phone",
    "phones": "phone",
    "primary_phone": "phone",
    "mobile": "phone",
    "pan": "pan",
    "contact_external_id": "external_id",
    "external_id": "external_id",
}
_GSTIN_KEYS = frozenset({"gstin", "gstin_or_tan", "gst_number", "tax_id"})
_INLINE_EMAIL_RE = re.compile(r"[^@\s<>\"']+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
_GSTIN_LIKE_PAN_RE = re.compile(r"^[0-9]{2}([A-Z]{5}[0-9]{4}[A-Z])[0-9A-Z]{3}$")


@dataclass
class InMemoryEpisodeStore:
    """Thread-safe-style in-memory idempotent episode store for unit tests and shadow preview."""

    _by_key: dict[tuple[str, str, str, str], RawEpisode] = field(default_factory=dict)
    _latest_by_record: dict[tuple[str, str, str], RawEpisode] = field(default_factory=dict)

    def exists(self, idempotency_key: tuple[str, str, str, str]) -> bool:
        return idempotency_key in self._by_key

    def insert_if_absent(self, episode: RawEpisode) -> bool:
        key = episode.idempotency_key
        if key in self._by_key:
            return False
        self._by_key[key] = episode
        rec_key = (episode.tenant_id, episode.source_system, episode.source_record_id)
        existing = self._latest_by_record.get(rec_key)
        if existing is None or episode.ingested_at >= existing.ingested_at:
            self._latest_by_record[rec_key] = episode
        return True

    def get_latest_by_source_record(
        self,
        *,
        tenant_id: str,
        source_system: str,
        source_record_id: str,
    ) -> RawEpisode | None:
        return self._latest_by_record.get((tenant_id, source_system.lower(), source_record_id))

    def list_by_source(self, *, tenant_id: str, source_system: str) -> list[RawEpisode]:
        src = source_system.lower()
        return [
            ep
            for ep in self._by_key.values()
            if ep.tenant_id == tenant_id and ep.source_system == src
        ]

    def __len__(self) -> int:
        return len(self._by_key)


class PostgresEpisodeRepository:
    """Async SQL repository for P1's `raw_episodes` table (uses active SQLAlchemy AsyncSession).

    Does not commit or close the session — transaction lifecycle stays owned by the caller.
    """

    INSERT_SQL = """
        INSERT INTO raw_episodes (
            episode_id, tenant_id, source_system, source_record_id,
            ingested_at, raw_payload, payload_hash, connector_metadata
        ) VALUES (
            CAST(:episode_id AS uuid), :tenant_id, :source_system, :source_record_id,
            :ingested_at, CAST(:raw_payload AS jsonb), :payload_hash, CAST(:connector_metadata AS jsonb)
        )
        ON CONFLICT (tenant_id, source_system, source_record_id, payload_hash) DO NOTHING
        RETURNING episode_id
    """

    async def insert_if_absent(self, session: Any, episode: RawEpisode) -> bool:
        from sqlalchemy import text  # type: ignore[import-not-found]

        result = await session.execute(text(self.INSERT_SQL), episode.to_db_params())
        return result.scalar_one_or_none() is not None


class IngestionPipeline:
    """Coordinates parsing, tombstone/suppression gating, Ghost Erasure guard, and idempotency."""

    def __init__(
        self,
        *,
        store: EpisodeStore | None = None,
        ghost_guard: GhostErasureGuard | None = None,
        suppression_checker: SuppressionChecker | None = None,
    ) -> None:
        self.store: EpisodeStore = store if store is not None else InMemoryEpisodeStore()
        self.ghost_guard = ghost_guard if ghost_guard is not None else GhostErasureGuard()
        self.suppression_checker = suppression_checker
        self._health_by_source: dict[tuple[str, str], ConnectorHealth] = {}

    def _iter_identifiers(
        self,
        node: Any,
        key_hint: str | None = None,
    ) -> list[tuple[str, IdentifierType]]:
        """Recursively extract identifiers from nested dicts/lists and GSTIN-embedded PANs."""
        found: list[tuple[str, IdentifierType]] = []
        if isinstance(node, Mapping):
            for k, v in node.items():
                found.extend(self._iter_identifiers(v, key_hint=str(k).strip().lower()))
            return found
        if isinstance(node, (list, tuple)):
            for item in node:
                found.extend(self._iter_identifiers(item, key_hint=key_hint))
            return found
        if node is None:
            return found

        raw_str = str(node).strip()
        if not raw_str:
            return found

        if key_hint in _GSTIN_KEYS:
            cleaned = re.sub(r"[\s-]+", "", raw_str).upper()
            gst_match = _GSTIN_LIKE_PAN_RE.match(cleaned)
            if gst_match:
                found.append((gst_match.group(1), "pan"))
            return found

        if key_hint in IDENTIFIER_KEY_TYPES:
            found.append((raw_str, IDENTIFIER_KEY_TYPES[key_hint]))
            return found

        # Defense-in-depth: detect embedded emails even under unexpected keys
        for email_match in _INLINE_EMAIL_RE.findall(raw_str):
            found.append((email_match, "email"))
        return found

    def _is_blocked_by_tombstone(self, episode: RawEpisode) -> bool:
        if self.suppression_checker is None:
            return False
        for identifier, id_type in self._iter_identifiers(episode.raw_payload):
            if self.suppression_checker.is_tombstoned(
                tenant_id=episode.tenant_id,
                identifier=identifier,
                identifier_type=id_type,
            ):
                return True
        return False

    def ingest_episodes(
        self,
        *,
        tenant_id: str,
        source_system: str,
        episodes: Sequence[RawEpisode],
        parse_errors: Sequence[ParseError] = (),
        pre_dedup_count: int = 0,
        stale_after_hours: float = 24.0,
        connector: BaseConnector | None = None,
        allow_bulk_null_override: bool = False,
        override_reason: str | None = None,
        now: datetime | None = None,
    ) -> IngestionBatchResult:
        sync_time = ensure_utc(now)
        src = source_system.strip().lower()

        duplicates = pre_dedup_count
        suppressed_blocked = 0
        candidates: list[RawEpisode] = []
        seen_in_batch: set[tuple[str, str, str, str]] = set()
        previous_by_id: dict[str, RawEpisode] = {}

        for ep in episodes:
            if ep.tenant_id != tenant_id or ep.source_system != src:
                raise ValueError(
                    f"Episode ({ep.tenant_id}, {ep.source_system}) does not match batch ({tenant_id}, {src})."
                )
            if ep.idempotency_key in seen_in_batch or self.store.exists(ep.idempotency_key):
                duplicates += 1
                continue
            seen_in_batch.add(ep.idempotency_key)

            if self._is_blocked_by_tombstone(ep):
                suppressed_blocked += 1
                continue

            prev = self.store.get_latest_by_source_record(
                tenant_id=tenant_id,
                source_system=src,
                source_record_id=ep.source_record_id,
            )
            if prev is not None:
                previous_by_id[ep.source_record_id] = prev
            candidates.append(ep)

        ghost_res = self.ghost_guard.evaluate_batch(
            tenant_id=tenant_id,
            source_system=src,
            episodes=candidates,
            previous_by_record_id=previous_by_id,
            allow_bulk_null_override=allow_bulk_null_override,
            override_reason=override_reason,
            now=sync_time,
        )

        accepted: list[RawEpisode] = []
        for ep in ghost_res.safe_episodes:
            if self.store.insert_if_absent(ep):
                accepted.append(ep)
            else:
                duplicates += 1

        if connector is not None:
            health = connector.record_sync_result(
                record_count=len(accepted),
                quarantined_count=len(ghost_res.quarantined),
                synced_at=sync_time,
            )
        else:
            health = ConnectorHealth(
                source_system=src,
                mode="replay",
                stale_after_hours=stale_after_hours,
                last_synced_at=sync_time,
                last_record_count=len(accepted),
                quarantined_count=len(ghost_res.quarantined),
            )
        self._health_by_source[(tenant_id, src)] = health

        return IngestionBatchResult(
            tenant_id=tenant_id,
            source_system=src,
            accepted=tuple(accepted),
            duplicates_skipped=duplicates,
            suppressed_blocked=suppressed_blocked,
            quarantined=ghost_res.quarantined,
            parse_errors=tuple(parse_errors),
            connector_health=health,
            batch_quarantined=ghost_res.batch_quarantined,
        )

    def ingest_shadow_content(
        self,
        *,
        tenant_id: str,
        source_system: str,
        content: str,
        fmt: EpisodeFormat,
        stale_after_hours: float = 24.0,
        allow_bulk_null_override: bool = False,
        override_reason: str | None = None,
        now: datetime | None = None,
    ) -> IngestionBatchResult:
        parsed = parse_shadow_content(
            content,
            fmt=fmt,
            tenant_id=tenant_id,
            source_system=source_system,
            ingested_at=now,
        )
        return self.ingest_episodes(
            tenant_id=tenant_id,
            source_system=source_system,
            episodes=parsed.episodes,
            parse_errors=parsed.parse_errors,
            pre_dedup_count=parsed.duplicate_count,
            stale_after_hours=stale_after_hours,
            allow_bulk_null_override=allow_bulk_null_override,
            override_reason=override_reason,
            now=now,
        )

    def ingest_connector(
        self,
        *,
        connector: BaseConnector,
        tenant_id: str,
        since: datetime | None = None,
        allow_bulk_null_override: bool = False,
        override_reason: str | None = None,
        now: datetime | None = None,
    ) -> IngestionBatchResult:
        records = connector.fetch_raw_records(since=since)
        episodes = connector.build_episodes(tenant_id=tenant_id, records=records, synced_at=now)
        return self.ingest_episodes(
            tenant_id=tenant_id,
            source_system=connector.source_system,
            episodes=episodes,
            stale_after_hours=connector.stale_after_hours,
            connector=connector,
            allow_bulk_null_override=allow_bulk_null_override,
            override_reason=override_reason,
            now=now,
        )

    def get_connector_health(self, tenant_id: str, source_system: str) -> ConnectorHealth | None:
        return self._health_by_source.get((tenant_id, source_system.lower()))

"""Abstract BaseConnector enforcing AIRGAPPED_MODE=true and connector staleness metadata."""
from __future__ import annotations

import os
from abc import ABC, abstractmethod
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from app.ingestion.models import (
    AirgappedViolationError,
    ConnectorHealth,
    ConnectorMode,
    RawEpisode,
    ensure_utc,
)


def resolve_airgapped_mode(explicit: bool | None = None) -> bool:
    """Resolve AIRGAPPED_MODE failing closed to True when config is unavailable.

    Lazily imports P1's `app.core.config.get_settings` when present on the Python path.
    """
    if explicit is not None:
        return bool(explicit)
    env_val = os.getenv("AIRGAPPED_MODE")
    if env_val is not None:
        return env_val.strip().lower() not in {"0", "false", "no", "off"}
    try:
        from app.core.config import get_settings  # type: ignore[import-not-found]

        return bool(get_settings().airgapped_mode)
    except Exception:  # noqa: BLE001 — fail closed to air-gapped mode if settings cannot load
        return True


class BaseConnector(ABC):
    """Typed pluggable connector base class adhering to ADR-0010 air-gap invariants."""

    source_system: str = "generic"
    default_stale_after_hours: float = 24.0
    id_field_candidates: tuple[str, ...] = ("id", "source_record_id", "record_id")

    def __init__(
        self,
        *,
        mode: ConnectorMode = "replay",
        airgapped_mode: bool | None = None,
        allow_live_http: bool = False,
        stale_after_hours: float | None = None,
        fixture_path: str | Path | None = None,
    ) -> None:
        self.mode: ConnectorMode = mode
        self.airgapped_mode = resolve_airgapped_mode(airgapped_mode)
        self.allow_live_http = allow_live_http
        self.stale_after_hours = (
            float(stale_after_hours)
            if stale_after_hours is not None
            else self.default_stale_after_hours
        )
        if self.stale_after_hours <= 0:
            raise ValueError("stale_after_hours must be > 0.")
        self.fixture_path = Path(fixture_path) if fixture_path is not None else None
        self._health = ConnectorHealth(
            source_system=self.source_system,
            mode=self.mode,
            stale_after_hours=self.stale_after_hours,
        )

    def assert_network_allowed(self, url: str) -> None:
        """Fail closed before any outbound HTTP call when AIRGAPPED_MODE=true or live is disabled."""
        if self.airgapped_mode:
            raise AirgappedViolationError(
                f"Connector '{self.source_system}' blocked outbound HTTP to '{url}' "
                "because AIRGAPPED_MODE=true."
            )
        if self.mode != "live" or not self.allow_live_http:
            raise AirgappedViolationError(
                f"Connector '{self.source_system}' is running in '{self.mode}' mode "
                f"(allow_live_http={self.allow_live_http}); outbound HTTP to '{url}' is forbidden."
            )

    def normalize_source_id(self, record: dict[str, Any]) -> str | None:
        """Extract the natural source record identifier using connector candidate fields."""
        for key in self.id_field_candidates:
            val = record.get(key)
            if val is not None and str(val).strip():
                return str(val).strip()
        return None

    def health(self) -> ConnectorHealth:
        """Return current connector staleness and sync health metadata."""
        return self._health

    def record_sync_result(
        self,
        *,
        record_count: int,
        quarantined_count: int = 0,
        synced_at: datetime | None = None,
        error: str | None = None,
    ) -> ConnectorHealth:
        self._health = ConnectorHealth(
            source_system=self.source_system,
            mode=self.mode,
            stale_after_hours=self.stale_after_hours,
            last_synced_at=ensure_utc(synced_at) if error is None else self._health.last_synced_at,
            last_record_count=record_count,
            quarantined_count=quarantined_count,
            last_error=error,
        )
        return self._health

    @abstractmethod
    def replay_records(self) -> Sequence[dict[str, Any]]:
        """Return deterministic local fixture records (zero outbound HTTP)."""

    def fetch_raw_records(
        self,
        *,
        since: datetime | None = None,
        fixture_path: str | Path | None = None,
    ) -> list[dict[str, Any]]:
        """Fetch raw source records using local replay by default; live requires explicit opt-in."""
        effective_path = Path(fixture_path) if fixture_path is not None else self.fixture_path
        if self.mode == "replay":
            if effective_path is not None:
                return self._load_fixture_file(effective_path)
            records = [dict(r) for r in self.replay_records()]
            return self._filter_since(records, since)

        # Live mode strictly passes through air-gap guard before any adapter implementation.
        self.assert_network_allowed(self.live_endpoint_hint())
        return self._fetch_live(since=since)

    def live_endpoint_hint(self) -> str:
        return f"https://{self.source_system}.invalid/api"

    def _fetch_live(self, *, since: datetime | None = None) -> list[dict[str, Any]]:
        del since
        raise NotImplementedError(
            f"Live HTTP transport for connector '{self.source_system}' is not configured. "
            "Configure explicit API credentials and live adapter flags before disabling replay mode."
        )

    def _load_fixture_file(self, path: Path) -> list[dict[str, Any]]:
        from app.ingestion.shadow_parser import parse_shadow_content

        content = path.read_text(encoding="utf-8-sig")
        suffix = path.suffix.lower()
        fmt = "csv" if suffix == ".csv" else ("ndjson" if suffix in {".ndjson", ".jsonl"} else "json")
        parsed = parse_shadow_content(
            content,
            fmt=fmt,
            tenant_id="_fixture_",
            source_system=self.source_system,
            id_field_candidates=self.id_field_candidates,
        )
        from app.ingestion.models import thaw_json

        return [thaw_json(ep.raw_payload) for ep in parsed.episodes]

    def _filter_since(
        self,
        records: list[dict[str, Any]],
        since: datetime | None,
    ) -> list[dict[str, Any]]:
        if since is None:
            return records
        cutoff = ensure_utc(since)
        filtered: list[dict[str, Any]] = []
        for rec in records:
            raw_ts = rec.get("updated_at") or rec.get("modified_at") or rec.get("created_at")
            if not isinstance(raw_ts, str):
                filtered.append(rec)
                continue
            try:
                rec_ts = ensure_utc(datetime.fromisoformat(raw_ts))
            except ValueError:
                filtered.append(rec)
                continue
            if rec_ts >= cutoff:
                filtered.append(rec)
        return filtered

    def build_episodes(
        self,
        *,
        tenant_id: str,
        records: Sequence[dict[str, Any]],
        synced_at: datetime | None = None,
    ) -> list[RawEpisode]:
        """Convert raw connector dicts into immutable SHA-256 content-hashed RawEpisode objects."""
        now = ensure_utc(synced_at)
        episodes: list[RawEpisode] = []
        for idx, rec in enumerate(records):
            source_id = self.normalize_source_id(rec)
            if not source_id:
                from app.ingestion.models import canonical_payload_hash

                source_id = f"hash:{canonical_payload_hash(dict(rec))[:24]}"
            episodes.append(
                RawEpisode.create(
                    tenant_id=tenant_id,
                    source_system=self.source_system,
                    source_record_id=source_id,
                    raw_payload=dict(rec),
                    ingested_at=now,
                    connector_metadata={
                        "mode": self.mode,
                        "airgapped_mode": self.airgapped_mode,
                        "stale_after_hours": self.stale_after_hours,
                        "batch_index": idx,
                    },
                )
            )
        return episodes

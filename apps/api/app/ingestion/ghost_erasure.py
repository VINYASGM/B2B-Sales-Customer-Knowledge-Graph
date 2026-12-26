"""Ghost Erasure bulk-null anomaly guard (EC-3).

Detects sudden bulk nullification across sync batches (or per-record destructive wipes)
and quarantines suspect payloads rather than overwriting existing verified facts.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import uuid4

from app.ingestion.models import FieldAnomaly, QuarantineRecord, RawEpisode, ensure_utc

PLACEHOLDER_NULL_STRINGS = frozenset({"", "null", "none", "n/a", "na", "-", "--", "undefined"})


def is_effectively_null(value: Any) -> bool:
    """Treat None, whitespace-only strings, empty containers, and null placeholders as empty."""
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip().lower() in PLACEHOLDER_NULL_STRINGS
    if isinstance(value, (list, dict, tuple, set)):
        return len(value) == 0
    return False


@dataclass(slots=True)
class FieldBaseline:
    """Historical non-null fill statistics (rolling + high-water peak) for a tenant/source pair."""

    record_count: int = 0
    non_null_counts: dict[str, int] = field(default_factory=dict)
    peak_non_null_rate: dict[str, float] = field(default_factory=dict)

    def non_null_rate(self, field_name: str) -> float:
        if self.record_count <= 0:
            return 0.0
        return self.non_null_counts.get(field_name, 0) / self.record_count

    def reference_rate(self, field_name: str) -> float:
        """Return max of current rolling rate and high-water peak to defeat slow baseline poisoning."""
        return max(self.non_null_rate(field_name), self.peak_non_null_rate.get(field_name, 0.0))

    def update(self, episodes: Sequence[RawEpisode]) -> None:
        for ep in episodes:
            self.record_count += 1
            for field_name, val in ep.raw_payload.items():
                if not is_effectively_null(val):
                    self.non_null_counts[field_name] = self.non_null_counts.get(field_name, 0) + 1
        # Update high-water marks only after enough baseline observations exist
        if self.record_count >= 5:
            for field_name in self.non_null_counts:
                rate = self.non_null_rate(field_name)
                if rate > self.peak_non_null_rate.get(field_name, 0.0):
                    self.peak_non_null_rate[field_name] = rate


@dataclass(frozen=True, slots=True)
class GhostErasureResult:
    """Output of Ghost Erasure evaluation for an incoming episode batch."""

    safe_episodes: tuple[RawEpisode, ...]
    quarantined: tuple[QuarantineRecord, ...]
    batch_quarantined: bool


class GhostErasureGuard:
    """Quarantines unexpected bulk null-overwrites while preserving valid baseline updates."""

    def __init__(
        self,
        *,
        min_baseline_records: int = 5,
        min_batch_records: int = 3,
        min_baseline_fill_rate: float = 0.50,
        batch_drop_threshold: float = 0.40,
        record_min_populated_fields: int = 3,
        record_wipe_ratio: float = 0.60,
        ignored_fields: frozenset[str] = frozenset({"updated_at", "synced_at", "notes"}),
    ) -> None:
        self.min_baseline_records = min_baseline_records
        self.min_batch_records = min_batch_records
        self.min_baseline_fill_rate = min_baseline_fill_rate
        self.batch_drop_threshold = batch_drop_threshold
        self.record_min_populated_fields = record_min_populated_fields
        self.record_wipe_ratio = record_wipe_ratio
        self.ignored_fields = ignored_fields
        self._baselines: dict[tuple[str, str], FieldBaseline] = {}

    def get_baseline(self, tenant_id: str, source_system: str) -> FieldBaseline:
        return self._baselines.setdefault((tenant_id, source_system.lower()), FieldBaseline())

    def seed_baseline(
        self,
        *,
        tenant_id: str,
        source_system: str,
        episodes: Sequence[RawEpisode],
    ) -> FieldBaseline:
        baseline = self.get_baseline(tenant_id, source_system)
        baseline.update(episodes)
        return baseline

    def evaluate_batch(
        self,
        *,
        tenant_id: str,
        source_system: str,
        episodes: Sequence[RawEpisode],
        previous_by_record_id: Mapping[str, RawEpisode] | None = None,
        allow_bulk_null_override: bool = False,
        override_reason: str | None = None,
        now: datetime | None = None,
    ) -> GhostErasureResult:
        if not episodes:
            return GhostErasureResult(safe_episodes=(), quarantined=(), batch_quarantined=False)

        if allow_bulk_null_override:
            if not override_reason or not override_reason.strip():
                raise ValueError("allow_bulk_null_override requires a non-empty override_reason.")
            baseline = self.get_baseline(tenant_id, source_system)
            baseline.update(episodes)
            # Re-anchor peak rates to reflect the steward-approved schema change
            for field_name in list(baseline.peak_non_null_rate.keys()):
                baseline.peak_non_null_rate[field_name] = baseline.non_null_rate(field_name)
            return GhostErasureResult(
                safe_episodes=tuple(episodes),
                quarantined=(),
                batch_quarantined=False,
            )

        checked_at = ensure_utc(now)
        baseline = self.get_baseline(tenant_id, source_system)
        batch_anomalies = self._detect_batch_anomalies(baseline, episodes)

        if batch_anomalies:
            quarantine = QuarantineRecord(
                quarantine_id=str(uuid4()),
                tenant_id=tenant_id,
                source_system=source_system,
                scope="batch",
                source_record_id=None,
                reason=(
                    f"Ghost Erasure batch guard triggered on {len(batch_anomalies)} field(s): "
                    + ", ".join(a.field_name for a in batch_anomalies)
                ),
                severity="critical",
                anomalies=tuple(batch_anomalies),
                episode=None,
                detected_at=checked_at,
            )
            return GhostErasureResult(
                safe_episodes=(),
                quarantined=(quarantine,),
                batch_quarantined=True,
            )

        safe: list[RawEpisode] = []
        quarantined_records: list[QuarantineRecord] = []
        prev_map = previous_by_record_id or {}

        for ep in episodes:
            prev_ep = prev_map.get(ep.source_record_id)
            if prev_ep is not None:
                rec_anomalies = self._detect_record_wipe(prev_ep, ep)
                if rec_anomalies:
                    quarantined_records.append(
                        QuarantineRecord(
                            quarantine_id=str(uuid4()),
                            tenant_id=tenant_id,
                            source_system=source_system,
                            scope="record",
                            source_record_id=ep.source_record_id,
                            reason=(
                                f"Ghost Erasure record wipe detected for '{ep.source_record_id}' "
                                f"({len(rec_anomalies)} field(s) cleared)."
                            ),
                            severity="high",
                            anomalies=tuple(rec_anomalies),
                            episode=ep,
                            detected_at=checked_at,
                        )
                    )
                    continue
            safe.append(ep)

        if safe:
            baseline.update(safe)

        return GhostErasureResult(
            safe_episodes=tuple(safe),
            quarantined=tuple(quarantined_records),
            batch_quarantined=False,
        )

    def _detect_batch_anomalies(
        self,
        baseline: FieldBaseline,
        episodes: Sequence[RawEpisode],
    ) -> list[FieldAnomaly]:
        if baseline.record_count < self.min_baseline_records or len(episodes) < 2:
            return []

        is_small_batch = len(episodes) < self.min_batch_records
        anomalies: list[FieldAnomaly] = []
        batch_len = len(episodes)
        for field_name in sorted(baseline.non_null_counts.keys()):
            if field_name in self.ignored_fields:
                continue
            ref_rate = baseline.reference_rate(field_name)
            if ref_rate < self.min_baseline_fill_rate:
                continue
            non_null_in_batch = sum(
                1 for ep in episodes if not is_effectively_null(ep.raw_payload.get(field_name))
            )
            incoming_rate = non_null_in_batch / batch_len
            # Small 2-row batches only trip batch quarantine on a total 100% wipe of a well-populated field
            if is_small_batch and not (ref_rate >= 0.80 and non_null_in_batch == 0):
                continue
            drop = ref_rate - incoming_rate
            if drop >= self.batch_drop_threshold:
                anomalies.append(
                    FieldAnomaly(
                        field_name=field_name,
                        previous_non_null_rate=round(ref_rate, 4),
                        incoming_non_null_rate=round(incoming_rate, 4),
                        drop_ratio=round(drop, 4),
                        affected_record_count=batch_len - non_null_in_batch,
                    )
                )
        return anomalies

    def _detect_record_wipe(
        self,
        previous: RawEpisode,
        incoming: RawEpisode,
    ) -> list[FieldAnomaly]:
        previously_populated = [
            k
            for k, v in previous.raw_payload.items()
            if k not in self.ignored_fields and not is_effectively_null(v)
        ]
        if len(previously_populated) < self.record_min_populated_fields:
            return []

        wiped_fields = [
            k
            for k in previously_populated
            if is_effectively_null(incoming.raw_payload.get(k))
        ]
        wipe_ratio = len(wiped_fields) / len(previously_populated)
        if wipe_ratio < self.record_wipe_ratio:
            return []

        return [
            FieldAnomaly(
                field_name=field_name,
                previous_non_null_rate=1.0,
                incoming_non_null_rate=0.0,
                drop_ratio=1.0,
                affected_record_count=1,
            )
            for field_name in sorted(wiped_fields)
        ]

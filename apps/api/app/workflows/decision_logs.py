"""FR-A5: Outcome-linked decision logs & transparent signal-bucket weight calibration."""

from __future__ import annotations

import json
from collections import defaultdict
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any, Literal
from uuid import uuid4

from app.graph.contracts import CamelModel

DecisionOutcome = Literal[
    "brief_viewed",
    "territory_query",
    "signal_accepted",
    "meeting_booked",
    "pipeline_created",
    "closed_won",
    "closed_lost",
]

_POSITIVE_OUTCOMES = frozenset({"meeting_booked", "pipeline_created", "closed_won"})


class DecisionLogEntry(CamelModel):
    decision_id: str
    tenant_id: str
    account_id: str
    actor_id: str
    outcome: DecisionOutcome
    signal_bucket: str | None = None
    resolution_version: int = 1
    note: str | None = None
    created_at: str


class BucketCalibrationRow(CamelModel):
    signal_bucket: str
    total_logged: int
    positive_count: int
    closed_lost_count: int
    positive_rate: float
    suggested_weight: float


class SignalCalibrationResponse(CamelModel):
    total_decisions: int
    buckets: list[BucketCalibrationRow]
    disclosure: str = (
        "Aggregate signal-bucket calibration only; never used for individual credit scoring or "
        "emotion recognition (EU AI Act Art. 50 compliant)."
    )


def build_decision_entry(
    *,
    tenant_id: str,
    account_id: str,
    actor_id: str,
    outcome: DecisionOutcome,
    signal_bucket: str | None = None,
    resolution_version: int = 1,
    note: str | None = None,
) -> DecisionLogEntry:
    return DecisionLogEntry(
        decision_id=f"dec-{uuid4().hex[:12]}",
        tenant_id=tenant_id,
        account_id=account_id,
        actor_id=actor_id,
        outcome=outcome,
        signal_bucket=signal_bucket.strip() if signal_bucket and signal_bucket.strip() else None,
        resolution_version=resolution_version,
        note=note.strip() if note and note.strip() else None,
        created_at=datetime.now(UTC).isoformat(),
    )


def compute_signal_calibration(entries: Sequence[DecisionLogEntry]) -> SignalCalibrationResponse:
    grouped: dict[str, list[DecisionLogEntry]] = defaultdict(list)
    for entry in entries:
        if entry.signal_bucket:
            grouped[entry.signal_bucket].append(entry)

    buckets: list[BucketCalibrationRow] = []
    for bucket_name in sorted(grouped):
        items = grouped[bucket_name]
        pos = sum(1 for e in items if e.outcome in _POSITIVE_OUTCOMES)
        lost = sum(1 for e in items if e.outcome == "closed_lost")
        total = len(items)
        rate = round(pos / total, 4) if total > 0 else 0.0
        # Transparent bounded multiplier in [0.5, 1.5]
        weight = round(0.5 + rate, 2)
        buckets.append(
            BucketCalibrationRow(
                signal_bucket=bucket_name,
                total_logged=total,
                positive_count=pos,
                closed_lost_count=lost,
                positive_rate=rate,
                suggested_weight=weight,
            )
        )
    return SignalCalibrationResponse(total_decisions=len(entries), buckets=buckets)


class InMemoryDecisionLogStore:
    def __init__(self) -> None:
        self._entries: list[DecisionLogEntry] = []

    def record(self, entry: DecisionLogEntry) -> DecisionLogEntry:
        self._entries.append(entry)
        return entry

    def list_for_tenant(self, tenant_id: str) -> list[DecisionLogEntry]:
        items = [e for e in self._entries if e.tenant_id == tenant_id]
        items.sort(key=lambda e: e.created_at, reverse=True)
        return items


class PostgresDecisionLogStore:
    """PostgreSQL 17 RLS-scoped store backed by ckg_decision_logs."""

    def __init__(self, *, engine: Any) -> None:
        self._engine = engine

    @staticmethod
    def _bind_tenant(conn: Any, tenant_id: str) -> None:
        from sqlalchemy import text

        conn.execute(
            text("SELECT set_config('app.current_tenant_id', :tenant_id, true)"),
            {"tenant_id": tenant_id},
        )

    def record(self, entry: DecisionLogEntry) -> DecisionLogEntry:
        from sqlalchemy import text

        with self._engine.begin() as conn:
            self._bind_tenant(conn, entry.tenant_id)
            conn.execute(
                text(
                    """
                    INSERT INTO ckg_decision_logs (
                        tenant_id, decision_id, account_id, outcome, signal_bucket, payload
                    )
                    VALUES (
                        :tenant_id, :decision_id, :account_id, :outcome, :signal_bucket,
                        CAST(:payload AS jsonb)
                    )
                    """
                ),
                {
                    "tenant_id": entry.tenant_id,
                    "decision_id": entry.decision_id,
                    "account_id": entry.account_id,
                    "outcome": entry.outcome,
                    "signal_bucket": entry.signal_bucket,
                    "payload": entry.model_dump_json(by_alias=False),
                },
            )
        return entry

    def list_for_tenant(self, tenant_id: str) -> list[DecisionLogEntry]:
        from sqlalchemy import text

        with self._engine.begin() as conn:
            self._bind_tenant(conn, tenant_id)
            rows = conn.execute(
                text(
                    """
                    SELECT payload FROM ckg_decision_logs
                    WHERE tenant_id = :tenant_id
                    ORDER BY created_at DESC
                    """
                ),
                {"tenant_id": tenant_id},
            ).fetchall()
        return [
            DecisionLogEntry.model_validate(json.loads(r[0]) if isinstance(r[0], str) else r[0])
            for r in rows
        ]

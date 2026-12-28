"""Signal-to-Meeting analytics & burn-budget calibration (FR-H7)."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence

from app.graph.contracts import CamelModel, SignalItem

ACTIONABILITY_TARGET_RATE = 0.30


class SignalAnalyticsResponse(CamelModel):
    total_signals: int
    actionable_count: int
    actionability_rate: float
    target_actionability_rate: float = ACTIONABILITY_TARGET_RATE
    meets_actionability_target: bool
    suppressed_by_fire_count: int
    suppressed_by_dpdp_count: int
    approved_outreach_count: int
    signal_to_meeting_rate: float
    by_severity_tier: dict[str, int]
    by_bucket: dict[str, int]


def compute_signal_analytics(
    signals: Sequence[SignalItem],
    *,
    approved_count: int = 0,
) -> SignalAnalyticsResponse:
    """Compute deterministic actionability, suppression, and conversion analytics."""
    total = len(signals)
    actionable = sum(1 for s in signals if s.actionable)
    suppressed_fire = sum(1 for s in signals if s.suppressed_by_fire)
    suppressed_dpdp = sum(1 for s in signals if s.suppressed_by_dpdp)

    actionability_rate = round(actionable / total, 4) if total > 0 else 0.0
    conversion_rate = round(approved_count / actionable, 4) if actionable > 0 else 0.0

    severity_counts = dict(sorted(Counter(str(s.severity_tier) for s in signals).items()))
    bucket_counts = dict(sorted(Counter(str(s.bucket) for s in signals).items()))

    return SignalAnalyticsResponse(
        total_signals=total,
        actionable_count=actionable,
        actionability_rate=actionability_rate,
        target_actionability_rate=ACTIONABILITY_TARGET_RATE,
        meets_actionability_target=(actionability_rate >= ACTIONABILITY_TARGET_RATE),
        suppressed_by_fire_count=suppressed_fire,
        suppressed_by_dpdp_count=suppressed_dpdp,
        approved_outreach_count=max(0, approved_count),
        signal_to_meeting_rate=conversion_rate,
        by_severity_tier=severity_counts,
        by_bucket=bucket_counts,
    )

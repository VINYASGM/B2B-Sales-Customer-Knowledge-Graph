"""Phase 12 tests: deterministic Noisy-OR independence-weighted corroboration engine."""
from __future__ import annotations

from datetime import UTC, datetime

from app.er.corroboration import SourceObservation, compute_corroboration

NOW = datetime(2026, 12, 29, 9, 0, 0, tzinfo=UTC)


def test_independent_sources_boost_confidence() -> None:
    single = compute_corroboration(
        "entity:status",
        [SourceObservation("gstn", "active", 0.72, "2026-12-20")],
        now=NOW,
    )
    both = compute_corroboration(
        "entity:status",
        [
            SourceObservation("gstn", "active", 0.72, "2026-12-20"),
            SourceObservation("probe42", "active", 0.75, "2026-12-22"),
        ],
        now=NOW,
    )
    assert both.independent_source_count == 2
    assert both.corroborated_confidence > single.corroborated_confidence
    assert both.uncertainty_label == "high_confidence"


def test_mirror_family_does_not_double_count() -> None:
    one = compute_corroboration(
        "entity:cin",
        [SourceObservation("probe42", "U29100PN2018PTC176420", 0.75, "2026-12-20")],
        now=NOW,
    )
    mirror = compute_corroboration(
        "entity:cin",
        [
            SourceObservation("probe42", "U29100PN2018PTC176420", 0.75, "2026-12-20"),
            SourceObservation("mca_mirror", "U29100PN2018PTC176420", 0.75, "2026-12-21"),
            SourceObservation("tofler", "U29100PN2018PTC176420", 0.75, "2026-12-22"),
        ],
        now=NOW,
    )
    assert mirror.independent_source_count == 1
    assert abs(mirror.corroborated_confidence - one.corroborated_confidence) < 1e-6


def test_single_weak_source_flagged_uncertain() -> None:
    res = compute_corroboration(
        "expansion:rumor",
        [SourceObservation("unknown_trade_blog", "Line 4", 0.42, "2026-12-20")],
        now=NOW,
    )
    assert res.corroborated_confidence < 0.65
    assert res.uncertainty_label == "uncertain_single_weak"


def test_conflicting_sources_reduce_confidence_and_flag_disputed() -> None:
    res = compute_corroboration(
        "payment_terms",
        [
            SourceObservation("tally_prime", "Net 60", 0.85, "2026-12-20"),
            SourceObservation("hubspot", "Net 45", 0.80, "2026-12-19"),
        ],
        now=NOW,
    )
    assert res.has_disagreement is True
    assert res.uncertainty_label == "disputed"
    assert res.corroborated_confidence < 0.85


def test_unreachable_source_applies_penalty_without_raising() -> None:
    healthy = compute_corroboration(
        "tender:1",
        [SourceObservation("gem_public_tenders", "EV Servo Bid", 0.88, "2026-12-20")],
        now=NOW,
    )
    degraded = compute_corroboration(
        "tender:1",
        [SourceObservation("gem_public_tenders", "EV Servo Bid", 0.88, "2026-12-20")],
        unreachable_sources={"gem_public_tenders"},
        now=NOW,
    )
    assert degraded.degraded_by_missing_source is True
    assert degraded.corroborated_confidence < healthy.corroborated_confidence
    assert degraded.uncertainty_label == "degraded_stale"

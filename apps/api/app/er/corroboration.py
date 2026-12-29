"""Deterministic Noisy-OR independence-weighted claim corroboration engine."""
from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

from app.graph.contracts import CorroborationSummary, UncertaintyLabel
from app.graph.explanations import explain_corroboration

SOURCE_FAMILY_MAP: dict[str, str] = {
    "probe42": "mca",
    "mca": "mca",
    "mca_mirror": "mca",
    "tofler": "mca",
    "zaubacorp": "mca",
    "gstn": "gstn",
    "gst_mirror": "gstn",
    "gsp_sandbox": "gstn",
    "tally": "tally",
    "tally_prime": "tally",
    "gem": "public_tenders",
    "gem_public_tenders": "public_tenders",
    "cppp": "public_tenders",
    "dgft": "import_manifest",
    "dgft_import_manifest": "import_manifest",
    "icegate": "import_manifest",
    "careers": "careers",
    "company_careers_page": "careers",
}


@dataclass(frozen=True, slots=True)
class SourceObservation:
    source_name: str
    value: object
    weight: float
    observed_at: str
    source_family: str | None = None


def resolve_source_family(source_name: str, explicit_family: str | None = None) -> str:
    if explicit_family and explicit_family.strip():
        return explicit_family.strip().lower()
    cleaned = source_name.strip().lower()
    return SOURCE_FAMILY_MAP.get(cleaned, cleaned)


def _parse_obs_datetime(raw: str) -> datetime:
    text = raw.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    if len(text) == 10 and text[4] == "-" and text[7] == "-":
        return datetime.fromisoformat(f"{text}T00:00:00+00:00")
    dt = datetime.fromisoformat(text)
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


def _normalize_value(value: object) -> str:
    if value is None:
        return ""
    return " ".join(str(value).strip().lower().split())


def compute_corroboration(
    fact_key: str,
    observations: Sequence[SourceObservation],
    *,
    unreachable_sources: set[str] | None = None,
    source_penalties: Mapping[str, float] | None = None,
    stale_after_days: int = 90,
    now: datetime | None = None,
) -> CorroborationSummary:
    """Compute reproducible Noisy-OR corroboration, mirror dedup, conflict discount, and staleness decay."""
    ref_now = now or datetime.now(UTC)
    unreachable = {s.strip().lower() for s in (unreachable_sources or set()) if s}
    penalties = {k.strip().lower(): max(0.0, min(1.0, float(v))) for k, v in (source_penalties or {}).items()}

    if not observations:
        degraded = bool(unreachable)
        empty_label: UncertaintyLabel = "degraded_stale" if degraded else "unknown"
        return CorroborationSummary(
            fact_key=fact_key,
            sources=[],
            independent_source_count=0,
            base_confidence=0.0,
            corroborated_confidence=0.0,
            has_disagreement=False,
            degraded_by_missing_source=degraded,
            last_seen_at=ref_now.date().isoformat(),
            uncertainty_label=empty_label,
            explanation=explain_corroboration(
                fact_key=fact_key,
                independent_count=0,
                sources=(),
                total_observations=0,
                has_disagreement=False,
                stale_count=0,
                degraded_by_missing=degraded,
                effective_confidence=0.0,
                uncertainty_label=empty_label,
            ),
        )

    # Deduplicate non-independent mirror families per normalized value (keep max adjusted weight)
    by_value_family: dict[str, dict[str, float]] = defaultdict(dict)
    raw_weights_by_family: dict[str, float] = {}
    unique_sources: list[str] = []
    seen_sources: set[str] = set()
    latest_dt: datetime | None = None
    all_stale = True
    stale_count = 0
    degraded_by_missing = False

    for obs in observations:
        src_norm = obs.source_name.strip().lower()
        if src_norm not in seen_sources:
            seen_sources.add(src_norm)
            unique_sources.append(obs.source_name.strip())
        fam = resolve_source_family(obs.source_name, obs.source_family)
        val_key = _normalize_value(obs.value)

        base_w = max(0.0, min(0.99, float(obs.weight)))
        raw_weights_by_family[fam] = max(raw_weights_by_family.get(fam, 0.0), base_w)

        obs_dt = _parse_obs_datetime(obs.observed_at)
        if latest_dt is None or obs_dt > latest_dt:
            latest_dt = obs_dt
        age_days = max(0.0, (ref_now - obs_dt).total_seconds() / 86400.0)
        adj_w = base_w
        if age_days > stale_after_days:
            adj_w *= 0.70
            stale_count += 1
        else:
            all_stale = False

        if src_norm in unreachable or fam in unreachable:
            degraded_by_missing = True
            penalty_mult = 1.0 - penalties.get(src_norm, 0.35)
            adj_w *= max(0.1, penalty_mult)
        elif src_norm in penalties and penalties[src_norm] > 0.0:
            degraded_by_missing = True
            adj_w *= max(0.1, 1.0 - penalties[src_norm])

        adj_w = max(0.0, min(0.99, adj_w))
        if fam not in by_value_family[val_key] or adj_w > by_value_family[val_key][fam]:
            by_value_family[val_key][fam] = adj_w

    # Noisy-OR per normalized value across independent source families
    value_scores: list[tuple[str, float, int]] = []
    for val_key, fam_weights in by_value_family.items():
        comp = math.prod(1.0 - w for w in fam_weights.values())
        p_val = 1.0 - comp
        value_scores.append((val_key, p_val, len(fam_weights)))
    value_scores.sort(key=lambda item: (-item[1], -item[2], item[0]))

    leader_val, leader_prob, _leader_indep = value_scores[0]
    has_disagreement = len(value_scores) > 1
    if has_disagreement:
        runner_up_prob = value_scores[1][1]
        effective = leader_prob * (1.0 - 0.55 * runner_up_prob)
    else:
        effective = leader_prob

    # Also apply global degradation notice if an unreachable source was reported alongside healthy observations
    if unreachable and not degraded_by_missing:
        degraded_by_missing = True
        effective *= 0.85

    base_conf = round(max(raw_weights_by_family.values()) if raw_weights_by_family else 0.0, 4)
    effective = round(max(0.0, min(1.0, effective)), 4)

    independent_total = len(raw_weights_by_family)
    label: UncertaintyLabel
    if degraded_by_missing or all_stale:
        label = "degraded_stale"
    elif has_disagreement:
        label = "disputed"
    elif independent_total <= 1 and effective < 0.65:
        label = "uncertain_single_weak"
    elif effective >= 0.85:
        label = "high_confidence"
    elif effective >= 0.65:
        label = "moderate_confidence"
    else:
        label = "uncertain_single_weak"

    _ = leader_val  # kept explicit for clarity
    return CorroborationSummary(
        fact_key=fact_key,
        sources=unique_sources,
        independent_source_count=independent_total,
        base_confidence=base_conf,
        corroborated_confidence=effective,
        has_disagreement=has_disagreement,
        degraded_by_missing_source=degraded_by_missing,
        last_seen_at=(latest_dt or ref_now).date().isoformat(),
        uncertainty_label=label,
        explanation=explain_corroboration(
            fact_key=fact_key,
            independent_count=independent_total,
            sources=unique_sources,
            total_observations=len(observations),
            has_disagreement=has_disagreement,
            stale_count=stale_count,
            degraded_by_missing=degraded_by_missing,
            effective_confidence=effective,
            uncertainty_label=label,
        ),
    )

"""Centralized deterministic plain-English explanation builders for inferred facts and uncertainty."""
from __future__ import annotations

from collections.abc import Sequence


def explain_corroboration(
    *,
    fact_key: str,
    independent_count: int,
    sources: Sequence[str],
    total_observations: int,
    has_disagreement: bool,
    stale_count: int,
    degraded_by_missing: bool,
    effective_confidence: float,
    uncertainty_label: str,
) -> str:
    if total_observations == 0:
        if degraded_by_missing:
            return (
                f"No observations recorded for {fact_key}; source check is currently degraded/unreachable, "
                "so confidence is 0% (degraded_stale)."
            )
        return (
            f"No source observations recorded for {fact_key}; explicitly marked unknown "
            "with 0% confidence rather than guessing."
        )

    src_list = ", ".join(sources[:4])
    if len(sources) > 4:
        src_list += f" (+{len(sources) - 4} more)"
    mirror_note = (
        f" (deduplicated {total_observations} observations across {independent_count} independent source family/families)"
        if total_observations != independent_count
        else f" across {independent_count} independent source family/families"
    )
    parts = [f"Scored {effective_confidence * 100:.0f}% ({uncertainty_label.replace('_', ' ')}) for {fact_key} from {src_list}{mirror_note}."]
    if has_disagreement:
        parts.append("Conflicting independent values triggered a 55% runner-up disagreement discount.")
    if stale_count > 0:
        parts.append(f"{stale_count} observation(s) older than 90 days received a 30% staleness decay.")
    if degraded_by_missing:
        parts.append("Unreachable or degraded source penalty applied.")
    return " ".join(parts)


def explain_claim(
    *,
    label: str,
    value: str,
    source_label: str | None,
    confidence: float | None,
    stale_over_90d: bool,
    has_conflict: bool,
    is_inference: bool,
) -> str:
    kind = "Inferred" if is_inference else "Observed"
    src = source_label or "internal signal rules"
    conf_txt = f" ({confidence * 100:.0f}% confidence)" if confidence is not None else ""
    parts = [f"{kind} '{label}' as '{value}' using {src}{conf_txt}."]
    if has_conflict:
        parts.append("Conflicting source evidence exists; review proof before quoting.")
    if stale_over_90d:
        parts.append("Last verification is older than 90 days, lowering reliability.")
    return " ".join(parts)


def explain_next_need(
    *,
    product_category: str,
    evidence_pillars: Sequence[str],
    sources: Sequence[str],
    confidence: float,
    rationale: str,
    degraded: bool,
) -> str:
    pillars = ", ".join(p.replace("_", " ") for p in evidence_pillars) or "limited signals"
    src_txt = ", ".join(sources[:3]) or "internal records"
    text = (
        f"Suggested {product_category} at {confidence * 100:.0f}% confidence based on {pillars} "
        f"({src_txt}): {rationale}."
    )
    if degraded:
        text += " Confidence penalized because one or more upstream sources are degraded."
    return text


def explain_stage_and_industry(
    *,
    is_unknown: bool,
    buying_stage: str,
    inferred_industry: str,
    order_count: int,
    active_session_count: int,
    external_signal_count: int,
    cited_claim_count: int,
    max_signal_confidence: float,
    has_tender: bool,
    has_abandoned: bool,
    has_hiring: bool,
    has_import: bool,
    last_order_age: int | None,
    degraded: bool,
) -> tuple[str, str]:
    if is_unknown:
        reason = (
            "no orders, web sessions, external signals, or cited claims exist"
            if (order_count == 0 and active_session_count == 0 and external_signal_count == 0 and cited_claim_count == 0)
            else f"only weak single-source evidence exists (max confidence {max_signal_confidence * 100:.0f}% < 45%)"
        )
        msg = (
            f"Marked unknown because {reason}; refusing to guess stage or industry."
        )
        return msg, msg

    stage_reasons: list[str] = []
    if has_tender:
        stage_reasons.append("active public tender")
    if has_abandoned:
        stage_reasons.append("recent abandoned cart")
    if active_session_count > 0:
        stage_reasons.append(f"{active_session_count} active web session(s)")
    if has_hiring:
        stage_reasons.append("hiring signal")
    if has_import:
        stage_reasons.append("import manifest record")
    if last_order_age is not None:
        stage_reasons.append(f"last order {last_order_age}d ago")
    stage_txt = (
        f"Assigned stage '{buying_stage}' from deterministic rubric using "
        f"{', '.join(stage_reasons) or f'{order_count} order(s) / {cited_claim_count} cited claim(s)'}."
    )
    ind_txt = (
        f"Industry '{inferred_industry}' backed by {order_count} order(s), "
        f"{external_signal_count} external signal(s), and {cited_claim_count} cited claim(s)."
    )
    if degraded:
        stage_txt += " Adjusted for degraded/unreachable upstream source(s)."
        ind_txt += " Confidence reduced 15% due to unreachable source(s)."
    return stage_txt, ind_txt


def explain_lookalike(
    *,
    company_name: str,
    similarity_score: float,
    anchors: Sequence[str],
    hsn_count: int,
    cat_count: int,
    city: str,
    state: str,
    signal_count: int,
) -> str:
    anchor_txt = ", ".join(anchors[:2]) if anchors else "customer cohort"
    return (
        f"Matched {company_name} at {similarity_score * 100:.0f}% similarity against {anchor_txt} "
        f"using weighted overlap (HSN 35% [{hsn_count} code(s)], industry 30%, product category 25% "
        f"[{cat_count} cat(s)], geography 10% [{city}, {state}]) backed by {signal_count} public signal(s) "
        "and verified zero prior orders."
    )


def explain_readiness_coach(
    *,
    status: str,
    prompt_count: int,
    has_fire: bool,
    is_contested: bool,
    stale_count: int,
    conflict_count: int,
) -> str:
    if status != "ready":
        return (
            "No active fires, entity conflicts, stale contacts, source disagreements, or prior support events "
            "were found to ground objection prompts."
        )
    drivers: list[str] = []
    if has_fire:
        drivers.append("active operational fire")
    if is_contested:
        drivers.append("contested hierarchy rollup")
    if stale_count > 0:
        drivers.append(f"{stale_count} stale contact(s) >90d")
    if conflict_count > 0:
        drivers.append(f"{conflict_count} source conflict(s)")
    if not drivers:
        drivers.append("prior support history")
    return f"Generated {prompt_count} grounded objection prompt(s) strictly from observed {', '.join(drivers)}."

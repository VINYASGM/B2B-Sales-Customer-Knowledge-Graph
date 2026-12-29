"""FR-A7: Evidence-grounded pre-call objection & readiness coach (AI_INFERENCE + Art. 50)."""

from __future__ import annotations

from typing import Literal

from app.graph.contracts import AccountRecord, CamelModel, EpistemicKind
from app.graph.explanations import explain_readiness_coach


class ObjectionPrompt(CamelModel):
    topic: str
    evidence_basis: str
    suggested_response: str
    severity: Literal["high", "medium", "low"]
    explanation: str | None = None


class ReadinessCoachResponse(CamelModel):
    account_id: str
    status: Literal["ready", "insufficient_evidence"]
    objections: list[ObjectionPrompt]
    epistemic: EpistemicKind = EpistemicKind.AI_INFERENCE
    explanation: str | None = None
    disclosure: str = (
        "AI-generated draft rehearsal suggestions grounded strictly in observed records "
        "(EU AI Act Art. 50 disclosure). Human review required before external use."
    )


def build_readiness_coach(account: AccountRecord) -> ReadinessCoachResponse:
    """Distill grounded objection prompts from observed risks, conflicts, and gaps only."""
    prompts: list[ObjectionPrompt] = []

    if account.active_fire.has_fire:
        ticket = account.active_fire.ticket_id or "open ticket"
        summary = account.active_fire.summary or "Active support escalation"
        prompts.append(
            ObjectionPrompt(
                topic=f"Active Operational Fire ({ticket})",
                evidence_basis=summary,
                suggested_response=(
                    "Lead with resolution timeline and support owner handoff; hold commercial upsell."
                ),
                severity="high",
            )
        )

    if account.contested_cluster.is_contested:
        prompts.append(
            ObjectionPrompt(
                topic="Contested Entity Rollup",
                evidence_basis=account.contested_cluster.reason or "Hierarchy under review",
                suggested_response=(
                    "Do not quote rolled-up branch ARR until RevOps confirms entity boundaries."
                ),
                severity="high",
            )
        )

    stale_contacts = [s for s in account.stakeholders if s.stale_over_90d and not s.suppressed]
    if stale_contacts:
        names = ", ".join(s.name for s in stale_contacts[:3])
        prompts.append(
            ObjectionPrompt(
                topic="Stale Stakeholder Verification (>90d)",
                evidence_basis=f"Unverified contact(s): {names}",
                suggested_response=(
                    "Confirm current role and decision authority early in the call before pitching."
                ),
                severity="medium",
            )
        )

    conflicts = [p for p in account.provenance.values() if p.conflict_with is not None]
    for prov in conflicts[:2]:
        assert prov.conflict_with is not None
        prompts.append(
            ObjectionPrompt(
                topic=f"Source Conflict ({prov.source_label} vs {prov.conflict_with.source_label})",
                evidence_basis=f"'{prov.excerpt}' conflicts with '{prov.conflict_with.value}'",
                suggested_response="Verify authoritative figure directly with buyer during discovery.",
                severity="medium",
            )
        )

    for ev in account.timeline:
        if ev.category == "Support":
            prompts.append(
                ObjectionPrompt(
                    topic=f"Prior Support Event: {ev.title}",
                    evidence_basis=f"{ev.date}: {ev.summary}",
                    suggested_response="Acknowledge past issue and confirm stability before expanding scope.",
                    severity="low",
                )
            )
            if len(prompts) >= 6:
                break

    coach_status: Literal["ready", "insufficient_evidence"] = "ready" if prompts else "insufficient_evidence"
    return ReadinessCoachResponse(
        account_id=account.id,
        status=coach_status,
        objections=prompts,
        explanation=explain_readiness_coach(
            status=coach_status,
            prompt_count=len(prompts),
            has_fire=account.active_fire.has_fire,
            is_contested=account.contested_cluster.is_contested,
            stale_count=len(stale_contacts),
            conflict_count=len(conflicts),
        ),
    )

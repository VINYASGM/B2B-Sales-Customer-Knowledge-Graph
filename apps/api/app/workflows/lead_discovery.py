"""Workflow 3: ICP / technographic / sibling-division lead discovery gated by DPDP suppression."""

from __future__ import annotations

from collections.abc import Callable
from typing import cast

from app.compliance.suppression import BounceGateResult
from app.graph.contracts import (
    AccountRecord,
    CamelModel,
    EpistemicKind,
    Stakeholder,
    SuppressionChecker,
)


class DiscoveryCandidate(CamelModel):
    account_id: str
    account_name: str
    stakeholder_id: str
    stakeholder_name: str
    role: str
    match_reason: str
    epistemic: EpistemicKind
    provenance_id: str


class LeadDiscoveryResult(CamelModel):
    candidates: list[DiscoveryCandidate]
    suppressed_count: int
    minor_excluded_count: int
    bounce_gate_blocked: bool = False
    bounce_gate_reason: str | None = None
    predicted_bounce_rate: float = 0.0


def is_contact_eligible(
    person: Stakeholder,
    suppression_checker: SuppressionChecker | None,
) -> tuple[bool, str | None]:
    """Check DPDP minor exclusion and unified suppression / tombstone gate."""
    if person.is_minor_or_b2c_student:
        return False, "minor"
    if person.suppressed:
        return False, "suppressed"
    if suppression_checker is not None:
        blocked, _ = suppression_checker.is_suppressed(person.email)
        if blocked:
            return False, "suppressed"
    return True, None


class LeadDiscoveryWorkflow:
    """Finds authorized B2B buying-committee candidates while enforcing DPDP suppression."""

    def __init__(
        self,
        *,
        suppression_checker: SuppressionChecker | None = None,
        suppression_store: object | None = None,
        on_bounce_gate_block: Callable[[str], None] | None = None,
    ) -> None:
        self._suppression_checker = suppression_checker
        self._suppression_store = suppression_store
        self._on_bounce_gate_block = on_bounce_gate_block

    def discover(
        self,
        *,
        accounts: list[AccountRecord],
        icp_keywords: list[str] | None = None,
        technographic_keywords: list[str] | None = None,
        tenant_id: str | None = None,
        bounce_probability_by_email: dict[str, float] | None = None,
    ) -> LeadDiscoveryResult:
        icp = [k.lower() for k in (icp_keywords or []) if k.strip()]
        tech = [k.lower() for k in (technographic_keywords or []) if k.strip()]

        candidates: list[DiscoveryCandidate] = []
        candidate_emails: list[str] = []
        suppressed_count = 0
        minor_excluded_count = 0

        for acc in accounts:
            industry_lower = acc.industry.lower()
            claims_blob = " ".join(f"{c.label} {c.value}".lower() for c in acc.claims)

            if icp and not any(k in industry_lower for k in icp):
                continue
            if tech and not any(k in claims_blob for k in tech):
                continue

            reasons: list[str] = []
            if icp:
                reasons.append("ICP match")
            if tech:
                reasons.append("Technographic match")
            match_reason = " + ".join(reasons) if reasons else "Authorized sibling/account match"

            for person in acc.stakeholders:
                eligible, reason = is_contact_eligible(person, self._suppression_checker)
                if not eligible:
                    if reason == "minor":
                        minor_excluded_count += 1
                    else:
                        suppressed_count += 1
                    continue

                candidates.append(
                    DiscoveryCandidate(
                        account_id=acc.id,
                        account_name=acc.name,
                        stakeholder_id=person.id,
                        stakeholder_name=person.name,
                        role=person.role,
                        match_reason=match_reason,
                        epistemic=EpistemicKind.AI_INFERENCE,
                        provenance_id=person.provenance_id,
                    )
                )
                candidate_emails.append(person.email)

        if self._suppression_store is not None and candidate_emails:
            resolved_tenant = tenant_id or (accounts[0].tenant_id if accounts else "tenant-default")
            gate_fn = getattr(self._suppression_store, "evaluate_pre_send_bounce_gate", None)
            if callable(gate_fn):
                gate = cast(
                    BounceGateResult,
                    gate_fn(
                        tenant_id=resolved_tenant,
                        recipient_emails=candidate_emails,
                        bounce_probability_by_email=bounce_probability_by_email or {},
                        channel="lead_discovery",
                    ),
                )
                suppressed_count += len(gate.suppressed_recipients)
                if not gate.allowed:
                    if self._on_bounce_gate_block is not None:
                        self._on_bounce_gate_block(resolved_tenant)
                    return LeadDiscoveryResult(
                        candidates=[],
                        suppressed_count=suppressed_count,
                        minor_excluded_count=minor_excluded_count,
                        bounce_gate_blocked=True,
                        bounce_gate_reason=gate.reason,
                        predicted_bounce_rate=gate.predicted_bounce_rate,
                    )
                allowed_emails = set(gate.eligible_recipients)
                candidates = [
                    c for c, email in zip(candidates, candidate_emails, strict=True) if email in allowed_emails
                ]
                return LeadDiscoveryResult(
                    candidates=candidates,
                    suppressed_count=suppressed_count,
                    minor_excluded_count=minor_excluded_count,
                    bounce_gate_blocked=False,
                    bounce_gate_reason=gate.reason,
                    predicted_bounce_rate=gate.predicted_bounce_rate,
                )

        return LeadDiscoveryResult(
            candidates=candidates,
            suppressed_count=suppressed_count,
            minor_excluded_count=minor_excluded_count,
        )

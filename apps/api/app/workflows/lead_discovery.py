"""Workflow 3: ICP / technographic / sibling-division lead discovery gated by DPDP suppression."""

from __future__ import annotations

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

    def __init__(self, *, suppression_checker: SuppressionChecker | None = None) -> None:
        self._suppression_checker = suppression_checker

    def discover(
        self,
        *,
        accounts: list[AccountRecord],
        icp_keywords: list[str] | None = None,
        technographic_keywords: list[str] | None = None,
    ) -> LeadDiscoveryResult:
        icp = [k.lower() for k in (icp_keywords or []) if k.strip()]
        tech = [k.lower() for k in (technographic_keywords or []) if k.strip()]

        candidates: list[DiscoveryCandidate] = []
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

        return LeadDiscoveryResult(
            candidates=candidates,
            suppressed_count=suppressed_count,
            minor_excluded_count=minor_excluded_count,
        )

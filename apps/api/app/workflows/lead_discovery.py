"""Workflow 3: ICP/stakeholder discovery + public-record never-ordered lookalike lead discovery."""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from typing import cast

from pydantic import Field

from app.compliance.suppression import BounceGateResult
from app.er.normalizer import canonicalize_company_name
from app.graph.contracts import (
    AccountRecord,
    CamelModel,
    EpistemicKind,
    PublicProspectRecord,
    Stakeholder,
    SuppressionChecker,
)
from app.graph.explanations import explain_lookalike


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


class LookalikeEvidenceItem(CamelModel):
    signal_id: str
    signal_kind: str
    title: str
    source_label: str
    last_seen_at: str
    confidence: float = Field(ge=0.0, le=1.0)
    hsn_codes: list[str] = Field(default_factory=list)


class LookalikeLeadCandidate(CamelModel):
    prospect_id: str
    company_name: str
    legal_entity: str
    industry: str
    city: str
    district: str
    state: str
    pin_code: str
    gstin: str | None = None
    pan: str | None = None
    similarity_score: float = Field(ge=0.0, le=1.0)
    matched_customer_anchors: list[str] = Field(default_factory=list)
    evidence_reasons: list[LookalikeEvidenceItem] = Field(default_factory=list)
    product_categories: list[str] = Field(default_factory=list)
    hsn_codes: list[str] = Field(default_factory=list)
    never_ordered_verified: bool = True
    order_count: int = 0
    last_seen_at: str
    epistemic: EpistemicKind = EpistemicKind.AI_INFERENCE
    explanation: str | None = None


class PublicLeadDiscoveryResult(CamelModel):
    leads: list[LookalikeLeadCandidate]
    total_prospects_evaluated: int
    excluded_existing_or_ordered: int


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


_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _tokens(text: str) -> set[str]:
    return {t for t in _TOKEN_RE.findall(text.lower()) if len(t) > 1 and t not in {"and", "pvt", "ltd", "the", "of"}}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _account_hsn_prefixes(acc: AccountRecord) -> set[str]:
    prefixes: set[str] = set()
    for order in acc.orders:
        for li in order.line_items:
            if len(li.hsn_code) >= 4:
                prefixes.add(li.hsn_code[:4])
    for sig in acc.external_signals:
        for h in sig.hsn_codes:
            if len(h) >= 4:
                prefixes.add(h[:4])
    return prefixes


def _account_categories(acc: AccountRecord) -> set[str]:
    cats = {c.strip().lower() for c in acc.product_categories if c and c.strip()}
    for order in acc.orders:
        for li in order.line_items:
            cats.add(li.product_category.strip().lower())
    return cats


def discover_public_lookalikes(
    existing_accounts: Sequence[AccountRecord],
    prospects: Sequence[PublicProspectRecord],
    *,
    top_k: int = 10,
    industry: str | None = None,
    pin_prefix: str | None = None,
    min_similarity: float = 0.15,
) -> PublicLeadDiscoveryResult:
    """Rank never-ordered public-record companies resembling existing customers."""
    existing_pans = {a.hierarchy.pan.strip().upper() for a in existing_accounts if a.hierarchy.pan and a.hierarchy.pan != "PENDING"}
    existing_gstins = {a.hierarchy.gstin.strip().upper() for a in existing_accounts if a.hierarchy.gstin}
    existing_cins = {a.hierarchy.cin.strip().upper() for a in existing_accounts if a.hierarchy.cin}
    existing_names = {canonicalize_company_name(a.name).core_name for a in existing_accounts if a.name}

    # Build cohort feature maps for top existing customers
    cohort = sorted(
        existing_accounts,
        key=lambda a: (sum(o.total_value_inr for o in a.orders), a.arr_inr_lakhs),
        reverse=True,
    )
    cohort_features = [
        (
            acc,
            _tokens(acc.industry),
            _account_hsn_prefixes(acc),
            _account_categories(acc),
            acc.addresses[0].state_code if acc.addresses else (acc.hierarchy.gstin[:2] if len(acc.hierarchy.gstin) >= 2 else ""),
            acc.addresses[0].city.lower() if acc.addresses else acc.region.split(",")[0].strip().lower(),
        )
        for acc in cohort
    ]

    leads: list[LookalikeLeadCandidate] = []
    excluded = 0

    ind_filter = industry.strip().lower() if industry and industry.strip() else None
    pin_filter = pin_prefix.strip().rstrip("*") if pin_prefix and pin_prefix.strip() else None

    for prospect in prospects:
        # Hard invariant: strictly never ordered and zero overlap with existing customers
        norm_name = canonicalize_company_name(prospect.company_name).core_name
        if (
            prospect.order_count > 0
            or (prospect.pan and prospect.pan.strip().upper() in existing_pans)
            or (prospect.gstin and prospect.gstin.strip().upper() in existing_gstins)
            or (prospect.cin and prospect.cin.strip().upper() in existing_cins)
            or (norm_name and norm_name in existing_names)
        ):
            excluded += 1
            continue

        if ind_filter and ind_filter not in prospect.industry.lower():
            continue
        if pin_filter and not prospect.address.pin_code.startswith(pin_filter):
            continue

        p_ind_toks = _tokens(prospect.industry)
        p_hsns = {h[:4] for h in prospect.hsn_codes if len(h) >= 4}
        for sig in prospect.external_signals:
            p_hsns.update(h[:4] for h in sig.hsn_codes if len(h) >= 4)
        p_cats = {c.strip().lower() for c in prospect.product_categories if c and c.strip()}
        for sig in prospect.external_signals:
            p_cats.update(c.strip().lower() for c in sig.product_categories if c and c.strip())

        best_score = 0.0
        scored_anchors: list[tuple[float, str]] = []
        for acc, c_ind, c_hsn, c_cat, c_state, c_city in cohort_features:
            ind_sim = _jaccard(p_ind_toks, c_ind)
            hsn_sim = _jaccard(p_hsns, c_hsn) if (p_hsns and c_hsn) else 0.0
            cat_sim = _jaccard(p_cats, c_cat) if (p_cats and c_cat) else 0.0
            if prospect.address.city.lower() == c_city:
                geo_sim = 1.0
            elif prospect.address.state_code == c_state:
                geo_sim = 0.65
            else:
                geo_sim = 0.0
            sim = (0.30 * ind_sim) + (0.35 * hsn_sim) + (0.25 * cat_sim) + (0.10 * geo_sim)
            best_score = max(best_score, sim)
            if sim >= min_similarity:
                scored_anchors.append((sim, acc.name))

        similarity_score = round(min(1.0, best_score), 4)
        if similarity_score < min_similarity:
            continue
        scored_anchors.sort(key=lambda item: -item[0])

        evidence = [
            LookalikeEvidenceItem(
                signal_id=sig.id,
                signal_kind=sig.signal_kind,
                title=sig.title,
                source_label=sig.source_label,
                last_seen_at=sig.last_seen_at,
                confidence=round(sig.source_weight, 4),
                hsn_codes=sig.hsn_codes,
            )
            for sig in sorted(prospect.external_signals, key=lambda s: s.last_seen_at, reverse=True)
        ]

        anchors = [name for _, name in scored_anchors[:3]]
        leads.append(
            LookalikeLeadCandidate(
                prospect_id=prospect.id,
                company_name=prospect.company_name,
                legal_entity=prospect.legal_entity,
                industry=prospect.industry,
                city=prospect.address.city,
                district=prospect.address.district,
                state=prospect.address.state,
                pin_code=prospect.address.pin_code,
                gstin=prospect.gstin,
                pan=prospect.pan,
                similarity_score=similarity_score,
                matched_customer_anchors=anchors,
                evidence_reasons=evidence,
                product_categories=prospect.product_categories,
                hsn_codes=prospect.hsn_codes,
                never_ordered_verified=True,
                order_count=0,
                last_seen_at=prospect.last_seen_at,
                explanation=explain_lookalike(
                    company_name=prospect.company_name,
                    similarity_score=similarity_score,
                    anchors=anchors,
                    hsn_count=len(p_hsns),
                    cat_count=len(p_cats),
                    city=prospect.address.city,
                    state=prospect.address.state,
                    signal_count=len(evidence),
                ),
            )
        )

    leads.sort(key=lambda item: (-item.similarity_score, item.company_name))
    return PublicLeadDiscoveryResult(
        leads=leads[: max(1, top_k)],
        total_prospects_evaluated=len(prospects),
        excluded_existing_or_ordered=excluded,
    )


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

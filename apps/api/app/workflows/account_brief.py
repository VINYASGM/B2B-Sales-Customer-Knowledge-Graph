"""Workflow 1: <=1.0s hybrid Account Briefs with PROV-O citations, lookup, and Active Fire breaker."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Awaitable, Callable, Mapping, Sequence
from datetime import UTC, datetime
from typing import Literal

from pydantic import Field

from app.er.corroboration import SourceObservation, compute_corroboration
from app.er.normalizer import extract_email_domain, normalize_indian_phone
from app.graph.contracts import (
    AccountRecord,
    AuthContext,
    CamelModel,
    CheckCoverageState,
    ClaimItem,
    CoverageCheck,
    CustomEntityRecord,
    EpistemicKind,
    GraphNodeData,
)
from app.graph.explanations import explain_claim
from app.graph.ppr import run_personalized_pagerank
from app.workflows.llm_router import LlmRouter, ModelTier
from app.workflows.next_need_signals import infer_account_next_needs

_COVERAGE_LABELS: dict[CheckCoverageState, str] = {
    CheckCoverageState.VERIFIED: "Verified",
    CheckCoverageState.CHECKED_NONE_FOUND: "Checked — None Found",
    CheckCoverageState.NOT_CHECKED: "Not Checked",
}

LookupMatchField = Literal["gstin", "pan", "cin", "email_domain", "phone", "name"]


class AccountLookupHit(CamelModel):
    account_id: str
    account_name: str
    matched_by: LookupMatchField
    matched_value: str
    score: float
    region: str
    gstin: str
    active_fire: bool
    order_count: int = 0
    total_order_value_inr: float = 0.0
    buying_stage: str | None = None


class AccountBriefPayload(CamelModel):
    account_id: str
    account_name: str
    resolution_version: int
    active_fire_banner: str | None = None
    upsell_suppressed: bool = False
    contested_banner: str | None = None
    cited_claims: list[ClaimItem]
    raw_text_evidence: list[str]
    subgraph_nodes: list[GraphNodeData]
    ppr_scores: dict[str, float]
    public_evidence_summary: str | None = None
    public_evidence_degraded: bool = False
    insufficient_evidence: bool = False
    disclosures: dict[str, str]
    who_and_where: dict[str, object] | None = None
    purchase_history: dict[str, object] | None = None
    browsing_activity: dict[str, object] | None = None
    public_projects: list[dict[str, object]] = Field(default_factory=list)
    what_to_pitch: dict[str, object] | None = None
    degraded_sources: list[str] = Field(default_factory=list)
    custom_records: list[dict[str, object]] = Field(default_factory=list)


def _filter_cited_claims(account: AccountRecord) -> list[ClaimItem]:
    enriched: list[ClaimItem] = []
    for c in account.claims:
        prov = account.provenance.get(c.provenance_id)
        if prov is None:
            continue
        if c.epistemic == EpistemicKind.AI_INFERENCE and not c.explanation:
            c = c.model_copy(
                update={
                    "explanation": explain_claim(
                        label=c.label,
                        value=c.value,
                        source_label=prov.source_label,
                        confidence=prov.confidence,
                        stale_over_90d=c.stale_over_90d,
                        has_conflict=prov.conflict_with is not None,
                        is_inference=True,
                    )
                }
            )
        enriched.append(c)
    return enriched


def _build_disclosures(
    coverage_checks: list[CoverageCheck],
    *,
    insufficient_evidence: bool,
) -> dict[str, str]:
    disclosures = {chk.source: _COVERAGE_LABELS[chk.state] for chk in coverage_checks}
    if insufficient_evidence:
        disclosures["Evidence Summary"] = "Insufficient Evidence"
    return disclosures


def _digits_only(value: str) -> str:
    return re.sub(r"\D+", "", value)


def match_accounts_by_lookup(
    accounts: Sequence[AccountRecord],
    query: str,
) -> list[AccountLookupHit]:
    """Match accounts by GSTIN/PAN/CIN, email or email domain, normalized Indian phone, or company name."""
    raw = query.strip()
    if not raw:
        return [
            AccountLookupHit(
                account_id=a.id,
                account_name=a.name,
                matched_by="name",
                matched_value=a.name,
                score=1.0,
                region=a.region,
                gstin=a.hierarchy.gstin,
                active_fire=a.active_fire.has_fire,
                order_count=len(a.orders),
                total_order_value_inr=round(sum(o.total_value_inr for o in a.orders), 2),
                buying_stage=a.buying_stage,
            )
            for a in accounts
        ]

    q_lower = raw.lower()
    q_alnum = re.sub(r"[\s-]+", "", raw).upper()
    q_dom = extract_email_domain(raw)
    q_phone = normalize_indian_phone(raw)
    q_digits = _digits_only(raw)
    q_last10 = q_digits[-10:] if len(q_digits) >= 10 else ""

    hits: list[AccountLookupHit] = []
    for acc in accounts:
        matched_by: LookupMatchField | None = None
        matched_value = ""
        score = 0.0

        # 1. Statutory exact/prefix match: GSTIN, PAN, CIN
        gstins = {acc.hierarchy.gstin.upper(), *(o.invoice_gstin.upper() for o in acc.orders)}
        if len(q_alnum) >= 10 and any(q_alnum == g or q_alnum in g for g in gstins):
            exact_g = next((g for g in gstins if q_alnum == g or q_alnum in g), acc.hierarchy.gstin)
            matched_by, matched_value, score = "gstin", exact_g, 1.0
        elif acc.hierarchy.pan and len(q_alnum) >= 6 and q_alnum == acc.hierarchy.pan.upper():
            matched_by, matched_value, score = "pan", acc.hierarchy.pan, 0.99
        elif acc.hierarchy.cin and len(q_alnum) >= 7 and q_alnum in acc.hierarchy.cin.upper():
            matched_by, matched_value, score = "cin", acc.hierarchy.cin, 0.98

        # 2. Email or email domain match (never matching generic webmail domains unless full email)
        if matched_by is None:
            domains = {
                *(d.lower() for d in acc.email_domains if d),
                *(
                    dom
                    for s in acc.stakeholders
                    if not s.suppressed and (dom := extract_email_domain(s.email))
                ),
                *(d.email_domain.lower() for d in acc.devices if not d.erased and d.email_domain),
            }
            if (
                q_dom
                and q_dom not in {"gmail.com", "yahoo.com", "yahoo.co.in", "outlook.com"}
                and q_dom in domains
            ):
                matched_by, matched_value, score = "email_domain", q_dom, 0.96
            if matched_by is None and "@" in q_lower:
                stk_match = next(
                    (s.email for s in acc.stakeholders if not s.suppressed and s.email.lower() == q_lower),
                    None,
                )
                dev_match = next(
                    (d.email for d in acc.devices if not d.erased and d.email and d.email.lower() == q_lower),
                    None,
                )
                if stk_match or dev_match:
                    matched_by, matched_value, score = "email_domain", stk_match or dev_match or q_lower, 0.97

        # 3. Phone match (normalized +91 E.164 or trailing 10 digits)
        if matched_by is None and (q_phone.is_valid or len(q_last10) == 10):
            target_e164 = q_phone.e164 if q_phone.is_valid else None
            acc_phones: list[str] = [
                *acc.phones,
                *(s.phone for s in acc.stakeholders if not s.suppressed and s.phone),
                *(d.phone for d in acc.devices if not d.erased and d.phone),
            ]
            for raw_ph in acc_phones:
                norm_ph = normalize_indian_phone(raw_ph)
                ph_digits = _digits_only(raw_ph)
                if (target_e164 and norm_ph.is_valid and norm_ph.e164 == target_e164) or (
                    q_last10 and ph_digits.endswith(q_last10)
                ):
                    matched_by = "phone"
                    matched_value = norm_ph.e164 or raw_ph
                    score = 0.95
                    break

        # 4. Company / Legal entity / Trade name / City / PIN match
        if matched_by is None:
            names = [acc.name, acc.hierarchy.legal_entity, acc.trade_name or "", acc.hierarchy.commercial_group]
            if any(q_lower in nm.lower() for nm in names if nm):
                matched_by = "name"
                matched_value = acc.name
                score = 0.92 if q_lower == acc.name.lower() else 0.85
            elif any(q_lower in a.pin_code for a in acc.addresses) or q_lower in acc.region.lower():
                matched_by = "name"
                matched_value = acc.region
                score = 0.72

        if matched_by is not None:
            hits.append(
                AccountLookupHit(
                    account_id=acc.id,
                    account_name=acc.name,
                    matched_by=matched_by,
                    matched_value=matched_value,
                    score=score,
                    region=acc.region,
                    gstin=acc.hierarchy.gstin,
                    active_fire=acc.active_fire.has_fire,
                    order_count=len(acc.orders),
                    total_order_value_inr=round(sum(o.total_value_inr for o in acc.orders), 2),
                    buying_stage=acc.buying_stage,
                )
            )

    hits.sort(key=lambda h: (-h.score, -h.total_order_value_inr, h.account_name))
    return hits


def _build_purchase_history(account: AccountRecord) -> dict[str, object]:
    orders_sorted = sorted(account.orders, key=lambda o: o.order_date, reverse=True)
    hsn_counter: Counter[str] = Counter()
    cat_counter: Counter[str] = Counter()
    total_value = 0.0
    for order in orders_sorted:
        total_value += order.total_value_inr
        for li in order.line_items:
            hsn_counter[li.hsn_code] += li.quantity
            cat_counter[li.product_category] += li.quantity
    return {
        "totalOrders": len(orders_sorted),
        "totalValueInr": round(total_value, 2),
        "lastOrderDate": orders_sorted[0].order_date if orders_sorted else None,
        "topHsnCodes": [h for h, _ in hsn_counter.most_common(5)],
        "topCategories": [c for c, _ in cat_counter.most_common(5)],
        "recentOrders": [o.model_dump(by_alias=True) for o in orders_sorted[:6]],
    }


def _build_browsing_activity(account: AccountRecord) -> dict[str, object]:
    sessions = sorted(
        [s for s in account.web_sessions if not s.erased],
        key=lambda s: s.started_at,
        reverse=True,
    )
    erased_count = sum(1 for s in account.web_sessions if s.erased)
    total_time_sec = sum(s.time_on_site_sec for s in sessions)
    searches: list[str] = []
    abandoned_carts: list[dict[str, object]] = []
    cats: Counter[str] = Counter()
    for sess in sessions:
        cats.update(sess.categories_viewed)
        for q in sess.searches:
            if q not in searches:
                searches.append(q)
        for ev in sess.cart_events:
            if ev.action == "abandon":
                abandoned_carts.append(ev.model_dump(by_alias=True))
    return {
        "sessionCount": len(sessions),
        "erasedSessionCount": erased_count,
        "totalTimeOnSiteSec": total_time_sec,
        "topCategoriesViewed": [c for c, _ in cats.most_common(5)],
        "recentSearches": searches[:6],
        "abandonedCarts": abandoned_carts[:5],
        "lastObservedAt": sessions[0].started_at if sessions else None,
        "recentSessions": [s.model_dump(by_alias=True) for s in sessions[:5]],
        "epistemic": "OBSERVED_FACT",
    }


def _build_public_projects(
    account: AccountRecord,
    *,
    unreachable_sources: set[str],
    source_penalties: Mapping[str, float],
    now: datetime,
) -> list[dict[str, object]]:
    # Group external signals by signal_kind for corroboration summary
    by_kind: dict[str, list[SourceObservation]] = {}
    for sig in account.external_signals:
        by_kind.setdefault(sig.signal_kind, []).append(
            SourceObservation(
                source_name=sig.source_label,
                value=sig.title,
                weight=sig.source_weight,
                observed_at=sig.last_seen_at,
            )
        )
    out: list[dict[str, object]] = []
    for sig in sorted(account.external_signals, key=lambda s: s.last_seen_at, reverse=True):
        obs = by_kind.get(sig.signal_kind, [])
        # Include cross-observations matching same category/kind so corroboration reflects source health
        same_obs = [
            o for o in obs if o.source_name.lower() == sig.source_label.lower() and o.value == sig.title
        ] or obs
        corr = compute_corroboration(
            f"signal:{sig.id}",
            same_obs,
            unreachable_sources=unreachable_sources,
            source_penalties=source_penalties,
            now=now,
        )
        out.append(
            {
                **sig.model_dump(by_alias=True),
                "corroboration": corr.model_dump(by_alias=True),
            }
        )
    return out


class AccountBriefWorkflow:
    """Synthesizes evidence-backed briefs combining pruned PPR graph walks and raw text evidence."""

    def __init__(
        self,
        *,
        public_enricher: Callable[[str], Awaitable[str]] | None = None,
        llm_router: LlmRouter | None = None,
    ) -> None:
        self._public_enricher = public_enricher
        self._llm_router = llm_router

    async def build_brief(
        self,
        *,
        account: AccountRecord,
        auth: AuthContext,
        raw_text_hits: list[str] | None = None,
        cached_public_snapshot: str | None = None,
        max_hops: int = 2,
        unreachable_sources: set[str] | None = None,
        source_penalties: Mapping[str, float] | None = None,
        peer_accounts: Sequence[AccountRecord] = (),
        custom_entities: Sequence[CustomEntityRecord] = (),
        now: datetime | None = None,
    ) -> AccountBriefPayload:
        ref_now = now or datetime.now(UTC)
        unreach = {s.strip().lower() for s in (unreachable_sources or set()) if s}
        penalties = dict(source_penalties or {})

        seed_ids = [n.id for n in account.graph_nodes if n.hop == 0]
        if not seed_ids and account.graph_nodes:
            seed_ids = [account.graph_nodes[0].id]

        ppr = run_personalized_pagerank(
            nodes=account.graph_nodes,
            edges=account.graph_edges,
            seed_ids=seed_ids,
            auth=auth,
            max_hops=1 if max_hops == 1 else 2,
            max_nodes=25,
        )

        cited_claims = _filter_cited_claims(account)
        insufficient = len(cited_claims) == 0 and len(account.orders) == 0 and len(account.external_signals) == 0

        fire_banner: str | None = None
        upsell_suppressed = False
        if account.active_fire.has_fire:
            ticket = account.active_fire.ticket_id or "OPEN-ESCALATION"
            summary = account.active_fire.summary or "Active operational escalation"
            fire_banner = f"Active Operational Fire ({ticket}): {summary}"
            upsell_suppressed = True

        contested_banner = (
            "Under Resolution Review — Unverified Rollup"
            if account.contested_cluster.is_contested
            else None
        )

        public_summary = cached_public_snapshot
        public_degraded = bool(unreach)
        if self._public_enricher is not None:
            try:
                public_summary = await self._public_enricher(account.id)
            except Exception:  # noqa: BLE001 — degrade gracefully to cached snapshot on failure
                public_degraded = True
                public_summary = cached_public_snapshot
        elif self._llm_router is not None:
            prompt = (
                f"Summarize verified account signals for {account.name} "
                f"({len(cited_claims)} cited claims; fire={bool(fire_banner)})."
            )
            try:
                llm_resp = await self._llm_router.generate(
                    tenant_id=auth.tenant_id,
                    tier=ModelTier.SYNTHESIS,
                    prompt=prompt,
                    cache_key=f"brief:{account.id}:{account.contested_cluster.resolution_version}",
                )
                public_summary = llm_resp.text
            except Exception:  # noqa: BLE001 — degrade gracefully to cached snapshot on failure
                public_degraded = True
                public_summary = cached_public_snapshot

        disclosures = _build_disclosures(
            account.coverage_checks,
            insufficient_evidence=insufficient,
        )

        degraded_sources = sorted(unreach)
        public_projects = _build_public_projects(
            account,
            unreachable_sources=unreach,
            source_penalties=penalties,
            now=ref_now,
        )
        for proj in public_projects:
            corr = proj.get("corroboration")
            if isinstance(corr, dict) and corr.get("degradedByMissingSource"):
                src_lbl = str(proj.get("sourceLabel") or "")
                if src_lbl and src_lbl.lower() not in degraded_sources:
                    degraded_sources.append(src_lbl.lower())

        need_inf = infer_account_next_needs(
            account,
            peer_accounts or [account],
            unreachable_sources=unreach,
            source_penalties=penalties,
            now=ref_now,
        )

        who_and_where: dict[str, object] = {
            "legalEntity": account.hierarchy.legal_entity,
            "commercialGroup": account.hierarchy.commercial_group,
            "pan": account.hierarchy.pan,
            "cin": account.hierarchy.cin,
            "gstin": account.hierarchy.gstin,
            "region": account.region,
            "industry": account.industry,
            "owner": account.owner,
            "emailDomains": account.email_domains,
            "phones": account.phones,
            "addresses": [a.model_dump(by_alias=True) for a in account.addresses],
            "contacts": [
                s.model_dump(by_alias=True)
                for s in account.stakeholders
                if not s.suppressed and not s.is_minor_or_b2c_student
            ],
        }
        purchase_history = _build_purchase_history(account)
        browsing_activity = _build_browsing_activity(account)
        pitch_status = (
            "suppressed_by_fire"
            if upsell_suppressed
            else ("unknown" if need_inf.uncertainty_label == "unknown" else "ready")
        )
        what_to_pitch: dict[str, object] = {
            "status": pitch_status,
            "suppressedByFire": upsell_suppressed,
            "buyingStage": need_inf.buying_stage,
            "projectActivity": need_inf.project_activity,
            "inferredIndustry": need_inf.inferred_industry,
            "inferredIndustryConfidence": need_inf.inferred_industry_confidence,
            "uncertaintyLabel": need_inf.uncertainty_label,
            "stageExplanation": need_inf.stage_explanation,
            "industryExplanation": need_inf.industry_explanation,
            "explanation": need_inf.stage_explanation,
            "likelyNextNeeds": [] if upsell_suppressed else [n.model_dump(by_alias=True) for n in need_inf.likely_next_needs],
            "degraded": need_inf.degraded,
            "epistemic": "AI_INFERENCE",
        }

        return AccountBriefPayload(
            account_id=account.id,
            account_name=account.name,
            resolution_version=account.contested_cluster.resolution_version,
            active_fire_banner=fire_banner,
            upsell_suppressed=upsell_suppressed,
            contested_banner=contested_banner,
            cited_claims=cited_claims,
            raw_text_evidence=list(raw_text_hits or []),
            subgraph_nodes=ppr.nodes,
            ppr_scores=ppr.scores,
            public_evidence_summary=public_summary,
            public_evidence_degraded=public_degraded,
            insufficient_evidence=insufficient,
            disclosures=disclosures,
            who_and_where=who_and_where,
            purchase_history=purchase_history,
            browsing_activity=browsing_activity,
            public_projects=public_projects,
            what_to_pitch=what_to_pitch,
            degraded_sources=degraded_sources,
            custom_records=[c.model_dump(by_alias=True) for c in custom_entities],
        )

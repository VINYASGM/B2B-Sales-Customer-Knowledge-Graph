"""Workflow 4: Next-Need Signals inference + routing, dedup, burn budgets, and fire/DPDP suppression."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime

from pydantic import Field

from app.er.corroboration import SourceObservation, compute_corroboration
from app.graph.contracts import AccountRecord, CamelModel, EpistemicKind, SignalItem

_TIER_PRIORITY: dict[str, int] = {
    "critical_push": 0,
    "daily_digest": 1,
    "weekly_review": 2,
}

_TOK_RE = re.compile(r"[a-z0-9]+")


class NextNeedItem(CamelModel):
    product_category: str
    rationale: str
    confidence: float = Field(ge=0.0, le=1.0)
    epistemic: EpistemicKind = EpistemicKind.AI_INFERENCE
    evidence_ids: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    evidence_pillars: list[str] = Field(default_factory=list)
    degraded: bool = False


class AccountNeedInference(CamelModel):
    account_id: str
    account_name: str
    inferred_industry: str
    inferred_industry_confidence: float = Field(ge=0.0, le=1.0)
    project_activity: str
    buying_stage: str
    likely_next_needs: list[NextNeedItem] = Field(default_factory=list)
    evidence_pillars_used: list[str] = Field(default_factory=list)
    degraded: bool = False
    suppressed_by_fire: bool = False


def _ordered_categories(acc: AccountRecord) -> set[str]:
    cats = set()
    for o in acc.orders:
        for li in o.line_items:
            cats.add(li.product_category)
    return cats


def _ordered_hsn_prefixes(acc: AccountRecord) -> set[str]:
    return {li.hsn_code[:4] for o in acc.orders for li in o.line_items if len(li.hsn_code) >= 4}


def _industry_tokens(text: str) -> set[str]:
    return {t for t in _TOK_RE.findall(text.lower()) if len(t) > 2}


def _days_since(iso_date_or_ts: str | None, ref_now: datetime) -> int | None:
    if not iso_date_or_ts:
        return None
    raw = iso_date_or_ts.strip()[:10]
    try:
        dt = datetime.fromisoformat(f"{raw}T00:00:00+00:00")
    except ValueError:
        return None
    return max(0, (ref_now.date() - dt.date()).days)


def infer_account_next_needs(
    account: AccountRecord,
    peer_accounts: Sequence[AccountRecord],
    *,
    unreachable_sources: set[str] | None = None,
    source_penalties: Mapping[str, float] | None = None,
    now: datetime | None = None,
) -> AccountNeedInference:
    """Combine own order/browsing history, similar-customer patterns, and corroborated external signals."""
    ref_now = now or datetime.now(UTC)
    unreach = {s.strip().lower() for s in (unreachable_sources or set()) if s}
    penalties = dict(source_penalties or {})

    own_cats = _ordered_categories(account)
    own_hsns = _ordered_hsn_prefixes(account)
    own_ind_toks = _industry_tokens(account.industry)

    # Pillar 1: Own history (orders + recent web session searches / abandoned carts)
    recent_abandoned: dict[str, list[str]] = defaultdict(list)
    recent_browsed: Counter[str] = Counter()
    recent_session_seen = False
    for sess in account.web_sessions:
        if sess.erased:
            continue
        age = _days_since(sess.started_at, ref_now)
        if age is not None and age <= 60:
            recent_session_seen = True
            recent_browsed.update(sess.categories_viewed)
            for ev in sess.cart_events:
                if ev.action == "abandon" and ev.product_category:
                    recent_abandoned[ev.product_category].append(sess.id)

    order_dates = sorted((o.order_date for o in account.orders), reverse=True)
    last_order_age = _days_since(order_dates[0], ref_now) if order_dates else None

    # Pillar 2: Similar-customer peer cohort (>= 2 peers sharing industry or HSN prefix)
    peer_cat_accounts: dict[str, list[str]] = defaultdict(list)
    for peer in peer_accounts:
        if peer.id == account.id:
            continue
        shared_ind = bool(own_ind_toks & _industry_tokens(peer.industry))
        shared_hsn = bool(own_hsns & _ordered_hsn_prefixes(peer))
        if shared_ind or shared_hsn:
            for pcat in _ordered_categories(peer) | set(peer.product_categories):
                if pcat not in own_cats:
                    peer_cat_accounts[pcat].append(peer.id)

    # Pillar 3: Corroborated external signals (imports, tenders, hiring)
    ext_by_cat: dict[str, list[SourceObservation]] = defaultdict(list)
    ext_ids_by_cat: dict[str, list[str]] = defaultdict(list)
    has_tender = False
    has_hiring = False
    has_import = False
    for sig in account.external_signals:
        if sig.signal_kind == "tender":
            has_tender = True
        elif sig.signal_kind == "hiring":
            has_hiring = True
        elif sig.signal_kind == "import_record":
            has_import = True
        for cat in sig.product_categories:
            ext_by_cat[cat].append(
                SourceObservation(
                    source_name=sig.source_label,
                    value=cat,
                    weight=sig.source_weight,
                    observed_at=sig.last_seen_at,
                )
            )
            ext_ids_by_cat[cat].append(sig.provenance_id)

    # Deterministic buying-stage rubric
    if (has_tender or recent_abandoned) and recent_session_seen:
        buying_stage = "Active Project"
    elif has_hiring and len(account.orders) >= 2:
        buying_stage = "Expansion"
    elif last_order_age is not None and last_order_age > 120:
        buying_stage = "Renewal Risk"
    elif recent_session_seen or has_import:
        buying_stage = "Evaluation"
    else:
        buying_stage = "Awareness"

    activity_bits: list[str] = []
    if has_tender:
        activity_bits.append("active public tender")
    if has_hiring:
        activity_bits.append("company hiring signal")
    if has_import:
        activity_bits.append("repeat HSN import records")
    if recent_abandoned:
        activity_bits.append(f"{sum(len(v) for v in recent_abandoned.values())} recent abandoned cart(s)")
    if not activity_bits:
        activity_bits.append("routine evaluation & order cadence")
    project_activity = ", ".join(activity_bits).capitalize()

    candidate_cats = sorted(
        set(recent_abandoned.keys())
        | set(peer_cat_accounts.keys())
        | set(ext_by_cat.keys())
        | {k for k, _ in recent_browsed.most_common(3)}
    )

    needs: list[NextNeedItem] = []
    pillars_global: set[str] = set()
    any_degraded = bool(unreach)

    for cat in candidate_cats:
        obs: list[SourceObservation] = []
        ev_ids: list[str] = []
        pillars: list[str] = []
        rationale_parts: list[str] = []

        if cat in recent_abandoned:
            pillars.append("own_history")
            ev_ids.extend(recent_abandoned[cat][:2])
            obs.append(
                SourceObservation(
                    source_name="web_sessions",
                    value=cat,
                    weight=0.78,
                    observed_at=ref_now.date().isoformat(),
                )
            )
            rationale_parts.append(f"abandoned cart interest ({len(recent_abandoned[cat])}x)")
        elif recent_browsed.get(cat, 0) >= 1:
            pillars.append("own_history")
            obs.append(
                SourceObservation(
                    source_name="web_sessions",
                    value=cat,
                    weight=0.58,
                    observed_at=ref_now.date().isoformat(),
                )
            )
            rationale_parts.append(f"recent browsing ({recent_browsed[cat]} sessions)")

        peers_for_cat = peer_cat_accounts.get(cat, [])
        if len(peers_for_cat) >= 2:
            pillars.append("peer_pattern")
            ev_ids.extend(f"peer:{pid}" for pid in peers_for_cat[:2])
            obs.append(
                SourceObservation(
                    source_name="peer_cohort",
                    value=cat,
                    weight=0.72,
                    observed_at=ref_now.date().isoformat(),
                )
            )
            rationale_parts.append(f"bought by {len(peers_for_cat)} similar customers")
        elif len(peers_for_cat) == 1 and cat in own_cats:
            pillars.append("own_history")

        if cat in ext_by_cat:
            pillars.append("external_signal")
            ev_ids.extend(ext_ids_by_cat[cat][:2])
            obs.extend(ext_by_cat[cat])
            rationale_parts.append(f"{len(ext_by_cat[cat])} external signal(s)")

        if not obs:
            continue
        corr = compute_corroboration(
            f"next_need:{account.id}:{cat}",
            obs,
            unreachable_sources=unreach,
            source_penalties=penalties,
            now=ref_now,
        )
        if corr.degraded_by_missing_source:
            any_degraded = True
        pillars_global.update(pillars)
        needs.append(
            NextNeedItem(
                product_category=cat,
                rationale="; ".join(rationale_parts) or "Graph signal correlation",
                confidence=corr.corroborated_confidence,
                epistemic=EpistemicKind.AI_INFERENCE,
                evidence_ids=list(dict.fromkeys(ev_ids)),
                sources=corr.sources,
                evidence_pillars=pillars,
                degraded=corr.degraded_by_missing_source,
            )
        )

    # Guarantee an own_history note if account has orders even without abandoned carts
    if "own_history" not in pillars_global and account.orders:
        pillars_global.add("own_history")

    needs.sort(key=lambda n: (-n.confidence, -len(n.evidence_pillars), n.product_category))
    ind_conf = 0.92 if (account.orders and account.external_signals) else (0.78 if account.orders else 0.65)
    if unreach:
        ind_conf = round(ind_conf * 0.85, 4)

    return AccountNeedInference(
        account_id=account.id,
        account_name=account.name,
        inferred_industry=account.industry,
        inferred_industry_confidence=ind_conf,
        project_activity=project_activity,
        buying_stage=buying_stage,
        likely_next_needs=needs[:5],
        evidence_pillars_used=sorted(pillars_global),
        degraded=any_degraded,
        suppressed_by_fire=account.active_fire.has_fire,
    )


def _apply_suppression(signal: SignalItem, account: AccountRecord | None) -> SignalItem:
    if signal.suppressed_by_dpdp:
        return signal.model_copy(
            update={
                "actionable": False,
                "suppression_reason": signal.suppression_reason or "DPDP global suppression active",
            }
        )
    if account is not None and account.active_fire.has_fire:
        ticket = account.active_fire.ticket_id or "OPEN-ESCALATION"
        return signal.model_copy(
            update={
                "suppressed_by_fire": True,
                "actionable": False,
                "suppression_reason": f"Suppressed by active operational fire ({ticket})",
            }
        )
    return signal


class NextNeedSignalWorkflow:
    """Deduplicates, gates, and budgets signals per owner."""

    def __init__(self, *, per_owner_daily_budget: int = 5) -> None:
        self.per_owner_daily_budget = per_owner_daily_budget

    def evaluate(
        self,
        signals: list[SignalItem],
        *,
        accounts: dict[str, AccountRecord],
    ) -> list[SignalItem]:
        # 1. Deduplicate by (account_id, owner, bucket, normalized title), preferring highest severity tier
        deduped: dict[tuple[str, str, str, str], SignalItem] = {}
        for sig in signals:
            owner = sig.owner or (accounts[sig.account_id].owner if sig.account_id in accounts else "Unassigned")
            routed = sig.model_copy(update={"owner": owner})
            key = (routed.account_id, routed.owner.lower(), routed.bucket, routed.title.strip().lower())
            existing = deduped.get(key)
            if existing is None or _TIER_PRIORITY[routed.severity_tier] < _TIER_PRIORITY[existing.severity_tier]:
                deduped[key] = routed

        # 2. Apply DPDP and Active Operational Fire suppression
        gated = [_apply_suppression(sig, accounts.get(sig.account_id)) for sig in deduped.values()]

        # 3. Sort stably by severity tier then apply per-owner burn budget (demote overflow to weekly_review)
        gated.sort(key=lambda s: (_TIER_PRIORITY[s.severity_tier], s.id))
        owner_used: dict[str, int] = defaultdict(int)
        final: list[SignalItem] = []
        for sig in gated:
            if sig.actionable and sig.severity_tier in {"critical_push", "daily_digest"}:
                if owner_used[sig.owner] < self.per_owner_daily_budget:
                    owner_used[sig.owner] += 1
                    final.append(sig)
                else:
                    final.append(sig.model_copy(update={"severity_tier": "weekly_review"}))
            else:
                final.append(sig)
        return final

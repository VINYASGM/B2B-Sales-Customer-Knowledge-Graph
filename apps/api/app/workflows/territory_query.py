"""Workflow 2: Governed semantic-layer NL-to-chips + structured territory query engine with value+recency ranking."""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import AsyncIterator, Awaitable, Callable
from datetime import UTC, datetime
from typing import Literal

from pydantic import Field

from app.er.normalizer import resolve_indian_pin_location
from app.graph.contracts import AccountRecord, CamelModel, TerritoryChip
from app.workflows.llm_router import LlmRouter, ModelTier

_UNMODELED_METRICS = (
    "employee happiness",
    "credit score",
    "emotion score",
    "call sentiment emotion",
)

_STATE_KEYWORDS: dict[str, tuple[str, str]] = {
    "tamil nadu": ("c-tn", "Tamil Nadu (33)"),
    "chennai": ("c-tn", "Tamil Nadu (33)"),
    "hosur": ("c-tn", "Tamil Nadu (33)"),
    "coimbatore": ("c-tn", "Tamil Nadu (33)"),
    "maharashtra": ("c-mh", "Maharashtra (27)"),
    "pune": ("c-mh", "Maharashtra (27)"),
    "mumbai": ("c-mh", "Maharashtra (27)"),
    "nashik": ("c-mh", "Maharashtra (27)"),
    "karnataka": ("c-ka", "Karnataka (29)"),
    "bengaluru": ("c-ka", "Karnataka (29)"),
    "bangalore": ("c-ka", "Karnataka (29)"),
    "gujarat": ("c-gj", "Gujarat (24)"),
    "ahmedabad": ("c-gj", "Gujarat (24)"),
    "vadodara": ("c-gj", "Gujarat (24)"),
    "telangana": ("c-ts", "Telangana (36)"),
    "hyderabad": ("c-ts", "Telangana (36)"),
    "uttar pradesh": ("c-up", "Uttar Pradesh (09)"),
    "noida": ("c-up", "Uttar Pradesh (09)"),
    "delhi": ("c-dl", "Delhi (07)"),
}

_PIN_RE = re.compile(r"\b([1-9][0-9]{2,5})\*?\b")


class TerritoryStructuredFilters(CamelModel):
    pin_code: str | None = None
    city: str | None = None
    district: str | None = None
    state: str | None = None
    industry: str | None = None
    product_category: str | None = None
    exclude_fire: bool = False


class TerritoryRankedRow(CamelModel):
    account_id: str
    account_name: str
    primary_pin: str | None = None
    district: str | None = None
    city: str | None = None
    region: str
    industry: str
    order_value_inr: float = 0.0
    arr_inr_lakhs: float = 0.0
    last_order_date: str | None = None
    days_since_last_order: int | None = None
    active_fire: bool = False
    top_category: str | None = None
    next_need_summary: str | None = None
    primary_contact_name: str | None = None
    primary_contact_role: str | None = None
    rank_score: float = 0.0


class TerritoryQueryResult(CamelModel):
    query: str
    chips: list[TerritoryChip]
    results: list[AccountRecord]
    ranked_rows: list[TerritoryRankedRow] = Field(default_factory=list)
    total_count: int
    total_arr_inr_lakhs: float
    hops: Literal[1, 2]
    summary: str
    unsupported_metric: str | None = None


def _detect_unmodeled_metric(query: str) -> str | None:
    lowered = query.lower()
    for term in _UNMODELED_METRICS:
        if term in lowered:
            return f"Unsupported metric requested: '{term}' is not modeled in the governed semantic layer."
    return None


def _account_categories(acc: AccountRecord) -> set[str]:
    cats = {c.strip().lower() for c in acc.product_categories if c and c.strip()}
    for order in acc.orders:
        for li in order.line_items:
            if li.product_category.strip():
                cats.add(li.product_category.strip().lower())
    for sess in acc.web_sessions:
        if sess.erased:
            continue
        for c in sess.categories_viewed:
            if c.strip():
                cats.add(c.strip().lower())
    return cats


def _account_pins(acc: AccountRecord) -> set[str]:
    pins = {a.pin_code for a in acc.addresses if a.pin_code}
    for o in acc.orders:
        if o.billing_address.pin_code:
            pins.add(o.billing_address.pin_code)
        if o.shipping_address.pin_code:
            pins.add(o.shipping_address.pin_code)
    return pins


def _account_cities(acc: AccountRecord) -> set[str]:
    cities = {a.city.lower() for a in acc.addresses if a.city}
    cities.add(acc.region.split(",")[0].strip().lower())
    for o in acc.orders:
        if o.shipping_address.city:
            cities.add(o.shipping_address.city.lower())
    return cities


def _account_districts(acc: AccountRecord) -> set[str]:
    dists = {a.district.lower() for a in acc.addresses if a.district}
    for a in acc.addresses:
        if a.pin_code:
            resolved = resolve_indian_pin_location(a.pin_code, city_hint=a.city)
            if resolved.district:
                dists.add(resolved.district.lower())
    for o in acc.orders:
        if o.billing_address.district:
            dists.add(o.billing_address.district.lower())
        elif o.billing_address.pin_code:
            resolved = resolve_indian_pin_location(o.billing_address.pin_code, city_hint=o.billing_address.city)
            if resolved.district:
                dists.add(resolved.district.lower())
        if o.shipping_address.district:
            dists.add(o.shipping_address.district.lower())
        elif o.shipping_address.pin_code:
            resolved = resolve_indian_pin_location(o.shipping_address.pin_code, city_hint=o.shipping_address.city)
            if resolved.district:
                dists.add(resolved.district.lower())
    return dists


def _filters_to_chips(filters: TerritoryStructuredFilters) -> list[TerritoryChip]:
    chips: list[TerritoryChip] = []
    if filters.pin_code and filters.pin_code.strip():
        chips.append(TerritoryChip(id="f-pin", field="PIN", operator="PREFIX", value=filters.pin_code.strip().rstrip("*")))
    if filters.city and filters.city.strip():
        chips.append(TerritoryChip(id="f-city", field="City", operator="CONTAINS", value=filters.city.strip()))
    if filters.district and filters.district.strip():
        chips.append(TerritoryChip(id="f-dist", field="District", operator="CONTAINS", value=filters.district.strip()))
    if filters.state and filters.state.strip():
        chips.append(TerritoryChip(id="f-state", field="State", operator="IN", value=filters.state.strip()))
    if filters.industry and filters.industry.strip():
        chips.append(TerritoryChip(id="f-ind", field="Industry", operator="CONTAINS", value=filters.industry.strip()))
    if filters.product_category and filters.product_category.strip():
        chips.append(TerritoryChip(id="f-cat", field="Category", operator="HAS", value=filters.product_category.strip()))
    if filters.exclude_fire:
        chips.append(TerritoryChip(id="f-fire", field="Active Fire", operator="=", value="None"))
    return chips


def _filter_accounts(accounts: list[AccountRecord], chips: list[TerritoryChip]) -> list[AccountRecord]:
    if not chips:
        return list(accounts)

    state_chips = [c for c in chips if c.field == "State"]
    pin_chips = [c for c in chips if c.field == "PIN"]
    city_chips = [c for c in chips if c.field == "City"]
    district_chips = [c for c in chips if c.field == "District"]
    industry_chips = [c for c in chips if c.field == "Industry"]
    category_chips = [c for c in chips if c.field == "Category"]
    exclude_fire = any(c.field == "Active Fire" and c.value == "None" for c in chips)
    require_gem = any(c.field == "Statutory" and c.value == "GeM Bid" for c in chips)
    require_segment = any(c.field == "Segment" for c in chips)
    keyword_chip = next((c for c in chips if c.field == "Keyword"), None)

    matched: list[AccountRecord] = []
    for acc in accounts:
        if state_chips:
            region_lower = acc.region.lower()
            addr_states = " ".join(a.state.lower() for a in acc.addresses)
            if not any(
                c.value.split(" (")[0].lower() in region_lower
                or c.value.split(" (")[0].lower() in addr_states
                for c in state_chips
            ):
                continue
        if pin_chips:
            acc_pins = _account_pins(acc)
            if not any(
                any(p.startswith(c.value.strip().rstrip("*")) for p in acc_pins)
                for c in pin_chips
            ):
                continue
        if city_chips:
            acc_cities = _account_cities(acc)
            if not any(
                any(c.value.strip().lower() in city for city in acc_cities)
                for c in city_chips
            ):
                continue
        if district_chips:
            acc_dists = _account_districts(acc)
            if not any(
                any(c.value.strip().lower() in dist for dist in acc_dists)
                for c in district_chips
            ):
                continue
        if industry_chips:
            ind_lower = acc.industry.lower()
            if not any(c.value.strip().lower() in ind_lower for c in industry_chips):
                continue
        if category_chips:
            acc_cats = _account_categories(acc)
            if not any(
                any(c.value.strip().lower() in cat for cat in acc_cats)
                for c in category_chips
            ):
                continue
        if exclude_fire and acc.active_fire.has_fire:
            continue
        if require_gem and not any("gem" in cl.label.lower() for cl in acc.claims):
            continue
        if require_segment:
            ind = acc.industry.lower()
            if not ("robotics" in ind or "ev" in ind or "automation" in ind):
                continue
        if keyword_chip:
            needle = keyword_chip.value.lower()
            in_addr = any(needle in a.pin_code or needle in a.district.lower() or needle in a.city.lower() for a in acc.addresses)
            in_cat = any(needle in cat for cat in _account_categories(acc))
            if (
                needle not in acc.name.lower()
                and needle not in acc.region.lower()
                and needle not in acc.industry.lower()
                and not in_addr
                and not in_cat
            ):
                continue
        matched.append(acc)
    return matched


def _rank_accounts(accounts: list[AccountRecord], *, now: datetime | None = None) -> tuple[list[AccountRecord], list[TerritoryRankedRow]]:
    if not accounts:
        return [], []
    ref_date = (now or datetime.now(UTC)).date()

    raw_stats: list[tuple[AccountRecord, float, str | None, int | None, str | None]] = []
    max_val_score = 0.0
    for acc in accounts:
        order_total = sum(o.total_value_inr for o in acc.orders)
        val_metric = order_total if order_total > 0 else acc.arr_inr_lakhs * 100000.0
        max_val_score = max(max_val_score, val_metric)

        dates: list[str] = [o.order_date for o in acc.orders]
        if not dates:
            dates = [s.started_at[:10] for s in acc.web_sessions if not s.erased]
        if not dates:
            dates = [e.date[:10] for e in acc.timeline]
        last_dt_str = max(dates) if dates else None
        days_ago: int | None = None
        if last_dt_str:
            try:
                parsed = datetime.fromisoformat(f"{last_dt_str[:10]}T00:00:00+00:00").date()
                days_ago = max(0, (ref_date - parsed).days)
            except ValueError:
                days_ago = None

        cat_counts: Counter[str] = Counter()
        for o in acc.orders:
            for li in o.line_items:
                cat_counts[li.product_category] += li.quantity
        top_cat = (
            cat_counts.most_common(1)[0][0]
            if cat_counts
            else (acc.product_categories[0] if acc.product_categories else None)
        )
        raw_stats.append((acc, val_metric, last_dt_str, days_ago, top_cat))

    denom = max_val_score if max_val_score > 0 else 1.0
    scored: list[tuple[float, AccountRecord, TerritoryRankedRow]] = []
    for acc, val_metric, last_dt_str, days_ago, top_cat in raw_stats:
        value_norm = val_metric / denom
        recency_norm = math.exp(-float(days_ago) / 120.0) if days_ago is not None else 0.15
        rank_score = round(0.60 * value_norm + 0.40 * recency_norm, 4)

        primary_addr = acc.addresses[0] if acc.addresses else None
        resolved_primary_pin = (
            resolve_indian_pin_location(primary_addr.pin_code, city_hint=primary_addr.city)
            if primary_addr and primary_addr.pin_code
            else None
        )
        enriched_district = (
            (primary_addr.district or None) if primary_addr else None
        ) or (resolved_primary_pin.district if resolved_primary_pin else None)
        primary_contact = next(
            (s for s in acc.stakeholders if not s.suppressed and not s.is_minor_or_b2c_student),
            None,
        )
        row = TerritoryRankedRow(
            account_id=acc.id,
            account_name=acc.name,
            primary_pin=primary_addr.pin_code if primary_addr else None,
            district=enriched_district,
            city=primary_addr.city if primary_addr else acc.region.split(",")[0].strip(),
            region=acc.region,
            industry=acc.industry,
            order_value_inr=round(sum(o.total_value_inr for o in acc.orders), 2),
            arr_inr_lakhs=acc.arr_inr_lakhs,
            last_order_date=last_dt_str,
            days_since_last_order=days_ago,
            active_fire=acc.active_fire.has_fire,
            top_category=top_cat,
            next_need_summary=acc.likely_next_needs[0] if acc.likely_next_needs else None,
            primary_contact_name=primary_contact.name if primary_contact else None,
            primary_contact_role=primary_contact.role if primary_contact else None,
            rank_score=rank_score,
        )
        scored.append((rank_score, acc, row))

    scored.sort(key=lambda item: (-item[0], -item[2].order_value_inr, item[1].name))
    return [item[1] for item in scored], [item[2] for item in scored]


class TerritoryQueryWorkflow:
    """Compiles NL prompts or structured filters into editable chips and ranked deterministic rollups."""

    def __init__(
        self,
        *,
        summarizer: Callable[[str], Awaitable[str]] | None = None,
        llm_router: LlmRouter | None = None,
    ) -> None:
        self._summarizer = summarizer
        self._llm_router = llm_router

    def compile_chips(self, query: str) -> list[TerritoryChip]:
        q = query.lower()
        chips: list[TerritoryChip] = []
        seen_states: set[str] = set()
        for kw, (chip_id, state_label) in _STATE_KEYWORDS.items():
            if kw in q and state_label not in seen_states:
                seen_states.add(state_label)
                chips.append(
                    TerritoryChip(
                        id=chip_id,
                        field="State",
                        operator="IN",
                        value=state_label,
                    )
                )
        for pin_match in _PIN_RE.findall(q):
            if len(pin_match) >= 3 and (len(pin_match) == 6 or "*" in q):
                chips.append(TerritoryChip(id=f"c-pin-{pin_match}", field="PIN", operator="PREFIX", value=pin_match))
                break
        if any(k in q for k in ("robotics", "ev", "hardware")):
            chips.append(TerritoryChip(id="c-ind", field="Segment", operator="MATCH", value="Robotics / EV"))
        if any(k in q for k in ("academic", "gem")):
            chips.append(TerritoryChip(id="c-gem", field="Statutory", operator="HAS", value="GeM Bid"))
        if any(k in q for k in ("no active fire", "safe")):
            chips.append(TerritoryChip(id="c-fire", field="Active Fire", operator="=", value="None"))
        if not chips and query.strip():
            chips.append(TerritoryChip(id="c-kw", field="Keyword", operator="CONTAINS", value=query.strip()))
        return chips

    async def execute(
        self,
        *,
        accounts: list[AccountRecord],
        query: str,
        chips: list[TerritoryChip] | None = None,
        filters: TerritoryStructuredFilters | None = None,
        hops: Literal[1, 2] = 2,
        tenant_id: str | None = None,
        now: datetime | None = None,
    ) -> TerritoryQueryResult:
        if hops not in (1, 2):
            raise ValueError(f"hops must be 1 or 2, got {hops}")

        unsupported = _detect_unmodeled_metric(query)
        compiled = list(chips) if chips is not None else self.compile_chips(query)
        if filters is not None:
            for fc in _filters_to_chips(filters):
                if not any(existing.field == fc.field and existing.value.lower() == fc.value.lower() for existing in compiled):
                    compiled.append(fc)

        if unsupported is not None:
            return TerritoryQueryResult(
                query=query,
                chips=compiled,
                results=[],
                ranked_rows=[],
                total_count=0,
                total_arr_inr_lakhs=0.0,
                hops=hops,
                summary=unsupported,
                unsupported_metric=unsupported,
            )

        matched_raw = _filter_accounts(accounts, compiled)
        matched, ranked_rows = _rank_accounts(matched_raw, now=now)
        total_arr = round(sum(a.arr_inr_lakhs for a in matched), 2)
        default_summary = (
            f"Deterministic Match: {len(matched)} accounts · INR {total_arr:.1f}L FY26 ARR ({hops}-hop rollup)"
        )

        summary = default_summary
        if self._summarizer is not None:
            try:
                summary = await self._summarizer(f"{query} -> {default_summary}")
            except Exception:  # noqa: BLE001 — degrade gracefully when summarizer fails
                summary = "Summary unavailable — inspect matched records below"
        elif self._llm_router is not None:
            resolved_tenant = tenant_id or (accounts[0].tenant_id if accounts else "tenant-default")
            try:
                llm_resp = await self._llm_router.generate(
                    tenant_id=resolved_tenant,
                    tier=ModelTier.SYNTHESIS,
                    prompt=f"{query} -> {default_summary}",
                    cache_key=f"territory:{query}:{hops}:{len(matched)}:{total_arr}",
                )
                summary = llm_resp.text
            except Exception:  # noqa: BLE001 — fall back to deterministic summary on LLM failure
                summary = default_summary

        return TerritoryQueryResult(
            query=query,
            chips=compiled,
            results=matched,
            ranked_rows=ranked_rows,
            total_count=len(matched),
            total_arr_inr_lakhs=total_arr,
            hops=hops,
            summary=summary,
        )

    async def stream_events(
        self,
        *,
        accounts: list[AccountRecord],
        query: str,
        chips: list[TerritoryChip] | None = None,
        hops: Literal[1, 2] = 2,
    ) -> AsyncIterator[tuple[str, dict[str, object]]]:
        compiled = chips if chips is not None else self.compile_chips(query)
        yield ("chips", {"chips": [c.model_dump(by_alias=True) for c in compiled]})
        result = await self.execute(accounts=accounts, query=query, chips=compiled, hops=hops)
        yield (
            "results",
            {
                "totalCount": result.total_count,
                "totalArrInrLakhs": result.total_arr_inr_lakhs,
                "hops": result.hops,
                "results": [a.model_dump(by_alias=True) for a in result.results],
                "rankedRows": [r.model_dump(by_alias=True) for r in result.ranked_rows],
                "unsupportedMetric": result.unsupported_metric,
            },
        )
        yield ("summary", {"summary": result.summary})
        yield ("done", {"ok": True})

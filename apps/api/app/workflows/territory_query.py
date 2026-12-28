"""Workflow 2: Governed semantic-layer NL-to-chips territory query engine + deterministic counts."""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Literal

from app.graph.contracts import AccountRecord, CamelModel, TerritoryChip
from app.workflows.llm_router import LlmRouter, ModelTier

_UNMODELED_METRICS = (
    "employee happiness",
    "credit score",
    "emotion score",
    "call sentiment emotion",
)


class TerritoryQueryResult(CamelModel):
    query: str
    chips: list[TerritoryChip]
    results: list[AccountRecord]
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


def _filter_accounts(accounts: list[AccountRecord], chips: list[TerritoryChip]) -> list[AccountRecord]:
    if not chips:
        return list(accounts)

    state_chips = [c for c in chips if c.field == "State"]
    exclude_fire = any(c.field == "Active Fire" and c.value == "None" for c in chips)
    require_gem = any(c.field == "Statutory" and c.value == "GeM Bid" for c in chips)
    require_segment = any(c.field == "Segment" for c in chips)
    keyword_chip = next((c for c in chips if c.field == "Keyword"), None)

    matched: list[AccountRecord] = []
    for acc in accounts:
        if state_chips:
            region_lower = acc.region.lower()
            if not any(c.value.split(" (")[0].lower() in region_lower for c in state_chips):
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
            if (
                needle not in acc.name.lower()
                and needle not in acc.region.lower()
                and needle not in acc.industry.lower()
            ):
                continue
        matched.append(acc)
    return matched


class TerritoryQueryWorkflow:
    """Compiles NL prompts into editable chips and returns deterministic rollups."""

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
        if any(k in q for k in ("tamil nadu", "chennai", "hosur", "south")):
            chips.append(TerritoryChip(id="c-tn", field="State", operator="IN", value="Tamil Nadu (33)"))
        if any(k in q for k in ("maharashtra", "pune")):
            chips.append(TerritoryChip(id="c-mh", field="State", operator="IN", value="Maharashtra (27)"))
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
        hops: Literal[1, 2] = 2,
        tenant_id: str | None = None,
    ) -> TerritoryQueryResult:
        if hops not in (1, 2):
            raise ValueError(f"hops must be 1 or 2, got {hops}")

        unsupported = _detect_unmodeled_metric(query)
        compiled = chips if chips is not None else self.compile_chips(query)
        if unsupported is not None:
            return TerritoryQueryResult(
                query=query,
                chips=compiled,
                results=[],
                total_count=0,
                total_arr_inr_lakhs=0.0,
                hops=hops,
                summary=unsupported,
                unsupported_metric=unsupported,
            )

        matched = _filter_accounts(accounts, compiled)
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
                "unsupportedMetric": result.unsupported_metric,
            },
        )
        yield ("summary", {"summary": result.summary})
        yield ("done", {"ok": True})

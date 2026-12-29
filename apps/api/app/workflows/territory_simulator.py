"""FR-A3: Deterministic read-only What-If Territory & Quota Capacity Simulator."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence

from app.graph.contracts import AccountRecord, CamelModel
from app.workflows.whitespace import build_whitespace_matrix


class RepCapacityRow(CamelModel):
    owner: str
    account_count: int
    arr_inr_lakhs: float
    avg_whitespace_score: float
    overloaded: bool
    meets_quota: bool
    quota_attainment_pct: float | None


class TerritorySimulationResponse(CamelModel):
    baseline: list[RepCapacityRow]
    simulated: list[RepCapacityRow]
    reassigned_count: int
    excluded_count: int
    rep_account_ceiling: int
    rep_quota_inr_lakhs: float | None


def _summarize(
    rows: Sequence[tuple[AccountRecord, str, float]],
    *,
    ceiling: int,
    quota: float | None,
) -> list[RepCapacityRow]:
    buckets: dict[str, list[tuple[AccountRecord, float]]] = defaultdict(list)
    for acc, owner, ws_score in rows:
        buckets[owner].append((acc, ws_score))

    out: list[RepCapacityRow] = []
    for owner in sorted(buckets):
        items = buckets[owner]
        total_arr = round(sum(a.arr_inr_lakhs for a, _ in items), 2)
        avg_ws = round(sum(ws for _, ws in items) / len(items), 2) if items else 0.0
        attainment = round((total_arr / quota) * 100.0, 1) if (quota and quota > 0) else None
        out.append(
            RepCapacityRow(
                owner=owner,
                account_count=len(items),
                arr_inr_lakhs=total_arr,
                avg_whitespace_score=avg_ws,
                overloaded=(len(items) > ceiling),
                meets_quota=(total_arr >= quota) if quota is not None else True,
                quota_attainment_pct=attainment,
            )
        )
    return out


def simulate_territory_plan(
    accounts: Sequence[AccountRecord],
    *,
    reassignments: Mapping[str, str] | None = None,
    exclude_industries: Sequence[str] | None = None,
    rep_account_ceiling: int = 25,
    rep_quota_inr_lakhs: float | None = None,
) -> TerritorySimulationResponse:
    """Model territory/quota realignments without mutating persisted assignments."""
    if rep_account_ceiling < 1:
        raise ValueError("rep_account_ceiling must be >= 1.")
    remap = dict(reassignments or {})
    excluded_lower = {ind.strip().lower() for ind in (exclude_industries or ()) if ind.strip()}

    ws_scores = {r.account_id: r.whitespace_score for r in build_whitespace_matrix(accounts).rows}

    baseline_rows: list[tuple[AccountRecord, str, float]] = [
        (acc, acc.owner or "Unassigned", ws_scores.get(acc.id, 0.0)) for acc in accounts
    ]
    sim_rows: list[tuple[AccountRecord, str, float]] = []
    reassigned = 0
    excluded = 0
    for acc in accounts:
        if acc.industry.strip().lower() in excluded_lower:
            excluded += 1
            continue
        new_owner = remap.get(acc.id, acc.owner or "Unassigned").strip() or "Unassigned"
        if new_owner != (acc.owner or "Unassigned"):
            reassigned += 1
        sim_rows.append((acc, new_owner, ws_scores.get(acc.id, 0.0)))

    return TerritorySimulationResponse(
        baseline=_summarize(baseline_rows, ceiling=rep_account_ceiling, quota=rep_quota_inr_lakhs),
        simulated=_summarize(sim_rows, ceiling=rep_account_ceiling, quota=rep_quota_inr_lakhs),
        reassigned_count=reassigned,
        excluded_count=excluded,
        rep_account_ceiling=rep_account_ceiling,
        rep_quota_inr_lakhs=rep_quota_inr_lakhs,
    )

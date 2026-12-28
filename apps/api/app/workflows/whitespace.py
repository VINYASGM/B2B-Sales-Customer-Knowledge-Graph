"""FR-H6: Deterministic Whitespace & Cross-Sell Account Landscape Matrix."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence

from app.graph.contracts import AccountRecord, CamelModel, EpistemicKind, HierarchyTier

EVIDENCE_CATEGORIES: tuple[str, ...] = ("commercial", "technical", "statutory", "signal")
BUYING_COMMITTEE_DEPARTMENTS: tuple[str, ...] = (
    "Engineering",
    "Procurement",
    "Finance",
    "Operations",
)


class WhitespaceRow(CamelModel):
    account_id: str
    account_name: str
    commercial_group: str
    region: str
    owner: str
    arr_inr_lakhs: float
    active_categories: list[str]
    missing_categories: list[str]
    present_departments: list[str]
    missing_buying_committee: list[str]
    sibling_units: int
    peer_group_opportunities: list[str]
    whitespace_score: float
    blocked_by_fire: bool
    contested: bool
    recommended_play: str
    epistemic: EpistemicKind = EpistemicKind.OBSERVED_FACT


class WhitespaceMatrixResponse(CamelModel):
    total_accounts: int
    total_arr_inr_lakhs: float
    blocked_by_fire_count: int
    contested_count: int
    high_opportunity_count: int
    rows: list[WhitespaceRow]


def build_whitespace_matrix(accounts: Sequence[AccountRecord]) -> WhitespaceMatrixResponse:
    """Compute deterministic whitespace, buying-committee gaps, and sibling cross-sell plays."""
    group_members: dict[str, list[AccountRecord]] = defaultdict(list)
    for account in accounts:
        group_members[account.hierarchy.commercial_group].append(account)

    rows: list[WhitespaceRow] = []
    for account in accounts:
        active_set = {str(claim.category) for claim in account.claims}
        active_categories = sorted(active_set)
        missing_categories = [c for c in EVIDENCE_CATEGORIES if c not in active_set]

        # Never treat DPDP-suppressed contacts as reachable buying-committee coverage.
        present_dept_set = {
            s.department.strip()
            for s in account.stakeholders
            if not s.suppressed and s.department.strip()
        }
        present_departments = sorted(present_dept_set)
        present_dept_lower = {d.lower() for d in present_dept_set}
        missing_buying_committee = [
            dept for dept in BUYING_COMMITTEE_DEPARTMENTS if dept.lower() not in present_dept_lower
        ]

        sibling_units = sum(
            1
            for node in account.graph_nodes
            if node.tier in {HierarchyTier.TAX_UNIT, HierarchyTier.SITE_OR_LAB}
        )
        peers = [
            peer.id
            for peer in group_members[account.hierarchy.commercial_group]
            if peer.id != account.id
        ]

        cat_gap_ratio = len(missing_categories) / len(EVIDENCE_CATEGORIES)
        dept_gap_ratio = len(missing_buying_committee) / len(BUYING_COMMITTEE_DEPARTMENTS)
        sibling_bonus = 0.15 if (sibling_units > 1 or peers) else 0.0
        whitespace_score = round(min(1.0, (0.45 * cat_gap_ratio) + (0.40 * dept_gap_ratio) + sibling_bonus), 2)

        blocked_by_fire = account.active_fire.has_fire
        contested = account.contested_cluster.is_contested

        if blocked_by_fire:
            ticket = account.active_fire.ticket_id or "open P1 ticket"
            recommended_play = f"Hold outreach until active operational fire resolves ({ticket})."
        elif contested:
            recommended_play = "Route to RevOps stewardship before cross-sell rollout (contested rollup)."
        elif peers:
            recommended_play = f"Cross-sell across {len(peers)} sibling group account(s) in {account.hierarchy.commercial_group}."
        elif missing_buying_committee:
            recommended_play = f"Expand buying committee: engage {missing_buying_committee[0]} stakeholder."
        elif missing_categories:
            recommended_play = f"Close evidence gap: verify {missing_categories[0]} signals."
        else:
            recommended_play = "Maintain account health and monitor next-need triggers."

        rows.append(
            WhitespaceRow(
                account_id=account.id,
                account_name=account.name,
                commercial_group=account.hierarchy.commercial_group,
                region=account.region,
                owner=account.owner,
                arr_inr_lakhs=account.arr_inr_lakhs,
                active_categories=active_categories,
                missing_categories=missing_categories,
                present_departments=present_departments,
                missing_buying_committee=missing_buying_committee,
                sibling_units=sibling_units,
                peer_group_opportunities=sorted(peers),
                whitespace_score=whitespace_score,
                blocked_by_fire=blocked_by_fire,
                contested=contested,
                recommended_play=recommended_play,
            )
        )

    rows.sort(key=lambda r: (r.blocked_by_fire, -r.whitespace_score, r.account_id))
    return WhitespaceMatrixResponse(
        total_accounts=len(rows),
        total_arr_inr_lakhs=round(sum(a.arr_inr_lakhs for a in accounts), 2),
        blocked_by_fire_count=sum(1 for r in rows if r.blocked_by_fire),
        contested_count=sum(1 for r in rows if r.contested),
        high_opportunity_count=sum(
            1 for r in rows if r.whitespace_score >= 0.5 and not r.blocked_by_fire
        ),
        rows=rows,
    )

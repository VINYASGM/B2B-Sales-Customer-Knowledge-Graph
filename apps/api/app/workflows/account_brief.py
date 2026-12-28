"""Workflow 1: <=1.0s hybrid Account Briefs with PROV-O citations and Active Operational Fire breaker."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from app.graph.contracts import (
    AccountRecord,
    AuthContext,
    CamelModel,
    CheckCoverageState,
    ClaimItem,
    CoverageCheck,
    GraphNodeData,
)
from app.graph.ppr import run_personalized_pagerank
from app.workflows.llm_router import LlmRouter, ModelTier

_COVERAGE_LABELS: dict[CheckCoverageState, str] = {
    CheckCoverageState.VERIFIED: "Verified",
    CheckCoverageState.CHECKED_NONE_FOUND: "Checked — None Found",
    CheckCoverageState.NOT_CHECKED: "Not Checked",
}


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


def _filter_cited_claims(account: AccountRecord) -> list[ClaimItem]:
    return [c for c in account.claims if c.provenance_id in account.provenance]


def _build_disclosures(
    coverage_checks: list[CoverageCheck],
    *,
    insufficient_evidence: bool,
) -> dict[str, str]:
    disclosures = {chk.source: _COVERAGE_LABELS[chk.state] for chk in coverage_checks}
    if insufficient_evidence:
        disclosures["Evidence Summary"] = "Insufficient Evidence"
    return disclosures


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
    ) -> AccountBriefPayload:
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
        insufficient = len(cited_claims) == 0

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
        public_degraded = False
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
        )

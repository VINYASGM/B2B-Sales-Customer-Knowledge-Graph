"""Phase C2 RED tests: AccountBriefWorkflow and TerritoryQueryWorkflow wired to LlmRouter."""
from __future__ import annotations

import pytest

from app.graph.contracts import (
    AccountRecord,
    ActiveFireInfo,
    AuthContext,
    ClaimItem,
    ContestedClusterInfo,
    DraftOutreach,
    EpistemicKind,
    HierarchyInfo,
    ProvenanceRecord,
)
from app.workflows.account_brief import AccountBriefWorkflow
from app.workflows.llm_router import LlmRouter, LlmRouterConfig, ModelTier, StubLlmProvider
from app.workflows.territory_query import TerritoryQueryWorkflow


def _account() -> AccountRecord:
    prov = ProvenanceRecord(
        id="p1",
        epistemic=EpistemicKind.OBSERVED_FACT,
        connector="tally_prime",
        source_label="Tally Invoice",
        sha256_prefix="abc123",
        valid_from="2026-12-01",
        ingested_at="2026-12-02",
        excerpt="Net 60 verified",
        confidence=0.95,
    )
    return AccountRecord(
        id="acc-llm-1",
        name="Bajaj Robotics Pvt Ltd",
        industry="Robotics & EV",
        region="Maharashtra (27)",
        owner="Rohan",
        arr_inr_lakhs=55.0,
        hierarchy=HierarchyInfo(
            commercial_group="Bajaj",
            legal_entity="Bajaj Robotics Pvt Ltd",
            pan="AABCB4821K",
            gstin="27AABCB4821K1ZQ",
            site_name="Pune",
        ),
        active_fire=ActiveFireInfo(has_fire=False),
        contested_cluster=ContestedClusterInfo(is_contested=False),
        claims=[
            ClaimItem(
                id="c1",
                label="Payment Terms",
                value="Net 60",
                category="commercial",
                epistemic=EpistemicKind.OBSERVED_FACT,
                last_verified_at="2026-12-01",
                provenance_id="p1",
            )
        ],
        provenance={"p1": prov},
        draft_outreach=DraftOutreach(subject="Hi", body="Body", target_stakeholder_id="s1"),
    )


class _TimeoutProvider:
    async def complete(self, *, model: str, prompt: str, tier: ModelTier) -> tuple[str, float]:
        raise TimeoutError("LLM timed out")


@pytest.mark.asyncio
async def test_account_brief_uses_llm_router_and_falls_back_on_spend_cap_or_timeout() -> None:
    acc = _account()
    auth = AuthContext(subject_id="u1", tenant_id="t1", roles=["admin"], is_admin=True)
    cfg = LlmRouterConfig(provider="ollama", region="local", airgapped_mode=True, tenant_spend_cap_inr=10.0, estimated_call_cost_inr=6.0)
    router = LlmRouter(cfg, provider=StubLlmProvider(default_text="LLM Brief Synthesis", cost_per_call_inr=6.0))
    wf = AccountBriefWorkflow(llm_router=router)

    ok = await wf.build_brief(account=acc, auth=auth, cached_public_snapshot="Cached summary")
    assert ok.public_evidence_summary == "LLM Brief Synthesis"
    assert ok.public_evidence_degraded is False

    # Spend cap exceeded on a distinct account triggers graceful fallback
    acc2 = acc.model_copy(update={"id": "acc-llm-2"})
    degraded = await wf.build_brief(account=acc2, auth=auth, cached_public_snapshot="Cached summary")
    assert degraded.public_evidence_summary == "Cached summary"
    assert degraded.public_evidence_degraded is True

    # Timeout falls back cleanly
    timeout_router = LlmRouter(cfg, provider=_TimeoutProvider())
    wf_to = AccountBriefWorkflow(llm_router=timeout_router)
    timed_out = await wf_to.build_brief(account=acc, auth=auth, cached_public_snapshot="Cached backup")
    assert timed_out.public_evidence_summary == "Cached backup"
    assert timed_out.public_evidence_degraded is True


@pytest.mark.asyncio
async def test_territory_query_uses_llm_router_and_preserves_deterministic_counts_on_fallback() -> None:
    acc = _account()
    cfg = LlmRouterConfig(provider="ollama", region="local", airgapped_mode=True, tenant_spend_cap_inr=10.0, estimated_call_cost_inr=6.0)
    router = LlmRouter(cfg, provider=StubLlmProvider(default_text="LLM Territory Narrative", cost_per_call_inr=6.0))
    wf = TerritoryQueryWorkflow(llm_router=router)

    ok = await wf.execute(accounts=[acc], query="Pune robotics", tenant_id="t1")
    assert ok.summary == "LLM Territory Narrative"
    assert ok.total_count == 1
    assert ok.total_arr_inr_lakhs == 55.0

    # Second uncached query exceeds spend cap, keeps exact deterministic counts
    fallback = await wf.execute(accounts=[acc], query="Maharashtra EV", tenant_id="t1")
    assert fallback.total_count == 1
    assert fallback.total_arr_inr_lakhs == 55.0
    assert "Deterministic Match" in fallback.summary or "Summary unavailable" in fallback.summary

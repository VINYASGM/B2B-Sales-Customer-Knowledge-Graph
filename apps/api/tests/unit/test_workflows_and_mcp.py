from __future__ import annotations

import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

API_ROOT = Path(__file__).resolve().parents[2]
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))


# ---------------------------------------------------------------------------
# Step 1: Shared P3 contracts & ports
# ---------------------------------------------------------------------------


def test_step1_contracts_camel_case_serialization_and_validation() -> None:
    from app.graph.contracts import (
        AccountRecord,
        ActiveFireInfo,
        AuditEvent,
        AuthContext,
        BiTemporalAssertion,
        CheckCoverageState,
        ClaimItem,
        ContestedClusterInfo,
        CoverageCheck,
        DraftOutreach,
        EpistemicKind,
        FlaggedIssue,
        GraphEdgeData,
        GraphNodeData,
        HierarchyInfo,
        HierarchyTier,
        PossibleMatchCase,
        PossibleMatchSide,
        ProvenanceRecord,
        SignalItem,
        Stakeholder,
        TerritoryChip,
        TimelineEvent,
    )

    prov = ProvenanceRecord(
        id="prov-1",
        epistemic=EpistemicKind.OBSERVED_FACT,
        connector="tally",
        source_label="Tally FY26 Ledger",
        sha256_prefix="abc12345",
        valid_from="2026-04-01",
        valid_until=None,
        ingested_at="2026-12-20T10:00:00Z",
        excerpt="Invoice #402 for INR 12.5L",
        confidence=0.98,
    )
    assert prov.model_dump(by_alias=True)["sha256Prefix"] == "abc12345"
    assert prov.model_dump(by_alias=True)["validFrom"] == "2026-04-01"

    account = AccountRecord(
        id="bajaj-precision-robotics",
        name="Bajaj Precision Robotics Pvt. Ltd.",
        industry="Industrial Automation & Cobots",
        region="Pune, Maharashtra (MH-27)",
        owner="Rohan Deshmukh",
        arr_inr_lakhs=48.5,
        tenant_id="tenant-demo",
        hierarchy=HierarchyInfo(
            commercial_group="Bajaj Engineering Holdings",
            legal_entity="Bajaj Precision Robotics Pvt. Ltd.",
            pan="AABCB4821K",
            cin="U29100PN2018PTC176420",
            gstin="27AABCB4821K1Z4",
            site_name="Chakan MIDC Phase II Plant",
        ),
        active_fire=ActiveFireInfo(
            has_fire=True,
            ticket_id="ZENDESK-8841",
            summary="Thermal fault escalation",
            severity="P1",
        ),
        contested_cluster=ContestedClusterInfo(is_contested=False, resolution_version=4),
        coverage_checks=[
            CoverageCheck(source="Tally Prime ERP", state=CheckCoverageState.VERIFIED, checked_at="2026-12-26")
        ],
        claims=[
            ClaimItem(
                id="c1",
                label="Spend",
                value="INR 48.5L",
                category="commercial",
                epistemic=EpistemicKind.OBSERVED_FACT,
                stale_over_90d=False,
                last_verified_at="2026-12-26",
                provenance_id="prov-1",
            )
        ],
        stakeholders=[
            Stakeholder(
                id="s1",
                name="Suresh Kulkarni",
                role="VP Manufacturing",
                department="Operations",
                email="s.kulkarni@bajajrobotics.in",
                last_verified_at="2026-12-18",
                stale_over_90d=False,
                suppressed=False,
                consent_tag="DPDP Sec 3(c)(ii)",
                provenance_id="prov-1",
            )
        ],
        graph_nodes=[
            GraphNodeData(
                id="n1",
                label="Bajaj Robotics",
                tier=HierarchyTier.LEGAL_ENTITY,
                hop=0,
                relationship="focal",
                provenance_id="prov-1",
            )
        ],
        graph_edges=[
            GraphEdgeData(
                id="e1",
                source="n1",
                target="n1",
                label="self",
                epistemic=EpistemicKind.OBSERVED_FACT,
            )
        ],
        timeline=[
            TimelineEvent(
                id="t1",
                date="2026-12-26",
                category="Commercial",
                title="Invoice booked",
                summary="FY26 invoice",
                epistemic=EpistemicKind.OBSERVED_FACT,
                provenance_id="prov-1",
            )
        ],
        provenance={"prov-1": prov},
        draft_outreach=DraftOutreach(
            subject="Check-in",
            body="Draft body",
            target_stakeholder_id="s1",
        ),
    )

    dumped = account.model_dump(by_alias=True)
    assert dumped["arrInrLakhs"] == 48.5
    assert dumped["activeFire"]["hasFire"] is True
    assert dumped["contestedCluster"]["resolutionVersion"] == 4
    assert dumped["draftOutreach"]["targetStakeholderId"] == "s1"
    assert dumped["claims"][0]["staleOver90d"] is False

    # Reject invalid epistemic values
    with pytest.raises(ValidationError):
        BiTemporalAssertion(
            assertion_id="a1",
            subject_id="bajaj-precision-robotics",
            predicate="payment_terms",
            value="Net 60",
            epistemic="HALLUCINATED",  # type: ignore[arg-type]
            source_system="tally",
            evidence_ids=["prov-1"],
            valid_from="2026-12-01",
            ingested_at="2026-12-02T00:00:00Z",
        )

    chip = TerritoryChip(id="c-tn", field="State", operator="IN", value="Tamil Nadu (33)")
    assert chip.model_dump(by_alias=True)["field"] == "State"

    sig = SignalItem(
        id="sig-1",
        account_id="bajaj-precision-robotics",
        account_name="Bajaj Precision Robotics Pvt. Ltd.",
        title="NRND swap",
        bucket="Hardware Design-In",
        owner="Rohan Deshmukh",
        detected_at="2026-12-25",
        actionable=False,
        suppressed_by_fire=True,
        suppressed_by_dpdp=False,
        suppression_reason="Active P1 fire ZENDESK-8841",
        epistemic=EpistemicKind.AI_INFERENCE,
        recommended_action="Hold outreach",
        draft_subject="Draft",
        draft_body="Body",
        provenance_summary="Tally + Zendesk",
    )
    assert sig.model_dump(by_alias=True)["suppressedByFire"] is True

    match = PossibleMatchCase(
        id="pm-1",
        confidence=0.81,
        reason="PAN match across states",
        left=PossibleMatchSide(
            name="A", source="CRM", pan="AABCB4821K", gstin="27AABCB4821K1Z4", city="Pune", email="a@example.in"
        ),
        right=PossibleMatchSide(
            name="B", source="Tally", pan="AABCB4821K", gstin="29AABCB4821K1Z0", city="Bengaluru", email="b@example.in"
        ),
        survivorship_winner="left",
        status="pending",
    )
    assert match.model_dump(by_alias=True)["survivorshipWinner"] == "left"

    flag = FlaggedIssue(
        id="flag-1",
        account_id="bajaj-precision-robotics",
        account_name="Bajaj Precision Robotics Pvt. Ltd.",
        claim_label="Payment Terms",
        note="Verify Net 60",
        reported_by="Rohan Deshmukh",
        reported_at="2026-12-26",
        status="open",
    )
    assert flag.model_dump(by_alias=True)["reportedBy"] == "Rohan Deshmukh"

    auth = AuthContext(
        subject_id="usr-rohan",
        tenant_id="tenant-demo",
        territories=["MH-27", "KA-29"],
        scopes=["ckg:read"],
    )
    assert auth.tenant_id == "tenant-demo"

    audit = AuditEvent(
        event_id="evt-1",
        tenant_id="tenant-demo",
        actor_subject_id="usr-rohan",
        action="mcp.tools_call",
        resource="get_account_brief",
        outcome="allowed",
        timestamp="2026-12-26T18:00:00Z",
    )
    assert audit.outcome == "allowed"


# ---------------------------------------------------------------------------
# Step 2: TEI Embedding Client (Qwen/Qwen3-Embedding-0.6B, 1024 dims)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_step2_tei_raw_documents_asymmetric_query_and_airgap_guard() -> None:
    import json

    import httpx

    from app.graph.tei import (
        AirgapViolationError,
        EmbeddingDimensionError,
        TeiEmbeddingClient,
    )

    seen_payloads: list[dict[str, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/embeddings"
        body = json.loads(request.content.decode("utf-8"))
        seen_payloads.append(body)
        inputs = body["input"]
        assert isinstance(inputs, list)
        data = [{"index": i, "embedding": [1.0] + [0.0] * 1023} for i in range(len(inputs))]
        return httpx.Response(200, json={"data": data})

    transport = httpx.MockTransport(handler)
    client = TeiEmbeddingClient(base_url="http://tei:8080", airgapped_mode=True, transport=transport)

    docs = await client.embed_documents(["Bajaj Robotics GSTIN 27AABCB4821K1Z4"])
    assert len(docs) == 1 and len(docs[0]) == 1024
    # Index-time documents MUST be embedded raw (no Instruct: prefix)
    assert seen_payloads[0]["input"] == ["Bajaj Robotics GSTIN 27AABCB4821K1Z4"]

    qvec = await client.embed_query("servo thermal fault", instruction="Retrieve relevant B2B account evidence")
    assert len(qvec) == 1024
    # Retrieval-time query MUST prepend asymmetric English instruction prefix (ADR-0010)
    assert seen_payloads[1]["input"] == [
        "Instruct: Retrieve relevant B2B account evidence\nQuery: servo thermal fault"
    ]

    # Air-gapped mode rejects external public hosts
    with pytest.raises(AirgapViolationError):
        TeiEmbeddingClient(base_url="https://api.huggingface.co", airgapped_mode=True)

    # Dimension mismatch fails closed
    def bad_dim_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"data": [{"index": 0, "embedding": [0.1] * 512}]})

    bad_client = TeiEmbeddingClient(
        base_url="http://127.0.0.1:8080",
        airgapped_mode=True,
        transport=httpx.MockTransport(bad_dim_handler),
    )
    with pytest.raises(EmbeddingDimensionError):
        await bad_client.embed_documents(["test"])


# ---------------------------------------------------------------------------
# Step 3: Bi-Temporal Memory & Read-Your-Writes Human Override Overlay
# ---------------------------------------------------------------------------


def test_step3_bitemporal_as_of_and_read_your_writes_override() -> None:
    from app.graph.bitemporal import BiTemporalGraphStore
    from app.graph.contracts import BiTemporalAssertion, EpistemicKind

    store = BiTemporalGraphStore()
    a_old = BiTemporalAssertion(
        assertion_id="a-old",
        subject_id="bajaj-precision-robotics",
        predicate="payment_terms",
        value="Net 45",
        epistemic=EpistemicKind.OBSERVED_FACT,
        source_system="hubspot",
        evidence_ids=["prov-hs-1"],
        valid_from="2026-01-01",
        valid_until="2026-09-30",
        ingested_at="2026-01-02T00:00:00Z",
        resolution_version=1,
    )
    a_new = BiTemporalAssertion(
        assertion_id="a-new",
        subject_id="bajaj-precision-robotics",
        predicate="payment_terms",
        value="Net 60",
        epistemic=EpistemicKind.OBSERVED_FACT,
        source_system="tally",
        evidence_ids=["prov-tally-1"],
        valid_from="2026-10-01",
        valid_until=None,
        ingested_at="2026-10-02T00:00:00Z",
        resolution_version=1,
    )
    store.enqueue_for_consolidation(a_old)
    store.enqueue_for_consolidation(a_new)
    assert store.pending_consolidation_count() == 2
    assert store.consolidate_pending() == 2
    assert store.pending_consolidation_count() == 0

    # Historical as-of query returns Net 45
    june = store.query("bajaj-precision-robotics", as_of="2026-06-15")
    assert [a.value for a in june] == ["Net 45"]

    # Current query returns Net 60
    dec = store.query("bajaj-precision-robotics", as_of="2026-12-15")
    assert [a.value for a in dec] == ["Net 60"]

    # Human override is immediately visible via read-your-writes overlay without mutating raw history
    override = BiTemporalAssertion(
        assertion_id="a-ovr",
        subject_id="bajaj-precision-robotics",
        predicate="payment_terms",
        value="Net 30 (CFO Exception)",
        epistemic=EpistemicKind.OBSERVED_FACT,
        source_system="stewardship_override",
        evidence_ids=["prov-ovr-1"],
        valid_from="2026-12-10",
        valid_until=None,
        ingested_at="2026-12-10T09:00:00Z",
        resolution_version=1,
    )
    store.apply_override(override)
    assert store.pending_consolidation_count() == 1
    current_with_override = store.query("bajaj-precision-robotics", as_of="2026-12-15")
    assert [a.value for a in current_with_override] == ["Net 30 (CFO Exception)"]
    # Historical record before override remains immutable
    assert [a.value for a in store.query("bajaj-precision-robotics", as_of="2026-10-15")] == ["Net 60"]

    # Bumping resolution_version invalidates older derived artifacts
    new_ver = store.bump_resolution_version("bajaj-precision-robotics")
    assert new_ver == 2
    assert store.is_artifact_stale("bajaj-precision-robotics", source_resolution_version=1) is True
    assert store.is_artifact_stale("bajaj-precision-robotics", source_resolution_version=2) is False


# ---------------------------------------------------------------------------
# Step 4: Epistemic Tiering, Contradictions & >90d Contact Staleness
# ---------------------------------------------------------------------------


def test_step4_epistemic_partition_contradictions_and_90d_staleness() -> None:
    from app.graph.bitemporal import (
        detect_contradictions,
        partition_by_epistemic_tier,
        tag_contact_staleness,
    )
    from app.graph.contracts import BiTemporalAssertion, EpistemicKind, Stakeholder

    crm_terms = BiTemporalAssertion(
        assertion_id="a-crm",
        subject_id="bajaj-precision-robotics",
        predicate="payment_terms",
        value="Net 45",
        epistemic=EpistemicKind.OBSERVED_FACT,
        source_system="HubSpot",
        evidence_ids=["prov-crm"],
        valid_from="2026-08-14",
        ingested_at="2026-08-14T10:00:00Z",
    )
    tally_terms = BiTemporalAssertion(
        assertion_id="a-tally",
        subject_id="bajaj-precision-robotics",
        predicate="payment_terms",
        value="Net 60",
        epistemic=EpistemicKind.OBSERVED_FACT,
        source_system="Tally",
        evidence_ids=["prov-tally"],
        valid_from="2026-12-10",
        ingested_at="2026-12-10T10:00:00Z",
    )
    ai_note = BiTemporalAssertion(
        assertion_id="a-inf",
        subject_id="bajaj-precision-robotics",
        predicate="expansion_likelihood",
        value="High probability Q1 reorder",
        epistemic=EpistemicKind.AI_INFERENCE,
        source_system="pydantic_ai",
        evidence_ids=["prov-tally"],
        valid_from="2026-12-12",
        ingested_at="2026-12-12T10:00:00Z",
    )

    observed, inferred = partition_by_epistemic_tier([crm_terms, tally_terms, ai_note])
    assert len(observed) == 2 and all(a.epistemic == EpistemicKind.OBSERVED_FACT for a in observed)
    assert len(inferred) == 1 and inferred[0].assertion_id == "a-inf"

    conflicts = detect_contradictions([crm_terms, tally_terms, ai_note])
    assert len(conflicts) == 1
    assert conflicts[0].predicate == "payment_terms"
    assert {c.value for c in conflicts[0].assertions} == {"Net 45", "Net 60"}

    # Boundary check: 90 days old is NOT stale; 91 days old IS stale
    c_90 = Stakeholder(
        id="s-90",
        name="Exact 90",
        role="Eng",
        department="R&D",
        email="e90@example.in",
        last_verified_at="2026-09-28",
        stale_over_90d=False,
        suppressed=False,
        consent_tag="DPDP",
        provenance_id="prov-1",
    )
    c_91 = c_90.model_copy(update={"id": "s-91", "name": "Stale 91", "last_verified_at": "2026-09-27"})
    tagged = tag_contact_staleness([c_90, c_91], reference_date="2026-12-27")
    assert tagged[0].stale_over_90d is False
    assert tagged[1].stale_over_90d is True


# ---------------------------------------------------------------------------
# Step 5: HippoRAG 2 Personalized PageRank over RLS-Authorized Subgraphs
# ---------------------------------------------------------------------------


def test_step5_hipporag2_ppr_rls_prefilter_hop_cap_and_25_node_limit() -> None:
    from app.graph.contracts import (
        AuthContext,
        EpistemicKind,
        GraphEdgeData,
        GraphNodeData,
        HierarchyTier,
    )
    from app.graph.ppr import run_personalized_pagerank

    nodes = [
        GraphNodeData(
            id="focal",
            label="Bajaj Robotics",
            tier=HierarchyTier.LEGAL_ENTITY,
            hop=0,
            relationship="focal",
            provenance_id="p0",
            tenant_id="tenant-demo",
            territory="MH-27",
        ),
        GraphNodeData(
            id="secret-other-tenant",
            label="Competitor Leak",
            tier=HierarchyTier.TAX_UNIT,
            hop=1,
            relationship="leaked",
            provenance_id="p-sec",
            tenant_id="tenant-other",
            territory="MH-27",
        ),
    ]
    edges = [
        GraphEdgeData(
            id="e-secret",
            source="focal",
            target="secret-other-tenant",
            label="links",
            epistemic=EpistemicKind.OBSERVED_FACT,
        )
    ]

    # Add 30 valid nodes across hops 1..2 plus a hop-3 node via edge chain
    for i in range(1, 31):
        nodes.append(
            GraphNodeData(
                id=f"n-{i:02d}",
                label=f"Node {i}",
                tier=HierarchyTier.SITE_OR_LAB,
                hop=1 if i <= 15 else 2,
                relationship="branch",
                provenance_id=f"p-{i}",
                tenant_id="tenant-demo",
                territory="MH-27",
            )
        )
        parent = "focal" if i <= 15 else f"n-{i - 15:02d}"
        edges.append(
            GraphEdgeData(
                id=f"e-{i:02d}",
                source=parent,
                target=f"n-{i:02d}",
                label="child",
                epistemic=EpistemicKind.OBSERVED_FACT,
            )
        )

    # Hop 3 node must be excluded when max_hops=2
    nodes.append(
        GraphNodeData(
            id="n-hop3",
            label="Hop 3 Too Far",
            tier=HierarchyTier.SITE_OR_LAB,
            hop=2,
            relationship="deep",
            provenance_id="p-hop3",
            tenant_id="tenant-demo",
            territory="MH-27",
        )
    )
    edges.append(
        GraphEdgeData(
            id="e-hop3",
            source="n-20",
            target="n-hop3",
            label="deep",
            epistemic=EpistemicKind.OBSERVED_FACT,
        )
    )

    auth = AuthContext(subject_id="u1", tenant_id="tenant-demo", territories=["MH-27"], scopes=["ckg:read"])
    res = run_personalized_pagerank(
        nodes=nodes,
        edges=edges,
        seed_ids=["focal"],
        auth=auth,
        max_hops=2,
        max_nodes=25,
    )
    ids = {n.id for n in res.nodes}
    assert "secret-other-tenant" not in ids
    assert "n-hop3" not in ids
    assert "focal" in ids
    assert len(res.nodes) <= 25
    assert res.scores["focal"] == max(res.scores.values())
    # Deterministic ordering across runs
    res2 = run_personalized_pagerank(
        nodes=nodes,
        edges=edges,
        seed_ids=["focal"],
        auth=auth,
        max_hops=2,
        max_nodes=25,
    )
    assert [n.id for n in res.nodes] == [n.id for n in res2.nodes]
    # Reject invalid hop depth > 2
    with pytest.raises(ValueError):
        run_personalized_pagerank(nodes=nodes, edges=edges, seed_ids=["focal"], auth=auth, max_hops=3)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Step 6: India-Only / Air-Gapped PydanticAI-Compatible LLM Router
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_step6_llm_router_india_only_airgap_tiering_cache_and_spend_cap() -> None:
    from pydantic import ValidationError

    from app.workflows.llm_router import (
        LlmRouter,
        LlmRouterConfig,
        ModelTier,
        SpendCapExceededError,
        StubLlmProvider,
    )

    # Cross-region / non-India endpoints MUST be rejected
    with pytest.raises(ValidationError):
        LlmRouterConfig(provider="bedrock", region="us-east-1", airgapped_mode=False)
    with pytest.raises(ValidationError):
        LlmRouterConfig(provider="vertex", region="global", airgapped_mode=False)
    with pytest.raises(ValidationError):
        LlmRouterConfig(provider="bedrock", region="apac-southeast-1", airgapped_mode=False)

    # Cloud endpoints MUST be rejected when airgapped_mode=True
    with pytest.raises(ValidationError):
        LlmRouterConfig(provider="bedrock", region="ap-south-1", airgapped_mode=True)

    # Valid VPC India-only configs
    vpc_bedrock = LlmRouterConfig(provider="bedrock", region="ap-south-1", airgapped_mode=False)
    assert vpc_bedrock.region == "ap-south-1"
    vpc_vertex = LlmRouterConfig(provider="vertex", region="asia-south1", airgapped_mode=False)
    assert vpc_vertex.region == "asia-south1"

    # Valid air-gapped local vLLM / Ollama
    cfg = LlmRouterConfig(
        provider="ollama",
        region="local",
        airgapped_mode=True,
        fast_model="qwen2.5:7b",
        reasoning_model="qwen2.5:32b",
        tenant_spend_cap_inr=10.0,
    )
    stub = StubLlmProvider(default_text="grounded-ok", cost_per_call_inr=6.0)
    router = LlmRouter(cfg, provider=stub)

    r1 = await router.generate(
        tenant_id="tenant-demo",
        tier=ModelTier.EXTRACTION,
        prompt="Extract GSTIN",
        cache_key="k-ext-1",
    )
    assert r1.model == "qwen2.5:7b"
    assert r1.cached is False
    assert stub.call_count == 1

    # Prompt cache hit does NOT invoke provider again or consume spend cap
    r2 = await router.generate(
        tenant_id="tenant-demo",
        tier=ModelTier.EXTRACTION,
        prompt="Extract GSTIN",
        cache_key="k-ext-1",
    )
    assert r2.cached is True
    assert stub.call_count == 1
    assert router.tenant_spend_inr("tenant-demo") == 6.0

    # Synthesis tier uses reasoning model; exceeding spend cap fails closed before provider call
    with pytest.raises(SpendCapExceededError):
        await router.generate(
            tenant_id="tenant-demo",
            tier=ModelTier.SYNTHESIS,
            prompt="Synthesize brief",
            cache_key="k-syn-1",
        )
    assert stub.call_count == 1


# ---------------------------------------------------------------------------
# Step 7: Workflow 1 — Account Briefs (Hybrid, PROV-O, Fire Circuit Breaker)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_step7_account_brief_citations_fire_breaker_fallback_and_disclosures() -> None:
    import time

    from app.graph.contracts import (
        AccountRecord,
        ActiveFireInfo,
        AuthContext,
        CheckCoverageState,
        ClaimItem,
        ContestedClusterInfo,
        CoverageCheck,
        DraftOutreach,
        EpistemicKind,
        GraphEdgeData,
        GraphNodeData,
        HierarchyInfo,
        HierarchyTier,
        ProvenanceRecord,
        Stakeholder,
    )
    from app.workflows.account_brief import AccountBriefWorkflow

    prov = ProvenanceRecord(
        id="prov-1",
        epistemic=EpistemicKind.OBSERVED_FACT,
        connector="tally",
        source_label="Tally FY26 Ledger",
        sha256_prefix="deadbeef",
        valid_from="2026-04-01",
        ingested_at="2026-12-26T00:00:00Z",
        excerpt="INR 48.5L invoiced across 3 GSTINs",
        confidence=0.99,
    )
    account = AccountRecord(
        id="bajaj-precision-robotics",
        name="Bajaj Precision Robotics Pvt. Ltd.",
        industry="Robotics",
        region="Pune, Maharashtra (MH-27)",
        owner="Rohan Deshmukh",
        arr_inr_lakhs=48.5,
        tenant_id="tenant-demo",
        territory="MH-27",
        hierarchy=HierarchyInfo(
            commercial_group="Bajaj Holdings",
            legal_entity="Bajaj Precision Robotics Pvt. Ltd.",
            pan="AABCB4821K",
            gstin="27AABCB4821K1Z4",
            site_name="Chakan Plant",
        ),
        active_fire=ActiveFireInfo(
            has_fire=True,
            ticket_id="ZENDESK-8841",
            summary="P1 servo thermal fault",
            severity="P1",
        ),
        contested_cluster=ContestedClusterInfo(
            is_contested=True,
            reason="Branch GSTIN disputed",
            resolution_version=4,
        ),
        coverage_checks=[
            CoverageCheck(source="Tally Prime ERP", state=CheckCoverageState.VERIFIED, checked_at="2026-12-26"),
            CoverageCheck(source="GeM Tenders", state=CheckCoverageState.CHECKED_NONE_FOUND, checked_at="2026-12-25"),
            CoverageCheck(source="LinkedIn Live API", state=CheckCoverageState.NOT_CHECKED),
        ],
        claims=[
            ClaimItem(
                id="c-cited",
                label="FY26 Spend",
                value="INR 48.5L",
                category="commercial",
                epistemic=EpistemicKind.OBSERVED_FACT,
                stale_over_90d=False,
                last_verified_at="2026-12-26",
                provenance_id="prov-1",
            ),
            ClaimItem(
                id="c-orphan",
                label="Uncited Speculation",
                value="Should be dropped",
                category="signal",
                epistemic=EpistemicKind.AI_INFERENCE,
                stale_over_90d=False,
                last_verified_at="2026-12-26",
                provenance_id="missing-prov",
            ),
        ],
        stakeholders=[
            Stakeholder(
                id="s1",
                name="Suresh Kulkarni",
                role="VP Mfg",
                department="Ops",
                email="s@bajaj.in",
                last_verified_at="2026-12-18",
                stale_over_90d=False,
                suppressed=False,
                consent_tag="DPDP",
                provenance_id="prov-1",
            )
        ],
        graph_nodes=[
            GraphNodeData(
                id="focal",
                label="Bajaj Robotics",
                tier=HierarchyTier.LEGAL_ENTITY,
                hop=0,
                relationship="focal",
                provenance_id="prov-1",
                tenant_id="tenant-demo",
                territory="MH-27",
            ),
        ],
        graph_edges=[
            GraphEdgeData(
                id="e1", source="focal", target="focal", label="self", epistemic=EpistemicKind.OBSERVED_FACT
            )
        ],
        timeline=[],
        provenance={"prov-1": prov},
        draft_outreach=DraftOutreach(subject="Upsell", body="Buy more", target_stakeholder_id="s1"),
    )

    auth = AuthContext(subject_id="u1", tenant_id="tenant-demo", territories=["MH-27"], scopes=["ckg:read"])

    async def failing_public_fetch(account_id: str) -> str:
        raise TimeoutError("Probe42 timeout")

    wf = AccountBriefWorkflow(public_enricher=failing_public_fetch)
    t0 = time.perf_counter()
    brief = await wf.build_brief(
        account=account,
        auth=auth,
        raw_text_hits=["Invoice #402 excerpt from Tally"],
        cached_public_snapshot="MCA active as of 2026-12-24",
    )
    elapsed = time.perf_counter() - t0
    assert elapsed <= 1.0

    # Active Operational Fire circuit breaker pins banner and suppresses upsell nudges
    assert brief.active_fire_banner is not None
    assert "ZENDESK-8841" in brief.active_fire_banner
    assert brief.upsell_suppressed is True

    # Contested cluster banner surfaced
    assert brief.contested_banner == "Under Resolution Review — Unverified Rollup"

    # Uncited claims are dropped; every surfaced claim has a valid W3C PROV-O citation
    assert [c.id for c in brief.cited_claims] == ["c-cited"]
    assert brief.raw_text_evidence == ["Invoice #402 excerpt from Tally"]

    # Cached public fallback surfaced without failing brief
    assert brief.public_evidence_degraded is True
    assert brief.public_evidence_summary == "MCA active as of 2026-12-24"

    # Explicit coverage disclosures preserved
    assert brief.disclosures["GeM Tenders"] == "Checked — None Found"
    assert brief.disclosures["LinkedIn Live API"] == "Not Checked"
    assert brief.disclosures["Tally Prime ERP"] == "Verified"

    # Account with zero valid claims discloses "Insufficient Evidence"
    empty_acc = account.model_copy(update={"claims": []})
    empty_brief = await wf.build_brief(account=empty_acc, auth=auth, raw_text_hits=[])
    assert empty_brief.insufficient_evidence is True
    assert empty_brief.disclosures["Evidence Summary"] == "Insufficient Evidence"


# ---------------------------------------------------------------------------
# Step 8: Workflow 2 — Territory Queries (NL-to-Chips + Deterministic Counts)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_step8_territory_query_nl_to_chips_deterministic_counts_and_unmodeled_rejection() -> None:
    from app.graph.contracts import (
        AccountRecord,
        ActiveFireInfo,
        ClaimItem,
        ContestedClusterInfo,
        DraftOutreach,
        EpistemicKind,
        HierarchyInfo,
    )
    from app.workflows.territory_query import TerritoryQueryWorkflow

    def make_acc(acc_id: str, region: str, industry: str, arr: float, has_fire: bool, gem: bool = False) -> AccountRecord:
        claims = (
            [
                ClaimItem(
                    id=f"c-{acc_id}",
                    label="Active GeM Bid",
                    value="Bid #GEM/2026/001",
                    category="statutory",
                    epistemic=EpistemicKind.OBSERVED_FACT,
                    stale_over_90d=False,
                    last_verified_at="2026-12-20",
                    provenance_id="p1",
                )
            ]
            if gem
            else []
        )
        return AccountRecord(
            id=acc_id,
            name=acc_id.replace("-", " ").title(),
            industry=industry,
            region=region,
            owner="Rohan",
            arr_inr_lakhs=arr,
            hierarchy=HierarchyInfo(
                commercial_group="Group", legal_entity="Legal", pan="AABCB4821K", gstin="27AABCB4821K1Z4", site_name="Site"
            ),
            active_fire=ActiveFireInfo(has_fire=has_fire, ticket_id="T1" if has_fire else None),
            contested_cluster=ContestedClusterInfo(is_contested=False),
            claims=claims,
            draft_outreach=DraftOutreach(subject="s", body="b", target_stakeholder_id="stk"),
        )

    accounts = [
        make_acc("bajaj-pune", "Pune, Maharashtra (MH-27)", "Industrial Robotics", 48.5, has_fire=True),
        make_acc("ather-hosur", "Hosur, Tamil Nadu (TN-33)", "EV Powertrain", 62.0, has_fire=False),
        make_acc("iitm-lab", "Chennai, Tamil Nadu (TN-33)", "Academic Research", 15.5, has_fire=False, gem=True),
    ]

    wf = TerritoryQueryWorkflow()
    chips = wf.compile_chips("Tamil Nadu or Maharashtra accounts with no active fire")
    assert {c.id for c in chips} == {"c-tn", "c-mh", "c-fire"}

    res = await wf.execute(
        accounts=accounts,
        query="Tamil Nadu or Maharashtra accounts with no active fire",
        hops=2,
    )
    assert res.total_count == 2
    assert res.total_arr_inr_lakhs == 77.5
    assert [a.id for a in res.results] == ["ather-hosur", "iitm-lab"]

    # Unmodeled metric request MUST be explicitly rejected instead of guessed
    bad = await wf.execute(accounts=accounts, query="sort by employee happiness score", hops=1)
    assert bad.unsupported_metric is not None
    assert "employee happiness" in bad.unsupported_metric.lower()

    # LLM summary failure degrades gracefully while preserving deterministic table/counts
    async def failing_summary(prompt: str) -> str:
        raise RuntimeError("LLM timeout")

    wf_degraded = TerritoryQueryWorkflow(summarizer=failing_summary)
    res_d = await wf_degraded.execute(accounts=accounts, query="GeM tender accounts", hops=2)
    assert res_d.total_count == 1
    assert res_d.results[0].id == "iitm-lab"
    assert res_d.summary == "Summary unavailable — inspect matched records below"


# ---------------------------------------------------------------------------
# Step 9: Workflow 3 — Lead Discovery (DPDP Suppression Gate)
# ---------------------------------------------------------------------------


def test_step9_lead_discovery_dpdp_suppression_minor_exclusion_and_epistemic_labels() -> None:
    from app.graph.contracts import (
        AccountRecord,
        ActiveFireInfo,
        ClaimItem,
        ContestedClusterInfo,
        DraftOutreach,
        EpistemicKind,
        HierarchyInfo,
        Stakeholder,
    )
    from app.workflows.lead_discovery import LeadDiscoveryWorkflow

    class FakeSuppressionChecker:
        def is_suppressed(self, identifier: str) -> tuple[bool, str | None]:
            if identifier.lower() == "tombstoned@bajajrobotics.in":
                return True, "DPDP Erasure Tombstone"
            return False, None

    account = AccountRecord(
        id="bajaj-precision-robotics",
        name="Bajaj Precision Robotics Pvt. Ltd.",
        industry="Industrial Robotics & Cobots",
        region="Pune, Maharashtra (MH-27)",
        owner="Rohan",
        arr_inr_lakhs=48.5,
        hierarchy=HierarchyInfo(
            commercial_group="Bajaj Holdings",
            legal_entity="Bajaj Precision Robotics Pvt. Ltd.",
            pan="AABCB4821K",
            gstin="27AABCB4821K1Z4",
            site_name="Chakan Plant",
        ),
        active_fire=ActiveFireInfo(has_fire=False),
        contested_cluster=ContestedClusterInfo(is_contested=False),
        claims=[
            ClaimItem(
                id="c-ros",
                label="Technographic Stack",
                value="ROS2 Humble + Jetson Orin",
                category="technical",
                epistemic=EpistemicKind.OBSERVED_FACT,
                stale_over_90d=False,
                last_verified_at="2026-12-20",
                provenance_id="prov-1",
            )
        ],
        stakeholders=[
            Stakeholder(
                id="s-ok",
                name="Priya Nair",
                role="Lead Hardware Architect",
                department="R&D",
                email="priya@bajajrobotics.in",
                last_verified_at="2026-12-22",
                stale_over_90d=False,
                suppressed=False,
                consent_tag="DPDP Sec 3(c)(ii)",
                provenance_id="prov-1",
            ),
            Stakeholder(
                id="s-bounce",
                name="Amitabh Joshi",
                role="Former Procurement",
                department="Supply Chain",
                email="bounce@bajajrobotics.in",
                last_verified_at="2026-06-10",
                stale_over_90d=True,
                suppressed=True,
                suppression_reason="Hard bounce 550",
                consent_tag="DPDP Suppressed",
                provenance_id="prov-1",
            ),
            Stakeholder(
                id="s-tomb",
                name="Erased User",
                role="Buyer",
                department="Ops",
                email="tombstoned@bajajrobotics.in",
                last_verified_at="2026-12-01",
                stale_over_90d=False,
                suppressed=False,
                consent_tag="Withdrawn",
                provenance_id="prov-1",
            ),
            Stakeholder(
                id="s-minor",
                name="School Student",
                role="Club Member",
                department="STEAM",
                email="student@school.edu.in",
                last_verified_at="2026-12-01",
                stale_over_90d=False,
                suppressed=False,
                consent_tag="B2C Minor",
                provenance_id="prov-1",
                is_minor_or_b2c_student=True,
            ),
        ],
        draft_outreach=DraftOutreach(subject="s", body="b", target_stakeholder_id="s-ok"),
    )

    wf = LeadDiscoveryWorkflow(suppression_checker=FakeSuppressionChecker())
    result = wf.discover(accounts=[account], icp_keywords=["robotics"], technographic_keywords=["ros2"])

    assert len(result.candidates) == 1
    assert result.candidates[0].stakeholder_id == "s-ok"
    assert result.candidates[0].provenance_id == "prov-1"
    assert result.candidates[0].epistemic == EpistemicKind.AI_INFERENCE
    assert result.suppressed_count == 2
    assert result.minor_excluded_count == 1
    # Never leak suppressed or minor PII emails in discovery output
    serialized = result.model_dump_json()
    assert "tombstoned@bajajrobotics.in" not in serialized
    assert "bounce@bajajrobotics.in" not in serialized
    assert "student@school.edu.in" not in serialized


# ---------------------------------------------------------------------------
# Step 10: Workflow 4 — Next-Need Signals (Dedupe, Budgets, Fire/DPDP Suppress)
# ---------------------------------------------------------------------------


def test_step10_next_need_signals_dedupe_burn_budget_and_suppression() -> None:
    from app.graph.contracts import (
        AccountRecord,
        ActiveFireInfo,
        ContestedClusterInfo,
        DraftOutreach,
        EpistemicKind,
        HierarchyInfo,
        SignalItem,
    )
    from app.workflows.next_need_signals import NextNeedSignalWorkflow

    def make_acc(acc_id: str, owner: str, has_fire: bool, ticket: str | None = None) -> AccountRecord:
        return AccountRecord(
            id=acc_id,
            name=acc_id,
            industry="Automation",
            region="MH-27",
            owner=owner,
            arr_inr_lakhs=20.0,
            hierarchy=HierarchyInfo(
                commercial_group="G", legal_entity="L", pan="AABCB4821K", gstin="27AABCB4821K1Z4", site_name="S"
            ),
            active_fire=ActiveFireInfo(has_fire=has_fire, ticket_id=ticket),
            contested_cluster=ContestedClusterInfo(is_contested=False),
            draft_outreach=DraftOutreach(subject="s", body="b", target_stakeholder_id="stk"),
        )

    def make_sig(
        sig_id: str,
        acc_id: str,
        title: str,
        bucket: str = "Expansion",
        owner: str = "Rohan",
        tier: str = "daily_digest",
        dpdp: bool = False,
    ) -> SignalItem:
        return SignalItem(
            id=sig_id,
            account_id=acc_id,
            account_name=acc_id,
            title=title,
            bucket=bucket,  # type: ignore[arg-type]
            owner=owner,
            detected_at="2026-12-26",
            actionable=True,
            suppressed_by_fire=False,
            suppressed_by_dpdp=dpdp,
            epistemic=EpistemicKind.AI_INFERENCE,
            severity_tier=tier,  # type: ignore[arg-type]
            recommended_action="Review draft",
            draft_subject="Draft",
            draft_body="Body",
            provenance_summary="Tally + ERP",
        )

    accounts = {
        "acc-fire": make_acc("acc-fire", "Rohan", has_fire=True, ticket="ZENDESK-8841"),
        "acc-ok-1": make_acc("acc-ok-1", "Rohan", has_fire=False),
        "acc-ok-2": make_acc("acc-ok-2", "Rohan", has_fire=False),
    }
    raw_signals = [
        # Duplicate pair — should collapse to 1
        make_sig("s1", "acc-ok-1", "Q1 Reorder Gap", bucket="Expansion", tier="critical_push"),
        make_sig("s1-dup", "acc-ok-1", "Q1 Reorder Gap", bucket="Expansion", tier="daily_digest"),
        # Second actionable signal for Rohan (will exceed per_owner_budget=1 and demote to weekly_review)
        make_sig("s2", "acc-ok-2", "Servo Upgrade", bucket="Hardware Design-In", tier="daily_digest"),
        # Commercial signal on account with active fire -> MUST be suppressed_by_fire
        make_sig("s3", "acc-fire", "Expansion Pitch", bucket="Expansion", tier="daily_digest"),
        # DPDP suppressed signal -> MUST stay suppressed_by_dpdp & non-actionable
        make_sig("s4", "acc-ok-2", "Opted-out contact ping", bucket="Expansion", dpdp=True),
    ]

    wf = NextNeedSignalWorkflow(per_owner_daily_budget=1)
    out = wf.evaluate(raw_signals, accounts=accounts)

    by_id = {s.id: s for s in out}
    # Deduplicated
    assert "s1" in by_id and "s1-dup" not in by_id
    # Critical push retained inside budget
    assert by_id["s1"].actionable is True
    assert by_id["s1"].severity_tier == "critical_push"
    # Over budget demoted to weekly_review (still visible, not lost)
    assert by_id["s2"].severity_tier == "weekly_review"
    # Active-fire suppression enforced with ticket reason
    assert by_id["s3"].suppressed_by_fire is True
    assert by_id["s3"].actionable is False
    assert by_id["s3"].suppression_reason is not None and "ZENDESK-8841" in by_id["s3"].suppression_reason
    # DPDP suppression enforced
    assert by_id["s4"].suppressed_by_dpdp is True
    assert by_id["s4"].actionable is False


# ---------------------------------------------------------------------------
# Step 11: FastAPI REST / SSE Routers & main.py
# ---------------------------------------------------------------------------


def test_step11_fastapi_rest_and_sse_endpoints_match_frontend_contract() -> None:
    from fastapi.testclient import TestClient

    from app.main import create_app

    app = create_app()
    client = TestClient(app)

    assert client.get("/health").status_code == 200

    # Accounts
    accounts_resp = client.get("/api/accounts")
    assert accounts_resp.status_code == 200
    accounts = accounts_resp.json()
    assert len(accounts) >= 2
    assert "arrInrLakhs" in accounts[0]
    assert "activeFire" in accounts[0]

    acc_id = accounts[0]["id"]
    detail_resp = client.get(f"/api/accounts/{acc_id}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["id"] == acc_id
    assert client.get("/api/accounts/does-not-exist").status_code == 404

    # Account Brief SSE stream
    stream_resp = client.get(f"/api/accounts/{acc_id}/stream")
    assert stream_resp.status_code == 200
    assert stream_resp.headers["content-type"].startswith("text/event-stream")
    assert stream_resp.headers.get("x-accel-buffering") == "no"
    assert "event: brief" in stream_resp.text

    # Territory query REST & SSE
    tq_resp = client.post(
        "/api/territory/query",
        json={"query": "Tamil Nadu or Maharashtra accounts with no active fire", "hops": 2},
    )
    assert tq_resp.status_code == 200
    tq_data = tq_resp.json()
    assert "chips" in tq_data and "totalCount" in tq_data and "totalArrInrLakhs" in tq_data

    tq_stream = client.post(
        "/api/territory/query/stream",
        json={"query": "Tamil Nadu accounts", "hops": 1},
    )
    assert tq_stream.status_code == 200
    assert "event: chips" in tq_stream.text
    assert "event: results" in tq_stream.text
    assert "event: done" in tq_stream.text

    # Signals & draft approval
    sig_resp = client.get("/api/signals")
    assert sig_resp.status_code == 200
    assert len(sig_resp.json()) >= 1

    approve_resp = client.post("/api/drafts/draft-1/approve")
    assert approve_resp.status_code == 200
    assert approve_resp.json() == {"id": "draft-1", "approved": True}

    # Stewardship matches & adjudication
    matches_resp = client.get("/api/stewardship/matches")
    assert matches_resp.status_code == 200
    match_id = matches_resp.json()[0]["id"]
    adj_resp = client.post(f"/api/stewardship/matches/{match_id}/adjudicate", json={"decision": "split"})
    assert adj_resp.status_code == 200
    assert adj_resp.json() == {"id": match_id, "status": "split"}
    assert client.post(f"/api/stewardship/matches/{match_id}/adjudicate", json={"decision": "invalid"}).status_code == 422

    # Stewardship flags CRUD
    flags_resp = client.get("/api/stewardship/flags")
    assert flags_resp.status_code == 200
    create_flag = client.post(
        "/api/stewardship/flags",
        json={
            "accountId": acc_id,
            "accountName": accounts[0]["name"],
            "claimLabel": "Payment Terms",
            "note": "Check Tally Net 60",
            "reportedBy": "Rohan Deshmukh",
        },
    )
    assert create_flag.status_code == 201
    new_flag_id = create_flag.json()["id"]
    assert create_flag.json()["status"] == "open"
    res_flag = client.post(f"/api/stewardship/flags/{new_flag_id}/resolve")
    assert res_flag.status_code == 200
    assert res_flag.json() == {"id": new_flag_id, "status": "resolved"}

    # Shadow-mode onboarding preview
    preview_resp = client.post(
        "/api/onboarding/preview",
        json={"sources": ["tally_fy26_ledger.ndjson", "hubspot_export.csv"]},
    )
    assert preview_resp.status_code == 200
    preview = preview_resp.json()
    assert preview["zeroMutations"] is True
    assert preview["flagshipAccountId"] == acc_id


# ---------------------------------------------------------------------------
# Step 12: Stateless Streamable-HTTP MCP Server (/mcp)
# ---------------------------------------------------------------------------


def test_step12_stateless_mcp_oauth_rls_readonly_tools_and_pseudonymous_audit() -> None:
    from fastapi.testclient import TestClient

    from app.graph.contracts import AuditEvent, AuthContext
    from app.main import create_app
    from app.mcp.auth import InsufficientScopeError, InvalidTokenError

    audit_events: list[AuditEvent] = []

    class TestAuditSink:
        def record(self, event: AuditEvent) -> None:
            audit_events.append(event)

        def list_events(self, tenant_id: str, *, limit: int = 100, offset: int = 0) -> list[AuditEvent]:
            return [e for e in reversed(audit_events) if e.tenant_id == tenant_id][offset : offset + limit]

    class TestTokenVerifier:
        def verify_bearer(self, token: str, required_audience: str, required_scope: str) -> AuthContext:
            if token == "valid-mh-reader":
                if required_audience != "https://ckg.local/mcp":
                    raise InsufficientScopeError("Wrong audience")
                if required_scope != "ckg:read":
                    raise InsufficientScopeError("Missing scope")
                return AuthContext(
                    subject_id="sub-pseudo-rohan",
                    tenant_id="tenant-demo",
                    territories=["MH-27"],
                    scopes=["ckg:read"],
                )
            if token == "wrong-aud-token":
                raise InsufficientScopeError("RFC 8707 audience mismatch")
            raise InvalidTokenError("Invalid bearer token")

    app = create_app(
        token_verifier=TestTokenVerifier(),
        audit_logger=TestAuditSink(),
    )
    client = TestClient(app)

    # Missing Bearer -> 401 with RFC 9728 WWW-Authenticate hint
    unauth = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert unauth.status_code == 401
    assert "resource_metadata" in unauth.headers.get("www-authenticate", "")

    # Invalid token -> 401
    bad_tok = client.post(
        "/mcp",
        headers={"Authorization": "Bearer secret-invalid-tok"},
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
    )
    assert bad_tok.status_code == 401

    # Wrong aud / scope -> 403
    wrong_aud = client.post(
        "/mcp",
        headers={"Authorization": "Bearer wrong-aud-token"},
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
    )
    assert wrong_aud.status_code == 403

    # GET /mcp -> 405 (stateless Streamable HTTP)
    assert client.get("/mcp").status_code == 405

    auth_headers = {"Authorization": "Bearer valid-mh-reader"}

    # Stateless initialize (no session ID issued or required)
    init_resp = client.post(
        "/mcp",
        headers=auth_headers,
        json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25"}},
    )
    assert init_resp.status_code == 200
    assert "mcp-session-id" not in {k.lower() for k in init_resp.headers}
    assert init_resp.json()["result"]["serverInfo"]["name"] == "customer-knowledge-graph-mcp"

    # Read-only default tools only
    list_resp = client.post(
        "/mcp",
        headers=auth_headers,
        json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
    )
    assert list_resp.status_code == 200
    tool_names = [t["name"] for t in list_resp.json()["result"]["tools"]]
    assert set(tool_names) == {
        "get_account_brief",
        "query_territory",
        "list_signals",
        "discover_leads",
        "lookup_account",
        "discover_public_leads",
        "get_next_need_inference",
    }

    # Authorized call returns MH-27 brief
    call_ok = client.post(
        "/mcp",
        headers=auth_headers,
        json={
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "get_account_brief", "arguments": {"account_id": "bajaj-precision-robotics"}},
        },
    )
    assert call_ok.status_code == 200
    assert call_ok.json()["result"]["structuredContent"]["accountId"] == "bajaj-precision-robotics"

    # Delegated RLS blocks TN-33 account for MH-27-only caller
    call_rls = client.post(
        "/mcp",
        headers=auth_headers,
        json={
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {"name": "get_account_brief", "arguments": {"account_id": "kavach-ev-powertrains"}},
        },
    )
    assert call_rls.status_code == 200
    assert call_rls.json()["error"]["code"] == -32004

    # Write/unknown tool denied
    call_write = client.post(
        "/mcp",
        headers=auth_headers,
        json={
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {"name": "send_cold_email", "arguments": {"to": "victim@example.in"}},
        },
    )
    assert call_write.status_code == 200
    assert call_write.json()["error"]["code"] == -32601

    # Audit log checks: tool calls logged with pseudonymous actor ID, zero raw tokens/emails
    assert len(audit_events) >= 3
    audit_blob = " ".join(e.model_dump_json() for e in audit_events)
    assert "sub-pseudo-rohan" in audit_blob
    assert "valid-mh-reader" not in audit_blob
    assert "secret-invalid-tok" not in audit_blob
    assert "victim@example.in" not in audit_blob
    assert "s.kulkarni@bajajrobotics.in" not in audit_blob

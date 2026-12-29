"""Phase 13 TDD tests: plain-English explanations on inferred facts and explicit 'unknown' state."""
from __future__ import annotations

import asyncio
from datetime import UTC, datetime

from app.er.corroboration import SourceObservation, compute_corroboration
from app.graph.contracts import (
    AccountRecord,
    ActiveFireInfo,
    AuthContext,
    ClaimItem,
    ContestedClusterInfo,
    DraftOutreach,
    EpistemicKind,
    ExternalSignalRecord,
    HierarchyInfo,
    PostalAddress,
    ProvenanceRecord,
    PublicProspectRecord,
)
from app.workflows.account_brief import AccountBriefWorkflow
from app.workflows.lead_discovery import discover_public_lookalikes
from app.workflows.next_need_signals import infer_account_next_needs
from app.workflows.objection_coach import build_readiness_coach

NOW = datetime(2026, 12, 29, 9, 0, 0, tzinfo=UTC)


def _thin_account(acc_id: str = "thin-1") -> AccountRecord:
    return AccountRecord(
        id=acc_id,
        name="Silent Shell Pvt Ltd",
        industry="Unknown",
        region="Pune, Maharashtra",
        owner="Rohan Kulkarni",
        arr_inr_lakhs=0.0,
        hierarchy=HierarchyInfo(
            commercial_group="Silent Shell",
            legal_entity="Silent Shell Pvt Ltd",
            pan="AABCS1111A",
            gstin="27AABCS1111A1Z1",
            site_name="Pune",
        ),
        active_fire=ActiveFireInfo(has_fire=False),
        contested_cluster=ContestedClusterInfo(is_contested=False),
        draft_outreach=DraftOutreach(
            subject="Intro",
            body="Hello",
            target_stakeholder_id="stk-none",
        ),
    )


def test_corroboration_emits_plain_english_explanation_and_empty_unknown() -> None:
    empty = compute_corroboration("empty:fact", [], now=NOW)
    assert empty.uncertainty_label == "unknown"
    assert empty.explanation and len(empty.explanation) > 15
    assert "no observations" in empty.explanation.lower() or "no source" in empty.explanation.lower()

    disputed = compute_corroboration(
        "payment_terms",
        [
            SourceObservation("tally_prime", "Net 60", 0.85, "2026-12-20"),
            SourceObservation("hubspot", "Net 45", 0.80, "2026-12-19"),
        ],
        now=NOW,
    )
    assert disputed.uncertainty_label == "disputed"
    assert disputed.explanation is not None
    assert "conflict" in disputed.explanation.lower() or "disagree" in disputed.explanation.lower()
    assert "2" in disputed.explanation

    stale_unreach = compute_corroboration(
        "tender:1",
        [SourceObservation("gem_public_tenders", "EV Bid", 0.88, "2026-08-01")],
        unreachable_sources={"gem_public_tenders"},
        now=NOW,
    )
    assert stale_unreach.explanation is not None
    assert "stale" in stale_unreach.explanation.lower()
    assert "unreachable" in stale_unreach.explanation.lower() or "penalty" in stale_unreach.explanation.lower()


def test_thin_evidence_account_outputs_explicit_unknown_state() -> None:
    thin = _thin_account()
    nn = infer_account_next_needs(thin, [thin], now=NOW)
    assert nn.buying_stage == "unknown"
    assert nn.inferred_industry == "unknown"
    assert nn.inferred_industry_confidence == 0.0
    assert nn.uncertainty_label == "unknown"
    assert nn.stage_explanation and len(nn.stage_explanation) > 15
    assert nn.industry_explanation and len(nn.industry_explanation) > 15

    auth = AuthContext(subject_id="u", tenant_id="tenant-demo", is_admin=True, allow_unrestricted_territories=True)
    brief = asyncio.run(AccountBriefWorkflow().build_brief(account=thin, auth=auth, now=NOW))
    assert brief.insufficient_evidence is True
    assert brief.what_to_pitch is not None
    assert brief.what_to_pitch["status"] == "unknown"
    assert brief.what_to_pitch["buyingStage"] == "unknown"
    assert brief.what_to_pitch["inferredIndustry"] == "unknown"
    assert brief.what_to_pitch["uncertaintyLabel"] == "unknown"
    assert brief.what_to_pitch["stageExplanation"]
    assert brief.what_to_pitch["industryExplanation"]


def test_weak_single_source_account_below_045_outputs_unknown() -> None:
    acc = _thin_account("weak-1").model_copy(
        update={
            "industry": "Industrial Robotics",
            "external_signals": [
                ExternalSignalRecord(
                    id="sig-weak-1",
                    signal_kind="hiring",
                    title="Unverified blog rumor",
                    summary="Single weak mention",
                    product_categories=["Servo Drives"],
                    observed_at="2026-12-20",
                    last_seen_at="2026-12-20",
                    source_label="unknown_blog",
                    source_weight=0.38,
                    provenance_id="prov-w1",
                    valid_from="2026-12-20",
                    ingested_at="2026-12-20T00:00:00Z",
                )
            ],
            "provenance": {
                "prov-w1": ProvenanceRecord(
                    id="prov-w1",
                    epistemic=EpistemicKind.AI_INFERENCE,
                    connector="blog",
                    source_label="unknown_blog",
                    sha256_prefix="abc123",
                    valid_from="2026-12-20",
                    ingested_at="2026-12-20T00:00:00Z",
                    excerpt="Blog post",
                    confidence=0.38,
                )
            },
        }
    )
    nn = infer_account_next_needs(acc, [acc], now=NOW)
    assert nn.buying_stage == "unknown"
    assert nn.inferred_industry == "unknown"
    assert nn.uncertainty_label == "unknown"
    assert nn.likely_next_needs
    assert nn.likely_next_needs[0].explanation and len(nn.likely_next_needs[0].explanation) > 15


def test_ai_inference_claims_lookalikes_and_coach_expose_plain_english_explanations() -> None:
    acc = _thin_account("rich-1").model_copy(
        update={
            "industry": "Robotics Automation",
            "claims": [
                ClaimItem(
                    id="cl-ai-1",
                    label="Likely Servo Demand",
                    value="High Q1 expansion likelihood",
                    category="signal",
                    epistemic=EpistemicKind.AI_INFERENCE,
                    last_verified_at="2026-12-20",
                    provenance_id="prov-1",
                )
            ],
            "provenance": {
                "prov-1": ProvenanceRecord(
                    id="prov-1",
                    epistemic=EpistemicKind.AI_INFERENCE,
                    connector="inference",
                    source_label="Internal Signals",
                    sha256_prefix="deadbeef",
                    valid_from="2026-12-20",
                    ingested_at="2026-12-20T00:00:00Z",
                    excerpt="Tender + hiring observed",
                    confidence=0.78,
                )
            },
            "external_signals": [
                ExternalSignalRecord(
                    id="sig-1",
                    signal_kind="tender",
                    title="GeM Robotics Bid",
                    summary="Public tender for servo axes",
                    hsn_codes=["8501"],
                    product_categories=["Servo Drives"],
                    observed_at="2026-12-20",
                    last_seen_at="2026-12-20",
                    source_label="gem_public_tenders",
                    source_weight=0.88,
                    provenance_id="prov-1",
                    valid_from="2026-12-20",
                    ingested_at="2026-12-20T00:00:00Z",
                )
            ],
        }
    )
    auth = AuthContext(subject_id="u", tenant_id="tenant-demo", is_admin=True, allow_unrestricted_territories=True)
    brief = asyncio.run(AccountBriefWorkflow().build_brief(account=acc, auth=auth, now=NOW))
    ai_claims = [c for c in brief.cited_claims if c.epistemic == EpistemicKind.AI_INFERENCE]
    assert ai_claims and ai_claims[0].explanation and len(ai_claims[0].explanation) > 15

    prospect = PublicProspectRecord(
        id="p-1",
        company_name="Future Robotics LLP",
        legal_entity="Future Robotics LLP",
        industry="Robotics Automation",
        address=PostalAddress(
            street="Plot 5",
            city="Pune",
            district="Pune",
            state="Maharashtra",
            state_code="27",
            pin_code="411026",
        ),
        product_categories=["Servo Drives"],
        hsn_codes=["8501"],
        order_count=0,
        last_seen_at="2026-12-20",
    )
    discovered = discover_public_lookalikes([acc], [prospect], top_k=5)
    assert discovered.leads
    assert discovered.leads[0].explanation and len(discovered.leads[0].explanation) > 20

    coach = build_readiness_coach(acc)
    assert coach.explanation and len(coach.explanation) > 15

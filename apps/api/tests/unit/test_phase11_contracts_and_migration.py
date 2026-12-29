"""Phase 11 TDD: Frozen domain contracts and Alembic migration 0008 tests."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory

from app.graph import contracts as c

API_DIR = Path(__file__).resolve().parents[2]


def _load_0008():
    mig_path = API_DIR / "alembic" / "versions" / "0008_evidence_reviews_and_source_docs.py"
    assert mig_path.exists(), "Missing migration 0008_evidence_reviews_and_source_docs.py"
    spec = importlib.util.spec_from_file_location("mig_0008", mig_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_graph_edge_data_bitemporal_and_provenance_serialization() -> None:
    edge = c.GraphEdgeData(
        id="e-1",
        source="n-1",
        target="n-2",
        label="owns",
        epistemic=c.EpistemicKind.OBSERVED_FACT,
        relationship_kind="ownership",
        provenance_id="prov-e-1",
        confidence=0.92,
        valid_from="2024-04-01",
        valid_until="2026-03-31",
        ingested_at="2024-04-02T10:00:00Z",
        invalidated_at=None,
        diff_state="modified",
    )
    dumped = edge.model_dump(by_alias=True)
    assert dumped["provenanceId"] == "prov-e-1"
    assert dumped["relationshipKind"] == "ownership"
    assert dumped["confidence"] == 0.92
    assert dumped["validFrom"] == "2024-04-01"
    assert dumped["validUntil"] == "2026-03-31"
    assert dumped["ingestedAt"] == "2024-04-02T10:00:00Z"
    assert dumped["invalidatedAt"] is None
    assert dumped["diffState"] == "modified"


def test_graph_node_data_person_and_bitemporal_fields() -> None:
    node = c.GraphNodeData(
        id="person-1",
        label="Dr. Neha Gokhale",
        tier="PERSON",
        entity_kind="person",
        hop=1,
        relationship="champion",
        account_id="kavach-ev-powertrains",
        role="VP Autonomy & Controls",
        department="Engineering",
        email="n.gokhale@kavachev.in",
        is_champion=True,
        is_blocker=False,
        job_changed=True,
        stale_over_90d=False,
        suppressed=False,
        provenance_id="prov-p-1",
        direct_claim_ids=["claim-1"],
        inherited_provenance_ids=["prov-grp-1"],
        valid_from="2025-01-15",
        valid_until=None,
        ingested_at="2025-01-16T08:00:00Z",
        invalidated_at=None,
        diff_state="added",
    )
    dumped = node.model_dump(by_alias=True)
    assert dumped["entityKind"] == "person"
    assert dumped["tier"] == "PERSON"
    assert dumped["accountId"] == "kavach-ev-powertrains"
    assert dumped["isChampion"] is True
    assert dumped["jobChanged"] is True
    assert dumped["directClaimIds"] == ["claim-1"]
    assert dumped["inheritedProvenanceIds"] == ["prov-grp-1"]
    assert dumped["diffState"] == "added"


def test_account_record_rich_collections_and_bundle_models() -> None:
    inv = c.InvoiceRecord(
        id="inv-1",
        number="INV-2026-001",
        amount_inr_lakhs=12.5,
        status="paid",
        issued_at="2026-04-10",
        due_at="2026-06-09",
        valid_from="2026-04-10",
        provenance_id="prov-inv-1",
        epistemic=c.EpistemicKind.OBSERVED_FACT,
    )
    contract = c.ContractRecord(
        id="ctr-1",
        title="FY26 Annual Supply MSA",
        value_inr_lakhs=48.5,
        status="active",
        start_date="2026-04-01",
        end_date="2027-03-31",
        payment_terms="Net 60",
        valid_from="2026-04-01",
        provenance_id="prov-ctr-1",
        epistemic=c.EpistemicKind.OBSERVED_FACT,
    )
    deal = c.DealRecord(
        id="deal-1",
        title="Q2 Servo Expansion",
        stage="proposal",
        amount_inr_lakhs=24.0,
        expected_close="2027-02-28",
        valid_from="2026-10-01",
        provenance_id="prov-deal-1",
        epistemic=c.EpistemicKind.OBSERVED_FACT,
    )
    ticket = c.SupportTicketRecord(
        id="tkt-1",
        ticket_ref="ZENDESK-8841",
        severity="P1",
        status="open",
        summary="Thermal fault",
        opened_at="2026-12-27",
        valid_from="2026-12-27",
        provenance_id="prov-tkt-1",
        epistemic=c.EpistemicKind.OBSERVED_FACT,
    )
    bom = c.BomItemRecord(
        id="bom-1",
        part_number="JETSON-AGX-XAVIER",
        description="Compute Module",
        quantity=250,
        lifecycle_status="EOL",
        valid_from="2026-12-22",
        provenance_id="prov-bom-1",
        epistemic=c.EpistemicKind.OBSERVED_FACT,
    )
    tender = c.TenderRecord(
        id="tnd-1",
        reference_id="GEM/2026/B/884210",
        portal="GeM",
        title="48V Traction Controllers",
        value_inr_lakhs=140.0,
        status="active",
        published_at="2026-12-01",
        valid_from="2026-12-01",
        provenance_id="prov-tnd-1",
        epistemic=c.EpistemicKind.OBSERVED_FACT,
    )
    comm = c.CommunicationRecord(
        id="com-1",
        channel="email",
        direction="inbound",
        subject="Pilot DFM Sign-off",
        excerpt="Attached revised Gerber v3 files for Chakan cell 3.",
        occurred_at="2026-12-22T09:10:00Z",
        valid_from="2026-12-22",
        provenance_id="prov-com-1",
        epistemic=c.EpistemicKind.OBSERVED_FACT,
    )

    acc = c.AccountRecord(
        id="acc-test",
        name="Test Industrial",
        industry="Manufacturing",
        region="Pune (MH-27)",
        owner="Rohan Deshmukh",
        arr_inr_lakhs=48.5,
        hierarchy=c.HierarchyInfo(
            commercial_group="Test Group",
            legal_entity="Test Industrial Pvt Ltd",
            pan="AABCT1234K",
            gstin="27AABCT1234K1Z5",
            site_name="Pune Plant",
        ),
        active_fire=c.ActiveFireInfo(has_fire=False),
        contested_cluster=c.ContestedClusterInfo(is_contested=False),
        draft_outreach=c.DraftOutreach(subject="s", body="b", target_stakeholder_id="stk-1"),
        invoices=[inv],
        contracts=[contract],
        deals=[deal],
        tickets=[ticket],
        bom_items=[bom],
        tenders=[tender],
        communications=[comm],
    )
    assert len(acc.invoices) == 1
    assert len(acc.contracts) == 1
    assert len(acc.deals) == 1
    assert len(acc.tickets) == 1
    assert len(acc.bom_items) == 1
    assert len(acc.tenders) == 1
    assert len(acc.communications) == 1

    # Evidence + BiTemporal + GlobalGraph models
    doc = c.SourceDocumentRecord(
        doc_id="doc-1",
        episode_id="00000000-0000-0000-0000-000000000001",
        source_system="tally_prime",
        title="FY26 Ledger Export",
        mime_type="text/plain",
        body_text="Invoice INV-2026-001 INR 12.5L",
        payload_hash="a" * 64,
        valid_from="2026-04-10",
        ingested_at="2026-04-11T09:00:00Z",
    )
    review = c.EvidenceReviewRecord(
        review_id="rev-1",
        account_id="acc-test",
        provenance_id="prov-inv-1",
        action="verified",
        note="Checked against Tally export",
        actor_id="user-1",
        created_at="2026-12-29T00:00:00Z",
    )
    bundle = c.EvidenceInspectorBundle(
        account_id="acc-test",
        subject_kind="node",
        subject_id="n-1",
        subject_label="Test Plant",
        direct_claims=[],
        inherited_claims=[],
        sources=[],
        conflicts=[],
        source_document=doc,
        reviews=[review],
    )
    assert bundle.model_dump(by_alias=True)["sourceDocument"]["docId"] == "doc-1"

    summary = c.BiTemporalDiffSummary(added=2, modified=1, superseded=1, disputed=0, unchanged=5)
    milestone = c.TimelineMilestone(
        id="ms-1",
        date="2026-12-27",
        label="P1 Fire Opened",
        category="Support",
        account_id="acc-test",
    )
    g_resp = c.GlobalGraphResponse(
        nodes=[],
        edges=[],
        milestones=[milestone],
        diff_summary=summary,
        as_of="2026-12-29",
        system_as_of="2026-12-29",
        total_conglomerates=6,
        total_company_nodes=60,
        total_person_nodes=65,
    )
    assert g_resp.model_dump(by_alias=True)["diffSummary"]["added"] == 2


def test_migration_0008_schema_rls_grants_and_downgrade(monkeypatch: pytest.MonkeyPatch) -> None:
    mod = _load_0008()
    assert mod.revision == "0008_evidence_reviews_docs"
    assert mod.down_revision == "0007_writebacks_and_phase6_rls"

    cfg = Config(str(API_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(API_DIR / "alembic"))
    script = ScriptDirectory.from_config(cfg)
    assert script.get_heads() == ["0009_commerce_er_prospects_dpdp"]

    executed: list[str] = []
    monkeypatch.setattr(mod.op, "execute", lambda sql: executed.append(str(sql)))
    mod.upgrade()
    joined = "\n".join(executed)

    for table in ("ckg_evidence_reviews", "ckg_source_documents"):
        assert f"CREATE TABLE IF NOT EXISTS {table}" in joined
        assert f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;" in joined
        assert f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY;" in joined
        assert f"p_tenant_isolation_{table}" in joined
    assert "CHECK (action IN ('verified', 'conflict_resolved', 'disputed'))" in joined
    assert "tenant_id = nullif(current_setting('app.current_tenant_id', true), '')" in joined
    assert "GRANT SELECT, INSERT, UPDATE, DELETE ON" in joined
    assert "TO ckg_app" in joined

    executed.clear()
    mod.downgrade()
    down_sql = "\n".join(executed)
    assert "DROP POLICY IF EXISTS p_tenant_isolation_ckg_evidence_reviews" in down_sql
    assert "DROP POLICY IF EXISTS p_tenant_isolation_ckg_source_documents" in down_sql
    assert "DROP TABLE IF EXISTS ckg_evidence_reviews" in down_sql
    assert "DROP TABLE IF EXISTS ckg_source_documents" in down_sql

"""RED tests for Phase 6 backend modules (FR-A1 through FR-A7 + Domain 10)."""

from __future__ import annotations

import pytest
from app.graph.contracts import (
    AccountRecord,
    ActiveFireInfo,
    CheckCoverageState,
    ClaimItem,
    ContestedClusterInfo,
    CoverageCheck,
    DraftOutreach,
    EpistemicKind,
    HierarchyInfo,
    ProvenanceRecord,
    Stakeholder,
    TimelineEvent,
)


def _acc(
    account_id: str,
    *,
    name: str,
    group: str = "Apex Group",
    owner: str = "Rohan",
    region: str = "Pune, MH",
    arr: float = 40.0,
    has_fire: bool = False,
    contested: bool = False,
    claims: list[ClaimItem] | None = None,
    stakeholders: list[Stakeholder] | None = None,
    timeline: list[TimelineEvent] | None = None,
) -> AccountRecord:
    return AccountRecord(
        id=account_id,
        name=name,
        industry="Robotics",
        region=region,
        owner=owner,
        arr_inr_lakhs=arr,
        tenant_id="tenant-demo",
        territory="MH-27",
        hierarchy=HierarchyInfo(
            commercial_group=group,
            legal_entity=f"{name} Pvt Ltd",
            pan="AABCB4821K",
            gstin="27AABCB4821K1Z4",
            site_name="Plant 1",
        ),
        active_fire=ActiveFireInfo(
            has_fire=has_fire,
            ticket_id="ZD-1" if has_fire else None,
            summary="Refund pending" if has_fire else None,
            severity="P1" if has_fire else None,
        ),
        contested_cluster=ContestedClusterInfo(is_contested=contested, resolution_version=3),
        coverage_checks=[CoverageCheck(source="tally", state=CheckCoverageState.VERIFIED)],
        claims=claims or [],
        stakeholders=stakeholders or [],
        timeline=timeline or [],
        provenance={
            "p1": ProvenanceRecord(
                id="p1",
                epistemic=EpistemicKind.OBSERVED_FACT,
                connector="tally",
                source_label="Tally",
                sha256_prefix="abcd1234",
                valid_from="2026-10-01",
                ingested_at="2026-10-01T00:00:00Z",
                excerpt="Invoice evidence",
                confidence=0.95,
            )
        },
        draft_outreach=DraftOutreach(subject="S", body="B", target_stakeholder_id="stk-1"),
    )


def test_hardware_design_in_pack_detects_stage_and_eol_alerts() -> None:
    from app.packs.hardware_design_in import assess_hardware_design_in

    acc = _acc(
        "hw-1",
        name="RoboTech",
        claims=[
            ClaimItem(
                id="c1",
                label="BOM Stage",
                value="Custom PCB DFM review for 250-unit pilot BOM",
                category="technical",
                epistemic=EpistemicKind.OBSERVED_FACT,
                last_verified_at="2026-12-20",
                provenance_id="p1",
            )
        ],
        timeline=[
            TimelineEvent(
                id="t1",
                date="2026-11-01",
                category="Commercial",
                title="Ordered Jetson dev-kit",
                summary="Shipped 2 dev-kits",
                epistemic=EpistemicKind.OBSERVED_FACT,
                provenance_id="p1",
            ),
            TimelineEvent(
                id="t2",
                date="2026-12-10",
                category="Commercial",
                title="Custom PCB Gerber submitted",
                summary="DFM review started",
                epistemic=EpistemicKind.OBSERVED_FACT,
                provenance_id="p1",
            ),
        ],
    )
    report = assess_hardware_design_in(
        acc,
        bom_parts=[
            {"part_number": "STM32F103C8T6", "quantity": 120},
            {"part_number": "JETSON-AGX-XAVIER", "quantity": 10},
        ],
    )
    assert report.current_stage == "dfm_review"
    assert "dev_kit" in report.detected_stages
    assert "custom_pcb_3d" in report.detected_stages
    assert report.next_stage == "volume_bom"
    assert len(report.obsolescence_alerts) == 1
    assert report.obsolescence_alerts[0].part_number == "JETSON-AGX-XAVIER"
    assert report.obsolescence_alerts[0].lifecycle_status in {"NRND", "EOL"}
    assert report.obsolescence_alerts[0].replacement_part

    fired = acc.model_copy(update={"active_fire": ActiveFireInfo(has_fire=True, ticket_id="ZD-7", severity="P1")})
    fired_report = assess_hardware_design_in(fired, bom_parts=[])
    assert fired_report.upsell_paused_by_fire is True


def test_collaboration_snapshots_and_notes_separate_internal_notes() -> None:
    from app.workflows.collaboration import (
        InMemoryCollaborationStore,
        create_account_note,
        create_brief_snapshot,
    )

    acc = _acc("col-1", name="Alpha OEM")
    store = InMemoryCollaborationStore()

    snap = create_brief_snapshot(acc, created_by="rohan", summary="Pre-Q1 review snapshot", ttl_hours=24)
    assert snap.resolution_version == 3
    assert snap.epistemic == "SNAPSHOT_POINT_IN_TIME"
    store.save_snapshot(snap)
    assert len(store.list_snapshots("tenant-demo", "col-1")) == 1
    assert store.list_snapshots("other-tenant", "col-1") == []

    note = create_account_note(
        tenant_id="tenant-demo",
        account_id="col-1",
        author_id="rohan",
        body="@karthik please confirm PCB DFM tolerance with @support-lead",
    )
    assert note.epistemic == "INTERNAL_NOTE"
    assert note.mentions == ["karthik", "support-lead"]
    store.save_note(note)
    notes = store.list_notes("tenant-demo", "col-1")
    assert len(notes) == 1
    assert notes[0].note_id == note.note_id
    assert store.list_notes("other-tenant", "col-1") == []


def test_champion_graph_excludes_suppressed_and_minors() -> None:
    from app.workflows.champion_graph import find_warm_intro_paths

    target = _acc(
        "t1",
        name="Seed Robotics",
        group="Seed Group",
        stakeholders=[
            Stakeholder(
                id="s-ok",
                name="Deepa Rao",
                role="VP Engineering",
                department="Engineering",
                email="deepa@seedrobotics.in",
                last_verified_at="2026-12-20",
                consent_tag="dpdp_b2b",
                provenance_id="p1",
            ),
            Stakeholder(
                id="s-sup",
                name="OptOut Person",
                role="Buyer",
                department="Procurement",
                email="optout@seedrobotics.in",
                last_verified_at="2026-12-20",
                suppressed=True,
                suppression_reason="erased",
                consent_tag="suppressed",
                provenance_id="p1",
            ),
            Stakeholder(
                id="s-minor",
                name="Student Lead",
                role="Intern",
                department="Lab",
                email="student@univ.ac.in",
                last_verified_at="2026-12-20",
                consent_tag="b2c_minor",
                provenance_id="p1",
                is_minor_or_b2c_student=True,
            ),
        ],
    )
    source = _acc(
        "s1",
        name="Alpha Motors",
        group="Seed Group",
        stakeholders=[
            Stakeholder(
                id="s-prev",
                name="Deepa Rao",
                role="Lead Engineer",
                department="Engineering",
                email="deepa@seedrobotics.in",
                last_verified_at="2026-08-01",
                stale_over_90d=True,
                consent_tag="dpdp_b2b",
                provenance_id="p1",
            ),
            Stakeholder(
                id="s-sup-copy",
                name="OptOut Person",
                role="Buyer",
                department="Procurement",
                email="optout@seedrobotics.in",
                last_verified_at="2026-12-20",
                consent_tag="dpdp_b2b",
                provenance_id="p1",
            ),
            Stakeholder(
                id="s-minor-copy",
                name="Student Lead",
                role="Club Lead",
                department="Lab",
                email="student@univ.ac.in",
                last_verified_at="2026-12-20",
                consent_tag="b2c_minor",
                provenance_id="p1",
                is_minor_or_b2c_student=True,
            ),
        ],
    )

    result = find_warm_intro_paths(target, [target, source])
    names = {p.contact_name for p in result.paths}
    assert "Deepa Rao" in names
    assert "OptOut Person" not in names
    assert "Student Lead" not in names
    assert result.excluded_suppressed_count >= 1
    assert result.excluded_minor_count >= 1
    deepa = next(p for p in result.paths if p.contact_name == "Deepa Rao")
    assert deepa.stale_over_90d is True


def test_territory_simulator_models_reassignment_and_overload() -> None:
    from app.workflows.territory_simulator import simulate_territory_plan

    accounts = [
        _acc("a1", name="A1", owner="Rohan", arr=60.0),
        _acc("a2", name="A2", owner="Rohan", arr=50.0),
        _acc("a3", name="A3", owner="Ananya", arr=20.0),
    ]
    sim = simulate_territory_plan(
        accounts,
        reassignments={"a2": "Ananya"},
        rep_account_ceiling=2,
        rep_quota_inr_lakhs=65.0,
    )
    by_owner = {r.owner: r for r in sim.simulated}
    assert by_owner["Rohan"].account_count == 1
    assert by_owner["Rohan"].arr_inr_lakhs == 60.0
    assert by_owner["Ananya"].account_count == 2
    assert by_owner["Ananya"].arr_inr_lakhs == 70.0
    assert by_owner["Ananya"].meets_quota is True
    assert by_owner["Ananya"].overloaded is False

    overloaded = simulate_territory_plan(accounts, reassignments={}, rep_account_ceiling=1)
    assert any(r.overloaded and r.owner == "Rohan" for r in overloaded.simulated)


def test_decision_logs_and_signal_calibration_eu_ai_act_safe() -> None:
    from app.workflows.decision_logs import (
        DecisionLogEntry,
        InMemoryDecisionLogStore,
        compute_signal_calibration,
    )

    store = InMemoryDecisionLogStore()
    entries = [
        DecisionLogEntry(
            decision_id="d1",
            tenant_id="tenant-demo",
            account_id="a1",
            actor_id="rohan",
            outcome="meeting_booked",
            signal_bucket="Hardware Design-In",
            resolution_version=2,
            created_at="2026-12-20T00:00:00Z",
        ),
        DecisionLogEntry(
            decision_id="d2",
            tenant_id="tenant-demo",
            account_id="a2",
            actor_id="rohan",
            outcome="closed_won",
            signal_bucket="Hardware Design-In",
            resolution_version=2,
            created_at="2026-12-22T00:00:00Z",
        ),
        DecisionLogEntry(
            decision_id="d3",
            tenant_id="tenant-demo",
            account_id="a3",
            actor_id="ananya",
            outcome="closed_lost",
            signal_bucket="Expansion",
            resolution_version=1,
            created_at="2026-12-23T00:00:00Z",
        ),
    ]
    for e in entries:
        store.record(e)

    assert len(store.list_for_tenant("other-tenant")) == 0
    cal = compute_signal_calibration(store.list_for_tenant("tenant-demo"))
    assert "individual" in cal.disclosure.lower()
    hw = next(b for b in cal.buckets if b.signal_bucket == "Hardware Design-In")
    exp = next(b for b in cal.buckets if b.signal_bucket == "Expansion")
    assert hw.positive_rate == 1.0
    assert hw.suggested_weight > exp.suggested_weight


def test_objection_coach_returns_insufficient_evidence_and_art50_disclosure() -> None:
    from app.workflows.objection_coach import build_readiness_coach

    sparse = _acc("sp-1", name="Sparse Co")
    sparse_report = build_readiness_coach(sparse)
    assert sparse_report.epistemic == EpistemicKind.AI_INFERENCE
    assert "AI-generated draft" in sparse_report.disclosure
    assert sparse_report.status == "insufficient_evidence"

    rich = _acc(
        "ri-1",
        name="Fired Co",
        has_fire=True,
        contested=True,
        stakeholders=[
            Stakeholder(
                id="s1",
                name="Ravi",
                role="Engineer",
                department="Engineering",
                email="r@f.in",
                last_verified_at="2026-06-01",
                stale_over_90d=True,
                consent_tag="dpdp_b2b",
                provenance_id="p1",
            )
        ],
    )
    report = build_readiness_coach(rich)
    assert report.status == "ready"
    topics = " ".join(p.topic.lower() for p in report.objections)
    assert "operational fire" in topics
    assert "contested" in topics
    assert "stale" in topics

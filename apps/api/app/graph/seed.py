"""Minimal in-memory demo GraphRepository aligned with apps/web fixtures and gold evals."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, cast
from uuid import uuid4

from app.compliance.dpdp import find_personal_data_in_account_payloads
from app.compliance.suppression import IdentifierType

from .bitemporal_query import (
    assemble_global_graph,
    build_evidence_bundle,
    filter_account_bitemporal,
)
from .contracts import (
    AccountRecord,
    ActiveFireInfo,
    AuthContext,
    CheckCoverageState,
    ClaimItem,
    ContestedClusterInfo,
    CoverageCheck,
    CustomEntityRecord,
    DeviceRecord,
    DraftOutreach,
    EntityTypeDefinition,
    EpistemicKind,
    EvidenceInspectorBundle,
    EvidenceReviewAction,
    EvidenceReviewRecord,
    ExternalSignalRecord,
    FlaggedIssue,
    GlobalGraphResponse,
    GraphEdgeData,
    GraphNodeData,
    HierarchyInfo,
    HierarchyTier,
    OrderRecord,
    PossibleMatchCase,
    PossibleMatchSide,
    PostalAddress,
    ProvenanceRecord,
    PublicProspectRecord,
    SemanticSearchHit,
    SignalItem,
    SourceDocumentRecord,
    SourceHealthEntry,
    Stakeholder,
    TimelineEvent,
    WebSessionRecord,
    apply_match_decision_to_account,
)

_SYNTHETIC_SAMPLE_PATH = Path(__file__).resolve().parents[1] / "ingestion" / "samples" / "synthetic_b2b_bundle.json"


def load_synthetic_bundle_data() -> dict[str, object]:
    """Load deterministic synthetic B2B commerce/session/prospect bundle if present."""
    if not _SYNTHETIC_SAMPLE_PATH.exists():
        return {}
    return json.loads(_SYNTHETIC_SAMPLE_PATH.read_text(encoding="utf-8"))


def _enrich_accounts_with_synthetic(accounts: list[AccountRecord]) -> list[AccountRecord]:
    bundle = load_synthetic_bundle_data()
    raw_accounts = bundle.get("accounts")
    if not isinstance(raw_accounts, list):
        return accounts
    by_id = {str(item.get("id")): item for item in raw_accounts if isinstance(item, dict) and item.get("id")}
    enriched: list[AccountRecord] = []
    for acc in accounts:
        raw = by_id.get(acc.id)
        if raw is None:
            enriched.append(acc)
            continue
        enriched.append(
            acc.model_copy(
                update={
                    "email_domains": list(raw.get("emailDomains") or []),
                    "phones": list(raw.get("phones") or []),
                    "addresses": [PostalAddress.model_validate(a) for a in (raw.get("addresses") or [])],
                    "product_categories": list(raw.get("productCategories") or []),
                    "orders": [OrderRecord.model_validate(o) for o in (raw.get("orders") or [])],
                    "web_sessions": [WebSessionRecord.model_validate(s) for s in (raw.get("webSessions") or [])],
                    "devices": [DeviceRecord.model_validate(d) for d in (raw.get("devices") or [])],
                    "external_signals": [ExternalSignalRecord.model_validate(es) for es in (raw.get("externalSignals") or [])],
                }
            )
        )
    return enriched


def _seed_accounts() -> list[AccountRecord]:
    bpr_prov_1 = ProvenanceRecord(
        id="prov-bpr-1",
        epistemic=EpistemicKind.OBSERVED_FACT,
        connector="zendesk",
        source_label="BOM Submission & Engineering Notes",
        sha256_prefix="a1b2c3d4",
        valid_from="2026-12-22",
        ingested_at="2026-12-22T09:00:00Z",
        excerpt="DFM Pilot -> 250-unit Q1 Servo Drive BOM submitted",
        confidence=0.96,
    )
    bpr_prov_2 = ProvenanceRecord(
        id="prov-bpr-2",
        epistemic=EpistemicKind.OBSERVED_FACT,
        connector="tally",
        source_label="Tally Prime FY26 Ledger",
        sha256_prefix="e5f6a7b8",
        valid_from="2026-04-01",
        ingested_at="2026-12-26T08:00:00Z",
        excerpt="INR 48.5 Lakhs invoiced across 3 GSTIN branches (MH, KA, TN)",
        confidence=0.99,
    )
    bpr_prov_grp = ProvenanceRecord(
        id="prov-bpr-node-grp",
        epistemic=EpistemicKind.OBSERVED_FACT,
        connector="probe42",
        source_label="MCA Holding Registry",
        sha256_prefix="11a2b3c4",
        valid_from="2024-04-01",
        ingested_at="2025-07-15T10:00:00Z",
        excerpt="Bajaj Engineering Holdings ultimate parent filing covering robotics subsidiaries.",
        confidence=0.98,
    )
    bpr_prov_leg = ProvenanceRecord(
        id="prov-bpr-node-leg",
        epistemic=EpistemicKind.OBSERVED_FACT,
        connector="probe42",
        source_label="MCA CIN U29100PN2018PTC176420",
        sha256_prefix="22a2b3c4",
        valid_from="2024-04-01",
        ingested_at="2025-07-15T10:00:00Z",
        excerpt="Active legal entity incorporated 2018 in Pune, PAN AABCB4821K.",
        confidence=0.99,
    )
    bpr_prov_gst_ka = ProvenanceRecord(
        id="prov-bpr-node-gst-ka",
        epistemic=EpistemicKind.OBSERVED_FACT,
        connector="gstn",
        source_label="GSTN 29AABCB4821K1Z0",
        sha256_prefix="33a2b3c4",
        valid_from="2025-10-08",
        ingested_at="2025-10-10T08:00:00Z",
        excerpt="Karnataka branch GSTIN linked deterministically via PAN AABCB4821K.",
        confidence=0.98,
    )
    bpr_prov_old = ProvenanceRecord(
        id="prov-bpr-hist-fy24",
        epistemic=EpistemicKind.OBSERVED_FACT,
        connector="tally",
        source_label="Tally Prime FY24 Baseline",
        sha256_prefix="44a2b3c4",
        valid_from="2024-04-01",
        valid_until="2026-03-31",
        ingested_at="2025-07-15T10:00:00Z",
        invalidated_at="2026-04-01T00:00:00Z",
        excerpt="Superseded FY24-25 baseline INR 34.0 Lakhs (Net 45).",
        confidence=0.95,
    )
    ather_prov_1 = ProvenanceRecord(
        id="prov-ath-1",
        epistemic=EpistemicKind.OBSERVED_FACT,
        connector="tally",
        source_label="Tally Prime FY26 Ledger",
        sha256_prefix="c9d0e1f2",
        valid_from="2026-04-01",
        ingested_at="2026-12-25T10:00:00Z",
        excerpt="INR 62.0 Lakhs invoiced to Hosur TN-33 GSTIN unit",
        confidence=0.99,
    )
    ather_prov_old = ProvenanceRecord(
        id="prov-ath-hist-fy24",
        epistemic=EpistemicKind.OBSERVED_FACT,
        connector="tally",
        source_label="Tally Prime FY24 Rate Card",
        sha256_prefix="d9d0e1f2",
        valid_from="2024-04-01",
        valid_until="2026-03-31",
        ingested_at="2025-06-20T10:00:00Z",
        invalidated_at="2026-04-01T00:00:00Z",
        excerpt="Superseded FY24 rate card INR 41.0 Lakhs.",
        confidence=0.94,
    )
    return [
        AccountRecord(
            id="bajaj-precision-robotics",
            name="Bajaj Precision Robotics Pvt. Ltd.",
            trade_name="Bajaj Robotics Chakan",
            industry="Industrial Automation & Cobots",
            region="Pune, Maharashtra (MH-27)",
            owner="Rohan Deshmukh",
            arr_inr_lakhs=48.5,
            tenant_id="tenant-demo",
            territory="MH-27",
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
                severity="P1",
                summary="P1 Line-Down Escalation: 48V BLDC servo controller thermal fault.",
            ),
            contested_cluster=ContestedClusterInfo(is_contested=False, resolution_version=4),
            coverage_checks=[
                CoverageCheck(source="Tally Prime ERP", state=CheckCoverageState.VERIFIED, checked_at="2026-12-26"),
                CoverageCheck(source="GeM Public Tenders", state=CheckCoverageState.CHECKED_NONE_FOUND, checked_at="2026-12-25"),
                CoverageCheck(source="LinkedIn Live API", state=CheckCoverageState.NOT_CHECKED),
            ],
            claims=[
                ClaimItem(
                    id="claim-bpr-bom",
                    label="Prototype-to-Production Stage",
                    value="DFM Pilot -> 250-unit Q1 Servo Drive BOM submitted",
                    category="technical",
                    epistemic=EpistemicKind.OBSERVED_FACT,
                    stale_over_90d=False,
                    last_verified_at="2026-12-22",
                    provenance_id="prov-bpr-1",
                ),
                ClaimItem(
                    id="claim-bpr-erp",
                    label="FY26 Tally Invoiced Spend",
                    value="INR 48.5 Lakhs across 3 GSTIN branches (MH, KA, TN)",
                    category="commercial",
                    epistemic=EpistemicKind.OBSERVED_FACT,
                    stale_over_90d=False,
                    last_verified_at="2026-12-26",
                    provenance_id="prov-bpr-2",
                ),
            ],
            stakeholders=[
                Stakeholder(
                    id="stk-1",
                    name="Suresh Kulkarni",
                    role="VP Manufacturing & Automation",
                    department="Operations",
                    email="s.kulkarni@bajajrobotics.in",
                    last_verified_at="2026-12-18",
                    stale_over_90d=False,
                    suppressed=False,
                    consent_tag="DPDP Sec 3(c)(ii) B2B Legitimate",
                    provenance_id="prov-bpr-1",
                ),
                Stakeholder(
                    id="stk-3",
                    name="Amitabh Joshi",
                    role="Former Procurement Head",
                    department="Supply Chain",
                    email="a.joshi@bajajrobotics.in",
                    last_verified_at="2026-06-10",
                    stale_over_90d=True,
                    suppressed=True,
                    suppression_reason="Hard bounce (550 5.1.1) — Global Suppression Active",
                    consent_tag="DPDP Sec 3(c)(ii) Suppressed",
                    provenance_id="prov-bpr-2",
                ),
            ],
            graph_nodes=[
                GraphNodeData(
                    id="bpr-group",
                    label="Bajaj Engineering Holdings",
                    tier=HierarchyTier.COMMERCIAL_GROUP,
                    hop=1,
                    relationship="parent_group",
                    provenance_id="prov-bpr-node-grp",
                    direct_claim_ids=["claim-bpr-erp"],
                    tenant_id="tenant-demo",
                    territory="MH-27",
                ),
                GraphNodeData(
                    id="bpr-legal",
                    label="Bajaj Precision Robotics Pvt. Ltd.",
                    tier=HierarchyTier.LEGAL_ENTITY,
                    statutory_id="AABCB4821K",
                    state_code="27",
                    hop=0,
                    relationship="focal",
                    active_fire=True,
                    provenance_id="prov-bpr-node-leg",
                    direct_claim_ids=["claim-bpr-bom"],
                    inherited_provenance_ids=["prov-bpr-node-grp"],
                    tenant_id="tenant-demo",
                    territory="MH-27",
                ),
                GraphNodeData(
                    id="bpr-gst-ka",
                    label="Bengaluru Branch GSTIN",
                    tier=HierarchyTier.TAX_UNIT,
                    statutory_id="29AABCB4821K1Z0",
                    state_code="29",
                    hop=1,
                    relationship="tax_unit",
                    provenance_id="prov-bpr-node-gst-ka",
                    inherited_provenance_ids=["prov-bpr-node-grp"],
                    valid_from="2025-10-08",
                    ingested_at="2025-10-10T08:00:00Z",
                    tenant_id="tenant-demo",
                    territory="MH-27",
                ),
            ],
            graph_edges=[
                GraphEdgeData(
                    id="e-bpr-1",
                    source="bpr-group",
                    target="bpr-legal",
                    label="owns",
                    epistemic=EpistemicKind.OBSERVED_FACT,
                    provenance_id="prov-bpr-node-grp",
                    valid_from="2024-04-01",
                    ingested_at="2025-07-15T10:00:00Z",
                ),
                GraphEdgeData(
                    id="e-bpr-2",
                    source="bpr-legal",
                    target="bpr-gst-ka",
                    label="has_tax_unit",
                    epistemic=EpistemicKind.OBSERVED_FACT,
                    provenance_id="prov-bpr-node-gst-ka",
                    valid_from="2025-10-08",
                    ingested_at="2025-10-10T08:00:00Z",
                ),
            ],
            timeline=[
                TimelineEvent(
                    id="tl-bpr-0",
                    date="2024-04-01",
                    category="Commercial",
                    title="FY24-25 baseline agreement",
                    summary="INR 34.0L initial supply contract (superseded FY26)",
                    epistemic=EpistemicKind.OBSERVED_FACT,
                    provenance_id="prov-bpr-hist-fy24",
                    valid_from="2024-04-01",
                    valid_until="2026-03-31",
                    ingested_at="2025-07-15T10:00:00Z",
                    invalidated_at="2026-04-01T00:00:00Z",
                ),
                TimelineEvent(
                    id="tl-bpr-1",
                    date="2026-12-26",
                    category="Commercial",
                    title="FY26 Tally invoice rollup synced",
                    summary="INR 48.5L across 3 GSTIN branches",
                    epistemic=EpistemicKind.OBSERVED_FACT,
                    provenance_id="prov-bpr-2",
                    valid_from="2026-04-01",
                    ingested_at="2026-12-26T08:00:00Z",
                ),
            ],
            provenance={
                "prov-bpr-1": bpr_prov_1,
                "prov-bpr-2": bpr_prov_2,
                "prov-bpr-node-grp": bpr_prov_grp,
                "prov-bpr-node-leg": bpr_prov_leg,
                "prov-bpr-node-gst-ka": bpr_prov_gst_ka,
                "prov-bpr-hist-fy24": bpr_prov_old,
            },
            draft_outreach=DraftOutreach(
                subject="Hold pending ZENDESK-8841 resolution",
                body="Checking in after Chakan thermal fault closure.",
                target_stakeholder_id="stk-1",
            ),
        ),
        AccountRecord(
            id="kavach-ev-powertrains",
            name="Kavach EV Powertrains Pvt. Ltd.",
            industry="EV Powertrain & Robotics",
            region="Hosur, Tamil Nadu (TN-33)",
            owner="Ananya Iyer",
            arr_inr_lakhs=62.0,
            tenant_id="tenant-demo",
            territory="TN-33",
            hierarchy=HierarchyInfo(
                commercial_group="Kavach Mobility Group",
                legal_entity="Kavach EV Powertrains Pvt. Ltd.",
                pan="AADCK7192M",
                cin="U34100TN2020PTC138810",
                gstin="33AADCK7192M1Z2",
                site_name="Hosur Phase I Assembly",
            ),
            active_fire=ActiveFireInfo(has_fire=False),
            contested_cluster=ContestedClusterInfo(is_contested=False, resolution_version=2),
            coverage_checks=[
                CoverageCheck(source="Tally Prime ERP", state=CheckCoverageState.VERIFIED, checked_at="2026-12-25"),
                CoverageCheck(source="GeM Public Tenders", state=CheckCoverageState.VERIFIED, checked_at="2026-12-24"),
            ],
            claims=[
                ClaimItem(
                    id="claim-ath-gem",
                    label="Active GeM Bid",
                    value="Bid #GEM/2026/B/884210",
                    category="statutory",
                    epistemic=EpistemicKind.OBSERVED_FACT,
                    stale_over_90d=False,
                    last_verified_at="2026-12-24",
                    provenance_id="prov-ath-1",
                )
            ],
            stakeholders=[
                Stakeholder(
                    id="stk-ath-1",
                    name="Vikram Menon",
                    role="Head of Power Electronics",
                    department="Engineering",
                    email="v.menon@kavachev.in",
                    last_verified_at="2026-12-20",
                    stale_over_90d=False,
                    suppressed=False,
                    consent_tag="DPDP Sec 3(c)(ii) B2B Legitimate",
                    provenance_id="prov-ath-1",
                )
            ],
            graph_nodes=[
                GraphNodeData(
                    id="ath-legal",
                    label="Kavach EV Powertrains Pvt. Ltd.",
                    tier=HierarchyTier.LEGAL_ENTITY,
                    statutory_id="AADCK7192M",
                    state_code="33",
                    hop=0,
                    relationship="focal",
                    provenance_id="prov-ath-1",
                    tenant_id="tenant-demo",
                    territory="TN-33",
                )
            ],
            graph_edges=[],
            timeline=[
                TimelineEvent(
                    id="tl-ath-0",
                    date="2024-04-01",
                    category="Commercial",
                    title="FY24 pilot rate card",
                    summary="INR 41.0L baseline (superseded FY26)",
                    epistemic=EpistemicKind.OBSERVED_FACT,
                    provenance_id="prov-ath-hist-fy24",
                    valid_from="2024-04-01",
                    valid_until="2026-03-31",
                    ingested_at="2025-06-20T10:00:00Z",
                    invalidated_at="2026-04-01T00:00:00Z",
                ),
            ],
            provenance={"prov-ath-1": ather_prov_1, "prov-ath-hist-fy24": ather_prov_old},
            draft_outreach=DraftOutreach(
                subject="Q1 48V Motor Controller Volume Pricing",
                body="Sharing GeM-aligned pricing schedule.",
                target_stakeholder_id="stk-ath-1",
            ),
        ),
    ]


class InMemoryGraphRepository:
    """Thread-safe in-memory repository used standalone prior to P1 DB adapter wiring."""

    def __init__(self, *, seed: bool = True) -> None:
        self._accounts = _enrich_accounts_with_synthetic(_seed_accounts()) if seed else []
        bundle = load_synthetic_bundle_data() if seed else {}
        raw_prospects = bundle.get("prospects")
        self._prospects: list[PublicProspectRecord] = (
            [PublicProspectRecord.model_validate(p) for p in raw_prospects if isinstance(p, dict)]
            if isinstance(raw_prospects, list)
            else []
        )
        raw_etypes = bundle.get("entityTypes")
        self._entity_types: dict[tuple[str, str], EntityTypeDefinition] = {}
        if isinstance(raw_etypes, list):
            for et in raw_etypes:
                if isinstance(et, dict):
                    defn = EntityTypeDefinition.model_validate(et)
                    self._entity_types[("tenant-demo", defn.type_key)] = defn
        raw_cents = bundle.get("customEntities")
        self._custom_entities: dict[tuple[str, str], CustomEntityRecord] = {}
        if isinstance(raw_cents, list):
            for ce in raw_cents:
                if isinstance(ce, dict):
                    rec = CustomEntityRecord.model_validate(ce)
                    self._custom_entities[("tenant-demo", rec.entity_id)] = rec
        self._source_health: dict[tuple[str, str], SourceHealthEntry] = {}
        self._signals: list[SignalItem] = (
            [
                SignalItem(
                    id="sig-1",
                    account_id="bajaj-precision-robotics",
                    account_name="Bajaj Precision Robotics Pvt. Ltd.",
                    title="NRND Gate Driver Swap Opportunity",
                    bucket="Hardware Design-In",
                    owner="Rohan Deshmukh",
                    detected_at="2026-12-25",
                    actionable=False,
                    suppressed_by_fire=True,
                    suppressed_by_dpdp=False,
                    suppression_reason="Active P1 fire ZENDESK-8841",
                    epistemic=EpistemicKind.AI_INFERENCE,
                    severity_tier="daily_digest",
                    recommended_action="Hold commercial pitch until ZENDESK-8841 closes",
                    draft_subject="NRND Drop-In Alternative",
                    draft_body="Draft held behind fire circuit breaker.",
                    provenance_summary="Tally + BOM + Zendesk",
                ),
                SignalItem(
                    id="sig-2",
                    account_id="kavach-ev-powertrains",
                    account_name="Kavach EV Powertrains Pvt. Ltd.",
                    title="GeM Bid Power Electronics Expansion",
                    bucket="Expansion",
                    owner="Ananya Iyer",
                    detected_at="2026-12-24",
                    actionable=True,
                    suppressed_by_fire=False,
                    suppressed_by_dpdp=False,
                    epistemic=EpistemicKind.OBSERVED_FACT,
                    severity_tier="critical_push",
                    recommended_action="Confirm BOM quantities ahead of GeM submission",
                    draft_subject="GeM Bid Component Readiness",
                    draft_body="Draft ready for human review.",
                    provenance_summary="GeM Tender + Tally",
                ),
            ]
            if seed
            else []
        )
        self._matches: list[PossibleMatchCase] = (
            [
                PossibleMatchCase(
                    id="pm-1",
                    confidence=0.84,
                    reason="Embedded 10-char PAN match across MH-27 and KA-29 GSTINs",
                    left=PossibleMatchSide(
                        account_id="bajaj-precision-robotics",
                        name="Bajaj Precision Robotics Pvt. Ltd.",
                        source="HubSpot CRM",
                        pan="AABCB4821K",
                        gstin="27AABCB4821K1Z4",
                        city="Pune",
                        email="s.kulkarni@bajajrobotics.in",
                    ),
                    right=PossibleMatchSide(
                        name="Bajaj Precision Robotics — Bengaluru",
                        source="Tally Prime",
                        pan="AABCB4821K",
                        gstin="29AABCB4821K1Z0",
                        city="Bengaluru",
                        email="accounts.blr@bajajrobotics.in",
                    ),
                    survivorship_winner="left",
                    status="pending",
                )
            ]
            if seed
            else []
        )
        self._flags: list[FlaggedIssue] = (
            [
                FlaggedIssue(
                    id="flag-1",
                    account_id="bajaj-precision-robotics",
                    account_name="Bajaj Precision Robotics Pvt. Ltd.",
                    claim_label="Payment Terms Variance",
                    note="Confirm whether Net 60 in Tally supersedes Net 45 in CRM.",
                    reported_by="Rohan Deshmukh",
                    reported_at="2026-12-26",
                    status="open",
                )
            ]
            if seed
            else []
        )
        self._approved_drafts: set[tuple[str, str]] = set()
        self._match_tenants: dict[str, str] = {m.id: "tenant-demo" for m in self._matches}
        self._flag_tenants: dict[str, str] = {f.id: "tenant-demo" for f in self._flags}
        self._merge_snapshots: dict[str, tuple[list[AccountRecord], PossibleMatchCase]] = {}
        self._evidence_reviews: dict[str, list[EvidenceReviewRecord]] = {}
        self._source_docs: dict[tuple[str, str], SourceDocumentRecord] = {}

    def _allowed(self, acc: AccountRecord, auth: AuthContext) -> bool:
        if acc.tenant_id != auth.tenant_id:
            return False
        if auth.is_admin or auth.allow_unrestricted_territories:
            return True
        allowed = {t.strip() for t in auth.territories if t and t.strip()}
        if not allowed:
            return False
        acc_territories = {
            t.strip()
            for t in [acc.territory, *(n.territory for n in acc.graph_nodes)]
            if t and t.strip()
        }
        if not acc_territories:
            return False
        return bool(acc_territories & allowed)

    def _is_match_allowed(self, match: PossibleMatchCase, auth: AuthContext) -> bool:
        if self._match_tenants.get(match.id, "tenant-demo") != auth.tenant_id:
            return False
        if auth.is_admin or auth.allow_unrestricted_territories:
            return True
        allowed_ids = {a.id for a in self.list_accounts(auth)}
        linked_ids = [
            aid
            for aid in (match.left.account_id, match.right.account_id)
            if aid and aid.strip()
        ]
        if not linked_ids:
            return False
        return any(aid in allowed_ids for aid in linked_ids)

    def list_accounts(self, auth: AuthContext) -> list[AccountRecord]:
        return [a for a in self._accounts if self._allowed(a, auth)]

    def get_account(self, account_id: str, auth: AuthContext) -> AccountRecord | None:
        for acc in self._accounts:
            if acc.id == account_id and self._allowed(acc, auth):
                return acc
        return None

    def upsert_account(self, account: AccountRecord, auth: AuthContext) -> AccountRecord:
        scoped = (
            account
            if account.tenant_id == auth.tenant_id
            else account.model_copy(update={"tenant_id": auth.tenant_id})
        )
        if not self._allowed(scoped, auth):
            raise PermissionError(f"Not authorized for territory of account {scoped.id!r}")
        for idx, existing in enumerate(self._accounts):
            if existing.id == scoped.id and existing.tenant_id == auth.tenant_id:
                self._accounts[idx] = scoped
                return scoped
        self._accounts.append(scoped)
        return scoped

    def list_signals(self, auth: AuthContext) -> list[SignalItem]:
        allowed_ids = {a.id for a in self.list_accounts(auth)}
        return [s for s in self._signals if s.account_id in allowed_ids]

    def list_matches(self, auth: AuthContext) -> list[PossibleMatchCase]:
        return [m for m in self._matches if self._is_match_allowed(m, auth)]

    def upsert_match(self, match: PossibleMatchCase, auth: AuthContext) -> PossibleMatchCase:
        if not auth.is_admin and not auth.allow_unrestricted_territories:
            allowed_ids = {a.id for a in self.list_accounts(auth)}
            linked_ids = [
                aid
                for aid in (match.left.account_id, match.right.account_id)
                if aid and aid.strip()
            ]
            if not linked_ids or not any(aid in allowed_ids for aid in linked_ids):
                raise PermissionError(f"Not authorized for territory of match {match.id!r}")
        self._match_tenants[match.id] = auth.tenant_id
        for idx, existing in enumerate(self._matches):
            if existing.id == match.id and self._match_tenants.get(existing.id, "tenant-demo") == auth.tenant_id:
                self._matches[idx] = match
                return match
        self._matches.insert(0, match)
        return match

    def _find_account_for_side(self, side: PossibleMatchSide, tenant_id: str) -> int | None:
        for idx, acc in enumerate(self._accounts):
            if acc.tenant_id != tenant_id:
                continue
            if side.account_id and acc.id == side.account_id:
                return idx
            if side.pan and side.pan != "UNKNOWN" and acc.hierarchy.pan == side.pan:
                return idx
        return None

    def adjudicate_match(
        self,
        match_id: str,
        decision: Literal["merged", "split"],
        auth: AuthContext,
    ) -> PossibleMatchCase | None:
        for idx, match in enumerate(self._matches):
            if match.id == match_id and self._is_match_allowed(match, auth):
                # Snapshot current account states and match for reversible rollback
                if match_id not in self._merge_snapshots:
                    self._merge_snapshots[match_id] = (
                        [a.model_copy(deep=True) for a in self._accounts],
                        match.model_copy(deep=True),
                    )
                updated = match.model_copy(update={"status": decision})
                self._matches[idx] = updated

                left_idx = self._find_account_for_side(match.left, auth.tenant_id)
                right_idx = self._find_account_for_side(match.right, auth.tenant_id)
                if left_idx is not None:
                    left_acc = self._accounts[left_idx]
                    self._accounts[left_idx] = apply_match_decision_to_account(left_acc, match, decision)
                    if decision == "merged" and right_idx is not None and right_idx != left_idx:
                        self._accounts.pop(right_idx)
                return updated
        return None

    def rollback_match(self, match_id: str, auth: AuthContext) -> PossibleMatchCase | None:
        for idx, match in enumerate(self._matches):
            if match.id == match_id and self._is_match_allowed(match, auth):
                if match.status == "pending":
                    return match
                snapshot = self._merge_snapshots.get(match_id)
                if snapshot is None:
                    raise ValueError(
                        f"Rollback unavailable for match {match_id!r}: no recoverable pre-merge snapshot exists."
                    )
                prev_accounts, prev_match = snapshot
                affected_ids = {
                    aid
                    for aid in (prev_match.left.account_id, prev_match.right.account_id)
                    if aid and aid.strip()
                }
                affected_pans = {
                    pan
                    for pan in (prev_match.left.pan, prev_match.right.pan)
                    if pan and pan != "UNKNOWN"
                }
                for acc in prev_accounts:
                    if (
                        acc.tenant_id == auth.tenant_id
                        and (acc.id in affected_ids or acc.hierarchy.pan in affected_pans)
                        and not self._allowed(acc, auth)
                    ):
                        raise PermissionError(f"Not authorized for territory of account {acc.id!r}")
                self._merge_snapshots.pop(match_id, None)
                # Restore pre-merge accounts while bumping resolution_version to invalidate downstream caches
                restored: list[AccountRecord] = []
                for acc in prev_accounts:
                    restored.append(
                        acc.model_copy(
                            update={
                                "contested_cluster": acc.contested_cluster.model_copy(
                                    update={
                                        "resolution_version": acc.contested_cluster.resolution_version + 2
                                    }
                                )
                            }
                        )
                    )
                self._accounts = restored
                reverted = prev_match.model_copy(update={"status": "pending"})
                self._matches[idx] = reverted
                return reverted
        return None

    def list_flags(self, auth: AuthContext) -> list[FlaggedIssue]:
        allowed_ids = {a.id for a in self.list_accounts(auth)}
        return [
            f
            for f in self._flags
            if self._flag_tenants.get(f.id, "tenant-demo") == auth.tenant_id
            and f.account_id in allowed_ids
        ]

    def create_flag(self, flag: FlaggedIssue, auth: AuthContext) -> FlaggedIssue:
        if not auth.is_admin and not auth.allow_unrestricted_territories:
            allowed_ids = {a.id for a in self.list_accounts(auth)}
            if flag.account_id not in allowed_ids:
                raise PermissionError(f"Not authorized for territory of account {flag.account_id!r}")
        self._flag_tenants[flag.id] = auth.tenant_id
        self._flags.insert(0, flag)
        return flag

    def resolve_flag(self, flag_id: str, auth: AuthContext) -> FlaggedIssue | None:
        allowed_ids = (
            {a.id for a in self.list_accounts(auth)}
            if (not auth.is_admin and not auth.allow_unrestricted_territories)
            else set()
        )
        for idx, flag in enumerate(self._flags):
            if flag.id == flag_id and self._flag_tenants.get(flag.id, "tenant-demo") == auth.tenant_id:
                if not auth.is_admin and not auth.allow_unrestricted_territories and flag.account_id not in allowed_ids:
                    return None
                updated = flag.model_copy(update={"status": "resolved"})
                self._flags[idx] = updated
                return updated
        return None

    def approve_draft(self, draft_id: str, auth: AuthContext) -> bool:
        if not auth.is_admin and not auth.allow_unrestricted_territories:
            allowed_ids = {a.id for a in self.list_accounts(auth)}
            is_allowed = draft_id in allowed_ids
            if not is_allowed:
                is_allowed = any(
                    s.id == draft_id and s.account_id in allowed_ids for s in self._signals
                )
            if not is_allowed:
                raise PermissionError(f"Not authorized for territory of draft {draft_id!r}")
        self._approved_drafts.add((auth.tenant_id, draft_id))
        return True

    def semantic_search(self, query: str, auth: AuthContext, *, limit: int = 10) -> list[SemanticSearchHit]:
        cleaned = query.strip().lower()
        if not cleaned:
            raise ValueError("Semantic search query must be non-empty.")
        bounded_limit = max(1, min(int(limit), 50))
        tokens = {t for t in cleaned.split() if t}
        hits: list[SemanticSearchHit] = []
        for acc in self.list_accounts(auth):
            prov_map = acc.provenance if isinstance(acc.provenance, dict) else {}
            for claim in acc.claims:
                haystack = f"{acc.name} {claim.label} {claim.value}".lower()
                overlap = sum(1 for t in tokens if t in haystack)
                if overlap == 0:
                    continue
                sim = round(min(1.0, overlap / max(1, len(tokens))), 6)
                prov_rec = prov_map.get(claim.provenance_id)
                conf_val = float(prov_rec.confidence) if prov_rec is not None else 0.9
                hits.append(
                    SemanticSearchHit(
                        assertion_id=f"{acc.id}:{claim.label}",
                        subject_id=acc.id,
                        predicate=claim.label,
                        object_or_value=f"{acc.name} — {claim.value}",
                        epistemic_tier=claim.epistemic.value,
                        confidence=conf_val,
                        territory_id=acc.territory or "unassigned",
                        valid_from=claim.last_verified_at,
                        valid_until="infinity",
                        similarity=sim,
                    )
                )
        hits.sort(key=lambda h: (-h.similarity, -h.confidence, h.assertion_id))
        return hits[:bounded_limit]

    def query_global_graph(
        self,
        auth: AuthContext,
        *,
        as_of: str | None = None,
        system_as_of: str | None = None,
        compare_as_of: str | None = None,
        conglomerate: str | None = None,
        territory: str | None = None,
        entity_kind: Literal["all", "company", "person"] = "all",
        epistemic: EpistemicKind | None = None,
        only_conflicts: bool = False,
        only_fires: bool = False,
    ) -> GlobalGraphResponse:
        return assemble_global_graph(
            self.list_accounts(auth),
            as_of=as_of,
            system_as_of=system_as_of,
            compare_as_of=compare_as_of,
            conglomerate=conglomerate,
            territory=territory,
            entity_kind=entity_kind,
            epistemic=epistemic,
            only_conflicts=only_conflicts,
            only_fires=only_fires,
        )

    def get_account_at_time(
        self,
        account_id: str,
        auth: AuthContext,
        *,
        as_of: str | None = None,
        system_as_of: str | None = None,
    ) -> AccountRecord | None:
        acc = self.get_account(account_id, auth)
        if acc is None:
            return None
        return filter_account_bitemporal(acc, as_of=as_of, system_as_of=system_as_of)

    def get_evidence_bundle(
        self,
        account_id: str,
        auth: AuthContext,
        *,
        node_id: str | None = None,
        edge_id: str | None = None,
        provenance_id: str | None = None,
    ) -> EvidenceInspectorBundle | None:
        acc = self.get_account(account_id, auth)
        if acc is None:
            return None
        reviews = [
            r for r in self._evidence_reviews.get(auth.tenant_id, [])
            if r.account_id == account_id
        ]
        tenant_docs = {
            doc_id: doc
            for (tid, doc_id), doc in self._source_docs.items()
            if tid == auth.tenant_id
        }
        return build_evidence_bundle(
            acc,
            node_id=node_id,
            edge_id=edge_id,
            provenance_id=provenance_id,
            reviews=reviews,
            source_docs=tenant_docs,
        )

    def review_evidence(
        self,
        account_id: str,
        provenance_id: str,
        action: EvidenceReviewAction,
        auth: AuthContext,
        *,
        winning_source: str | None = None,
        note: str | None = None,
    ) -> EvidenceReviewRecord:
        acc = self.get_account(account_id, auth)
        if acc is None:
            raise LookupError(f"Account {account_id!r} not found or unauthorized.")
        rec = EvidenceReviewRecord(
            review_id=f"rev-{uuid4().hex[:10]}",
            account_id=account_id,
            provenance_id=provenance_id,
            action=action,
            winning_source=winning_source,
            note=note,
            actor_id=auth.subject_id,
            created_at=datetime.now(UTC).isoformat(),
        )
        self._evidence_reviews.setdefault(auth.tenant_id, []).insert(0, rec)
        return rec

    def save_source_document(self, doc: SourceDocumentRecord, auth: AuthContext) -> SourceDocumentRecord:
        self._source_docs[(auth.tenant_id, doc.doc_id)] = doc
        return doc

    def list_prospects(self, auth: AuthContext) -> list[PublicProspectRecord]:
        return [p for p in self._prospects if p.tenant_id == auth.tenant_id]

    def upsert_prospect(self, prospect: PublicProspectRecord, auth: AuthContext) -> PublicProspectRecord:
        scoped = prospect if prospect.tenant_id == auth.tenant_id else prospect.model_copy(update={"tenant_id": auth.tenant_id})
        for idx, existing in enumerate(self._prospects):
            if existing.id == scoped.id and existing.tenant_id == auth.tenant_id:
                self._prospects[idx] = scoped
                return scoped
        self._prospects.append(scoped)
        return scoped

    def list_entity_types(self, auth: AuthContext) -> list[EntityTypeDefinition]:
        return [v for (tid, _), v in sorted(self._entity_types.items()) if tid == auth.tenant_id]

    def register_entity_type(self, defn: EntityTypeDefinition, auth: AuthContext) -> EntityTypeDefinition:
        self._entity_types[(auth.tenant_id, defn.type_key)] = defn
        return defn

    def list_custom_entities(
        self,
        auth: AuthContext,
        *,
        type_key: str | None = None,
        account_id: str | None = None,
    ) -> list[CustomEntityRecord]:
        out: list[CustomEntityRecord] = []
        for (tid, _), rec in self._custom_entities.items():
            if tid != auth.tenant_id:
                continue
            if type_key and rec.type_key != type_key:
                continue
            if account_id and rec.account_id != account_id:
                continue
            out.append(rec)
        return out

    def upsert_custom_entity(self, entity: CustomEntityRecord, auth: AuthContext) -> CustomEntityRecord:
        self._custom_entities[(auth.tenant_id, entity.entity_id)] = entity
        return entity

    def list_source_health(self, auth: AuthContext) -> list[SourceHealthEntry]:
        return [v for (tid, _), v in sorted(self._source_health.items()) if tid == auth.tenant_id]

    def set_source_health(self, entry: SourceHealthEntry, auth: AuthContext) -> SourceHealthEntry:
        self._source_health[(auth.tenant_id, entry.source_system.strip().lower())] = entry.model_copy(
            update={"source_system": entry.source_system.strip().lower()}
        )
        return self._source_health[(auth.tenant_id, entry.source_system.strip().lower())]

    def find_personal_data(
        self,
        auth: AuthContext,
        identifier: str,
        identifier_type: str,
    ) -> dict[str, object]:
        payloads = [a.model_dump(by_alias=True) for a in self.list_accounts(auth)]
        res = find_personal_data_in_account_payloads(
            payloads,
            identifier=identifier,
            identifier_type=cast(IdentifierType, identifier_type),
        )
        res["contacts"] = []
        res["rawEpisodes"] = []
        res["rawEpisodeCount"] = 0
        res["tombstoned"] = False
        res["tombstoneErasedAt"] = None
        res["erasureJobs"] = []
        return res

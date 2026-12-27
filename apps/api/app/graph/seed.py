"""Minimal in-memory demo GraphRepository aligned with apps/web fixtures and gold evals."""

from __future__ import annotations

from typing import Literal

from .contracts import (
    AccountRecord,
    ActiveFireInfo,
    AuthContext,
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
    TimelineEvent,
)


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
                    provenance_id="prov-bpr-2",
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
                    provenance_id="prov-bpr-2",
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
                    provenance_id="prov-bpr-2",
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
                ),
                GraphEdgeData(
                    id="e-bpr-2",
                    source="bpr-legal",
                    target="bpr-gst-ka",
                    label="has_tax_unit",
                    epistemic=EpistemicKind.OBSERVED_FACT,
                ),
            ],
            timeline=[
                TimelineEvent(
                    id="tl-bpr-1",
                    date="2026-12-26",
                    category="Commercial",
                    title="FY26 Tally invoice rollup synced",
                    summary="INR 48.5L across 3 GSTIN branches",
                    epistemic=EpistemicKind.OBSERVED_FACT,
                    provenance_id="prov-bpr-2",
                )
            ],
            provenance={"prov-bpr-1": bpr_prov_1, "prov-bpr-2": bpr_prov_2},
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
            timeline=[],
            provenance={"prov-ath-1": ather_prov_1},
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
        self._accounts = _seed_accounts() if seed else []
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
                    next_ver = left_acc.contested_cluster.resolution_version + 1
                    if decision == "split":
                        self._accounts[left_idx] = left_acc.model_copy(
                            update={
                                "contested_cluster": ContestedClusterInfo(
                                    is_contested=True,
                                    reason=f"Split & rollup invalidated ({match_id})",
                                    resolution_version=next_ver,
                                )
                            }
                        )
                    else:
                        # Merge right GSTIN/claims into left if distinct account
                        new_nodes = list(left_acc.graph_nodes)
                        new_edges = list(left_acc.graph_edges)
                        if (
                            match.right.gstin
                            and match.right.gstin != "UNKNOWN"
                            and not any(n.statutory_id == match.right.gstin for n in new_nodes)
                        ):
                            tax_node_id = f"{left_acc.id}-gst-{match.right.gstin[:2]}"
                            legal_node = next(
                                (n for n in new_nodes if n.tier == HierarchyTier.LEGAL_ENTITY),
                                None,
                            )
                            prov_id = left_acc.claims[0].provenance_id if left_acc.claims else "prov-merge"
                            new_nodes.append(
                                GraphNodeData(
                                    id=tax_node_id,
                                    label=f"{match.right.city} Tax Unit ({match.right.gstin[:2]})",
                                    tier=HierarchyTier.TAX_UNIT,
                                    statutory_id=match.right.gstin,
                                    state_code=match.right.gstin[:2],
                                    hop=1,
                                    relationship="merged_tax_unit",
                                    provenance_id=prov_id,
                                    tenant_id=left_acc.tenant_id,
                                    territory=left_acc.territory,
                                )
                            )
                            if legal_node:
                                new_edges.append(
                                    GraphEdgeData(
                                        id=f"e-merge-{match_id}",
                                        source=legal_node.id,
                                        target=tax_node_id,
                                        label="has_tax_unit",
                                        epistemic=EpistemicKind.OBSERVED_FACT,
                                    )
                                )
                        self._accounts[left_idx] = left_acc.model_copy(
                            update={
                                "graph_nodes": new_nodes,
                                "graph_edges": new_edges,
                                "contested_cluster": ContestedClusterInfo(
                                    is_contested=False,
                                    reason=None,
                                    resolution_version=next_ver,
                                ),
                            }
                        )
                        if right_idx is not None and right_idx != left_idx:
                            self._accounts.pop(right_idx)
                return updated
        return None

    def rollback_match(self, match_id: str, auth: AuthContext) -> PossibleMatchCase | None:
        for idx, match in enumerate(self._matches):
            if match.id == match_id and self._is_match_allowed(match, auth):
                if match.status == "pending":
                    return match
                snapshot = self._merge_snapshots.pop(match_id, None)
                if snapshot is not None:
                    prev_accounts, prev_match = snapshot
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
                reverted = match.model_copy(update={"status": "pending"})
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

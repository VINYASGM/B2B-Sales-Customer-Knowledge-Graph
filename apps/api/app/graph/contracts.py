"""Shared Pydantic v2 domain contracts and injected P1/P2 Protocol ports."""

from __future__ import annotations

import re
from enum import StrEnum
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field


def to_camel(name: str) -> str:
    """Convert snake_case to camelCase including digit boundaries (e.g. stale_over_90d -> staleOver90d)."""
    return re.sub(r"_([a-z0-9])", lambda m: m.group(1).upper(), name)


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
    )


class EpistemicKind(StrEnum):
    OBSERVED_FACT = "OBSERVED_FACT"
    AI_INFERENCE = "AI_INFERENCE"


class CheckCoverageState(StrEnum):
    VERIFIED = "VERIFIED"
    CHECKED_NONE_FOUND = "CHECKED_NONE_FOUND"
    NOT_CHECKED = "NOT_CHECKED"


class HierarchyTier(StrEnum):
    COMMERCIAL_GROUP = "COMMERCIAL_GROUP"
    LEGAL_ENTITY = "LEGAL_ENTITY"
    TAX_UNIT = "TAX_UNIT"
    SITE_OR_LAB = "SITE_OR_LAB"


class ProvenanceConflict(CamelModel):
    source_label: str
    value: str
    ingested_at: str
    excerpt: str


DiffState = Literal["unchanged", "added", "modified", "superseded", "disputed"]


class ProvenanceRecord(CamelModel):
    id: str
    epistemic: EpistemicKind
    connector: str
    source_label: str
    source_url: str | None = None
    sha256_prefix: str
    valid_from: str
    valid_until: str | None = None
    ingested_at: str
    invalidated_at: str | None = None
    excerpt: str
    confidence: float = Field(ge=0.0, le=1.0)
    conflict_with: ProvenanceConflict | None = None
    source_doc_id: str | None = None


class ClaimItem(CamelModel):
    id: str
    label: str
    value: str
    category: Literal["commercial", "technical", "statutory", "signal"]
    epistemic: EpistemicKind
    stale_over_90d: bool = False
    last_verified_at: str
    provenance_id: str
    valid_from: str | None = None
    valid_until: str | None = None
    ingested_at: str | None = None
    invalidated_at: str | None = None
    diff_state: DiffState = "unchanged"


class Stakeholder(CamelModel):
    id: str
    name: str
    role: str
    department: str
    email: str
    phone: str | None = None
    last_verified_at: str
    stale_over_90d: bool = False
    suppressed: bool = False
    suppression_reason: str | None = None
    consent_tag: str
    provenance_id: str
    is_minor_or_b2c_student: bool = False
    is_champion: bool = False
    is_blocker: bool = False
    job_changed: bool = False
    valid_from: str | None = None
    valid_until: str | None = None
    ingested_at: str | None = None
    invalidated_at: str | None = None
    diff_state: DiffState = "unchanged"


class GraphNodeData(CamelModel):
    id: str
    label: str
    tier: HierarchyTier | Literal["PERSON"]
    entity_kind: Literal["company", "person"] = "company"
    statutory_id: str | None = None
    state_code: str | None = None
    hop: Literal[0, 1, 2]
    relationship: str
    account_id: str | None = None
    role: str | None = None
    department: str | None = None
    email: str | None = None
    is_champion: bool = False
    is_blocker: bool = False
    job_changed: bool = False
    stale_over_90d: bool = False
    suppressed: bool = False
    contested: bool = False
    active_fire: bool = False
    provenance_id: str
    direct_claim_ids: list[str] = Field(default_factory=list)
    inherited_provenance_ids: list[str] = Field(default_factory=list)
    valid_from: str | None = None
    valid_until: str | None = None
    ingested_at: str | None = None
    invalidated_at: str | None = None
    diff_state: DiffState = "unchanged"
    tenant_id: str | None = None
    territory: str | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    epistemic: EpistemicKind | None = None
    has_conflict: bool = False
    commercial_group: str | None = None
    connector: str | None = None
    source_label: str | None = None


class GraphEdgeData(CamelModel):
    id: str
    source: str
    target: str
    label: str
    epistemic: EpistemicKind
    relationship_kind: str | None = None
    provenance_id: str | None = None
    confidence: float = Field(default=0.95, ge=0.0, le=1.0)
    valid_from: str | None = None
    valid_until: str | None = None
    ingested_at: str | None = None
    invalidated_at: str | None = None
    diff_state: DiffState = "unchanged"


class TimelineEvent(CamelModel):
    id: str
    date: str
    category: Literal["Commercial", "Support", "Statutory", "Stewardship"]
    title: str
    summary: str
    epistemic: EpistemicKind
    provenance_id: str
    valid_from: str | None = None
    valid_until: str | None = None
    ingested_at: str | None = None
    invalidated_at: str | None = None
    diff_state: DiffState = "unchanged"


class InvoiceRecord(CamelModel):
    id: str
    number: str
    amount_inr_lakhs: float = Field(ge=0.0)
    status: Literal["paid", "open", "overdue", "disputed"]
    issued_at: str
    due_at: str
    gstin: str | None = None
    valid_from: str
    valid_until: str | None = None
    ingested_at: str | None = None
    invalidated_at: str | None = None
    provenance_id: str
    epistemic: EpistemicKind = EpistemicKind.OBSERVED_FACT


class ContractRecord(CamelModel):
    id: str
    title: str
    value_inr_lakhs: float = Field(ge=0.0)
    status: Literal["active", "renewal_due", "expired", "superseded"]
    start_date: str
    end_date: str
    payment_terms: str
    valid_from: str
    valid_until: str | None = None
    ingested_at: str | None = None
    invalidated_at: str | None = None
    provenance_id: str
    epistemic: EpistemicKind = EpistemicKind.OBSERVED_FACT


class DealRecord(CamelModel):
    id: str
    title: str
    stage: Literal["discovery", "qualification", "proposal", "negotiation", "closed_won", "closed_lost"]
    amount_inr_lakhs: float = Field(ge=0.0)
    expected_close: str
    valid_from: str
    valid_until: str | None = None
    ingested_at: str | None = None
    invalidated_at: str | None = None
    provenance_id: str
    epistemic: EpistemicKind = EpistemicKind.OBSERVED_FACT


class SupportTicketRecord(CamelModel):
    id: str
    ticket_ref: str
    severity: Literal["P1", "P2", "P3"]
    status: Literal["open", "mitigated", "resolved"]
    summary: str
    opened_at: str
    resolved_at: str | None = None
    valid_from: str
    valid_until: str | None = None
    ingested_at: str | None = None
    invalidated_at: str | None = None
    provenance_id: str
    epistemic: EpistemicKind = EpistemicKind.OBSERVED_FACT


class BomItemRecord(CamelModel):
    id: str
    part_number: str
    description: str
    quantity: int = Field(ge=1)
    lifecycle_status: Literal["ACTIVE", "NRND", "EOL"]
    replacement_part: str | None = None
    valid_from: str
    valid_until: str | None = None
    ingested_at: str | None = None
    invalidated_at: str | None = None
    provenance_id: str
    epistemic: EpistemicKind = EpistemicKind.OBSERVED_FACT


class TenderRecord(CamelModel):
    id: str
    reference_id: str
    portal: str
    title: str
    value_inr_lakhs: float = Field(ge=0.0)
    status: Literal["active", "awarded", "closed"]
    published_at: str
    valid_from: str
    valid_until: str | None = None
    ingested_at: str | None = None
    invalidated_at: str | None = None
    provenance_id: str
    epistemic: EpistemicKind = EpistemicKind.OBSERVED_FACT


class CommunicationRecord(CamelModel):
    id: str
    channel: Literal["email", "call", "meeting", "whatsapp"]
    direction: Literal["inbound", "outbound"]
    subject: str
    excerpt: str
    contact_id: str | None = None
    occurred_at: str
    valid_from: str
    valid_until: str | None = None
    ingested_at: str | None = None
    invalidated_at: str | None = None
    provenance_id: str
    epistemic: EpistemicKind = EpistemicKind.OBSERVED_FACT


class SourceDocumentRecord(CamelModel):
    doc_id: str
    episode_id: str | None = None
    source_system: str
    title: str
    mime_type: str = "text/plain"
    body_text: str
    payload_hash: str
    valid_from: str
    ingested_at: str


EvidenceReviewAction = Literal["verified", "conflict_resolved", "disputed"]


class EvidenceReviewRecord(CamelModel):
    review_id: str
    account_id: str
    provenance_id: str
    action: EvidenceReviewAction
    winning_source: str | None = None
    note: str | None = None
    actor_id: str
    created_at: str


class EvidenceInspectorBundle(CamelModel):
    account_id: str
    subject_kind: Literal["node", "edge", "claim", "stakeholder", "timeline", "record", "account"]
    subject_id: str
    subject_label: str
    direct_claims: list[ClaimItem] = Field(default_factory=list)
    inherited_claims: list[ClaimItem] = Field(default_factory=list)
    inherited_from_label: str | None = None
    inherited_from_node_id: str | None = None
    sources: list[ProvenanceRecord] = Field(default_factory=list)
    conflicts: list[ProvenanceRecord] = Field(default_factory=list)
    source_document: SourceDocumentRecord | None = None
    reviews: list[EvidenceReviewRecord] = Field(default_factory=list)


class BiTemporalDiffSummary(CamelModel):
    added: int = 0
    modified: int = 0
    superseded: int = 0
    disputed: int = 0
    unchanged: int = 0


class TimelineMilestone(CamelModel):
    id: str
    date: str
    label: str
    category: Literal["Commercial", "Support", "Statutory", "Stewardship"]
    account_id: str
    ingested_at: str | None = None
    kind: Literal["valid", "recorded", "both"] = "valid"
    count: int = 1


class GlobalGraphResponse(CamelModel):
    nodes: list[GraphNodeData] = Field(default_factory=list)
    edges: list[GraphEdgeData] = Field(default_factory=list)
    milestones: list[TimelineMilestone] = Field(default_factory=list)
    diff_summary: BiTemporalDiffSummary = Field(default_factory=BiTemporalDiffSummary)
    as_of: str | None = None
    system_as_of: str | None = None
    compare_as_of: str | None = None
    total_conglomerates: int = 0
    total_company_nodes: int = 0
    total_person_nodes: int = 0


class HierarchyInfo(CamelModel):
    commercial_group: str
    legal_entity: str
    pan: str
    cin: str | None = None
    gstin: str
    site_name: str


class ActiveFireInfo(CamelModel):
    has_fire: bool
    ticket_id: str | None = None
    summary: str | None = None
    severity: Literal["P1", "P2"] | None = None


class ContestedClusterInfo(CamelModel):
    is_contested: bool
    reason: str | None = None
    resolution_version: int = 1


class CoverageCheck(CamelModel):
    source: str
    state: CheckCoverageState
    checked_at: str | None = None


class DraftOutreach(CamelModel):
    subject: str
    body: str
    target_stakeholder_id: str


class AccountRecord(CamelModel):
    id: str
    name: str
    trade_name: str | None = None
    industry: str
    region: str
    owner: str
    arr_inr_lakhs: float
    tenant_id: str = "tenant-demo"
    territory: str | None = None
    hierarchy: HierarchyInfo
    active_fire: ActiveFireInfo
    contested_cluster: ContestedClusterInfo
    coverage_checks: list[CoverageCheck] = Field(default_factory=list)
    claims: list[ClaimItem] = Field(default_factory=list)
    stakeholders: list[Stakeholder] = Field(default_factory=list)
    graph_nodes: list[GraphNodeData] = Field(default_factory=list)
    graph_edges: list[GraphEdgeData] = Field(default_factory=list)
    timeline: list[TimelineEvent] = Field(default_factory=list)
    provenance: dict[str, ProvenanceRecord] = Field(default_factory=dict)
    draft_outreach: DraftOutreach
    invoices: list[InvoiceRecord] = Field(default_factory=list)
    contracts: list[ContractRecord] = Field(default_factory=list)
    deals: list[DealRecord] = Field(default_factory=list)
    tickets: list[SupportTicketRecord] = Field(default_factory=list)
    bom_items: list[BomItemRecord] = Field(default_factory=list)
    tenders: list[TenderRecord] = Field(default_factory=list)
    communications: list[CommunicationRecord] = Field(default_factory=list)
    source_documents: dict[str, SourceDocumentRecord] = Field(default_factory=dict)
    diff_summary: BiTemporalDiffSummary | None = None
    milestones: list[TimelineMilestone] = Field(default_factory=list)


class BiTemporalAssertion(CamelModel):
    assertion_id: str
    subject_id: str
    predicate: str
    value: str
    epistemic: EpistemicKind
    source_system: str
    evidence_ids: list[str] = Field(min_length=1)
    valid_from: str
    valid_until: str | None = None
    ingested_at: str
    invalidated_at: str | None = None
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    resolution_version: int = 1
    tenant_id: str = "tenant-demo"
    territory: str | None = None
    is_human_override: bool = False


class TerritoryChip(CamelModel):
    id: str
    field: str
    operator: str
    value: str


class SignalItem(CamelModel):
    id: str
    account_id: str
    account_name: str
    title: str
    bucket: Literal["Hardware Design-In", "Expansion", "Renewal Risk", "Statutory"]
    owner: str
    detected_at: str
    actionable: bool
    suppressed_by_fire: bool
    suppressed_by_dpdp: bool
    suppression_reason: str | None = None
    epistemic: EpistemicKind
    severity_tier: Literal["critical_push", "daily_digest", "weekly_review"] = "daily_digest"
    recommended_action: str
    draft_subject: str
    draft_body: str
    provenance_summary: str


class PossibleMatchSide(CamelModel):
    account_id: str | None = None
    name: str
    source: str
    pan: str
    gstin: str
    city: str
    email: str


class PossibleMatchCase(CamelModel):
    id: str
    confidence: float = Field(ge=0.0, le=1.0)
    reason: str
    shared_email_warning: str | None = None
    left: PossibleMatchSide
    right: PossibleMatchSide
    survivorship_winner: Literal["left", "right"]
    status: Literal["pending", "merged", "split"]


class FlaggedIssue(CamelModel):
    id: str
    account_id: str
    account_name: str
    claim_label: str
    note: str
    reported_by: str
    reported_at: str
    status: Literal["open", "resolved"]


class AuthContext(CamelModel):
    subject_id: str
    tenant_id: str
    territories: list[str] = Field(default_factory=list)
    roles: list[str] = Field(default_factory=list)
    scopes: list[str] = Field(default_factory=list)
    is_admin: bool = False
    allow_unrestricted_territories: bool = False


class AuditEvent(CamelModel):
    event_id: str
    tenant_id: str
    actor_subject_id: str
    action: str
    resource: str
    outcome: Literal["allowed", "denied", "error"]
    timestamp: str
    metadata: dict[str, str | int | bool | None] = Field(default_factory=dict)


class SuppressionChecker(Protocol):
    def is_suppressed(self, identifier: str) -> tuple[bool, str | None]: ...


class AuditLogger(Protocol):
    def record(self, event: AuditEvent) -> None: ...
    def list_events(self, tenant_id: str, *, limit: int = 100, offset: int = 0) -> list[AuditEvent]: ...


class TokenVerifier(Protocol):
    def verify_bearer(self, token: str, required_audience: str, required_scope: str) -> AuthContext: ...


class DataHealthGauge(CamelModel):
    id: str
    label: str
    value: str
    target: str
    healthy: bool


class SemanticSearchHit(CamelModel):
    assertion_id: str
    subject_id: str
    predicate: str
    object_or_value: str
    epistemic_tier: str
    confidence: float = Field(ge=0.0, le=1.0)
    territory_id: str
    valid_from: str
    valid_until: str
    similarity: float = Field(ge=-1.0, le=1.0)


class GraphRepository(Protocol):
    def list_accounts(self, auth: AuthContext) -> list[AccountRecord]: ...
    def get_account(self, account_id: str, auth: AuthContext) -> AccountRecord | None: ...
    def upsert_account(self, account: AccountRecord, auth: AuthContext) -> AccountRecord: ...
    def list_signals(self, auth: AuthContext) -> list[SignalItem]: ...
    def list_matches(self, auth: AuthContext) -> list[PossibleMatchCase]: ...
    def upsert_match(self, match: PossibleMatchCase, auth: AuthContext) -> PossibleMatchCase: ...
    def adjudicate_match(
        self,
        match_id: str,
        decision: Literal["merged", "split"],
        auth: AuthContext,
    ) -> PossibleMatchCase | None: ...
    def rollback_match(self, match_id: str, auth: AuthContext) -> PossibleMatchCase | None: ...
    def list_flags(self, auth: AuthContext) -> list[FlaggedIssue]: ...
    def create_flag(self, flag: FlaggedIssue, auth: AuthContext) -> FlaggedIssue: ...
    def resolve_flag(self, flag_id: str, auth: AuthContext) -> FlaggedIssue | None: ...
    def approve_draft(self, draft_id: str, auth: AuthContext) -> bool: ...
    def semantic_search(self, query: str, auth: AuthContext, *, limit: int = 10) -> list[SemanticSearchHit]: ...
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
    ) -> GlobalGraphResponse: ...
    def get_account_at_time(
        self,
        account_id: str,
        auth: AuthContext,
        *,
        as_of: str | None = None,
        system_as_of: str | None = None,
    ) -> AccountRecord | None: ...
    def get_evidence_bundle(
        self,
        account_id: str,
        auth: AuthContext,
        *,
        node_id: str | None = None,
        edge_id: str | None = None,
        provenance_id: str | None = None,
    ) -> EvidenceInspectorBundle | None: ...
    def review_evidence(
        self,
        account_id: str,
        provenance_id: str,
        action: EvidenceReviewAction,
        auth: AuthContext,
        *,
        winning_source: str | None = None,
        note: str | None = None,
    ) -> EvidenceReviewRecord: ...
    def save_source_document(self, doc: SourceDocumentRecord, auth: AuthContext) -> SourceDocumentRecord: ...


def apply_match_decision_to_account(
    left_acc: AccountRecord,
    match: PossibleMatchCase,
    decision: Literal["merged", "split"],
) -> AccountRecord:
    """Apply a stewardship merge or split decision to the surviving left account projection."""
    next_ver = left_acc.contested_cluster.resolution_version + 1
    if decision == "split":
        return left_acc.model_copy(
            update={
                "contested_cluster": ContestedClusterInfo(
                    is_contested=True,
                    reason=f"Split & rollup invalidated ({match.id})",
                    resolution_version=next_ver,
                )
            }
        )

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
                    id=f"e-merge-{match.id}",
                    source=legal_node.id,
                    target=tax_node_id,
                    label="has_tax_unit",
                    epistemic=EpistemicKind.OBSERVED_FACT,
                )
            )
    return left_acc.model_copy(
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

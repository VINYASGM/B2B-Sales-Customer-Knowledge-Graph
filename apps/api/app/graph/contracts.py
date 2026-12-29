"""Shared Pydantic v2 domain contracts and injected P1/P2 Protocol ports."""

from __future__ import annotations

import re
from enum import StrEnum
from typing import Any, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, field_validator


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
    explanation: str | None = None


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


DataClassification = Literal["business", "personal"]
LawfulBasisKind = Literal[
    "consent",
    "legitimate_interest",
    "section_3c_ii_publicly_available",
    "contract",
]
UncertaintyLabel = Literal[
    "high_confidence",
    "moderate_confidence",
    "uncertain_single_weak",
    "disputed",
    "degraded_stale",
    "unknown",
]
CustomFieldType = Literal["string", "number", "boolean", "date", "string_list"]
SourceHealthStatus = Literal["healthy", "degraded", "unreachable"]

_INDIAN_PIN_RE = re.compile(r"^[1-9][0-9]{5}$")
_HSN_CODE_RE = re.compile(r"^[0-9]{4}(?:[0-9]{2}){0,2}$")


class PurposeMetadata(CamelModel):
    purpose: str
    lawful_basis: LawfulBasisKind
    retention_until: str | None = None
    collected_at: str


class PostalAddress(CamelModel):
    street: str
    city: str
    district: str
    state: str
    state_code: str
    pin_code: str
    address_kind: Literal["billing", "shipping", "registered", "site"] = "shipping"

    @field_validator("pin_code")
    @classmethod
    def _validate_indian_pin(cls, value: str) -> str:
        cleaned = value.strip()
        if not _INDIAN_PIN_RE.match(cleaned):
            raise ValueError(f"Invalid 6-digit Indian PIN code: {value!r}")
        return cleaned


class ProductItem(CamelModel):
    sku: str
    name: str
    category: str
    hsn_code: str
    unit: str = "pcs"

    @field_validator("hsn_code")
    @classmethod
    def _validate_hsn(cls, value: str) -> str:
        cleaned = re.sub(r"\s+", "", value)
        if not _HSN_CODE_RE.match(cleaned):
            raise ValueError(f"Invalid HSN code (expected 4, 6, or 8 digits): {value!r}")
        return cleaned


class OrderLineItem(CamelModel):
    sku: str
    product_name: str
    product_category: str
    hsn_code: str
    quantity: int = Field(ge=1)
    unit_price_inr: float = Field(ge=0.0)
    line_value_inr: float = Field(ge=0.0)


class OrderRecord(CamelModel):
    id: str
    order_id: str
    order_date: str
    invoice_gstin: str
    billing_address: PostalAddress
    shipping_address: PostalAddress
    line_items: list[OrderLineItem] = Field(default_factory=list)
    total_value_inr: float = Field(ge=0.0)
    valid_from: str
    valid_until: str | None = None
    ingested_at: str
    invalidated_at: str | None = None
    provenance_id: str
    epistemic: EpistemicKind = EpistemicKind.OBSERVED_FACT


class CartEvent(CamelModel):
    sku: str
    product_category: str | None = None
    action: Literal["add", "remove", "abandon", "checkout"]
    quantity: int = Field(ge=1)
    occurred_at: str


class WebSessionRecord(CamelModel):
    id: str
    session_id: str
    account_id: str | None = None
    anonymous_id: str | None = None
    device_id: str | None = None
    ip_address: str | None = None
    pages_viewed: list[str] = Field(default_factory=list)
    categories_viewed: list[str] = Field(default_factory=list)
    searches: list[str] = Field(default_factory=list)
    cart_events: list[CartEvent] = Field(default_factory=list)
    started_at: str
    ended_at: str | None = None
    time_on_site_sec: int = Field(default=0, ge=0)
    erased: bool = False
    purpose_meta: PurposeMetadata | None = None
    valid_from: str
    ingested_at: str
    invalidated_at: str | None = None
    provenance_id: str


class DeviceRecord(CamelModel):
    id: str
    device_id: str
    typed_company_name: str | None = None
    contact_id: str | None = None
    contact_name: str | None = None
    email: str | None = None
    email_domain: str | None = None
    phone: str | None = None
    gstin: str | None = None
    ip_address: str | None = None
    device_type: Literal["mobile", "desktop", "tablet"] = "desktop"
    user_agent: str
    platform: Literal["mobile", "desktop"] = "desktop"
    last_seen_at: str
    erased: bool = False
    purpose_meta: PurposeMetadata | None = None
    provenance_id: str


class ExternalSignalRecord(CamelModel):
    id: str
    signal_kind: Literal["import_record", "tender", "hiring", "registry_filing"]
    title: str
    summary: str
    hsn_codes: list[str] = Field(default_factory=list)
    product_categories: list[str] = Field(default_factory=list)
    value_inr_lakhs: float | None = Field(default=None, ge=0.0)
    observed_at: str
    last_seen_at: str
    source_label: str
    source_url: str | None = None
    source_weight: float = Field(default=0.75, ge=0.0, le=1.0)
    provenance_id: str
    valid_from: str
    valid_until: str | None = None
    ingested_at: str
    invalidated_at: str | None = None


class PublicProspectRecord(CamelModel):
    id: str
    company_name: str
    legal_entity: str
    pan: str | None = None
    gstin: str | None = None
    cin: str | None = None
    industry: str
    address: PostalAddress
    product_categories: list[str] = Field(default_factory=list)
    hsn_codes: list[str] = Field(default_factory=list)
    order_count: int = Field(default=0, ge=0)
    external_signals: list[ExternalSignalRecord] = Field(default_factory=list)
    provenance: dict[str, ProvenanceRecord] = Field(default_factory=dict)
    last_seen_at: str
    tenant_id: str = "tenant-demo"
    territory: str | None = None


class EntityTypeDefinition(CamelModel):
    type_key: str
    display_name: str
    description: str
    fields_schema: dict[str, CustomFieldType] = Field(default_factory=dict)
    classification: DataClassification = "business"
    created_at: str

    @field_validator("type_key")
    @classmethod
    def _validate_type_key(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not re.match(r"^[a-z][a-z0-9_]{1,62}$", cleaned):
            raise ValueError(
                f"type_key must match ^[a-z][a-z0-9_]{{1,62}}$, got {value!r}"
            )
        return cleaned


class CustomEntityRecord(CamelModel):
    entity_id: str
    type_key: str
    account_id: str | None = None
    label: str
    attributes: dict[str, Any] = Field(default_factory=dict)
    provenance_id: str | None = None
    valid_from: str
    ingested_at: str


class CorroborationSummary(CamelModel):
    fact_key: str
    sources: list[str] = Field(default_factory=list)
    independent_source_count: int = Field(default=0, ge=0)
    base_confidence: float = Field(ge=0.0, le=1.0)
    corroborated_confidence: float = Field(ge=0.0, le=1.0)
    has_disagreement: bool = False
    degraded_by_missing_source: bool = False
    last_seen_at: str
    uncertainty_label: UncertaintyLabel
    explanation: str | None = None


class SourceHealthEntry(CamelModel):
    source_system: str
    status: SourceHealthStatus = "healthy"
    penalty: float = Field(default=0.0, ge=0.0, le=1.0)
    last_checked_at: str
    error_detail: str | None = None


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
    email_domains: list[str] = Field(default_factory=list)
    phones: list[str] = Field(default_factory=list)
    addresses: list[PostalAddress] = Field(default_factory=list)
    product_categories: list[str] = Field(default_factory=list)
    orders: list[OrderRecord] = Field(default_factory=list)
    web_sessions: list[WebSessionRecord] = Field(default_factory=list)
    devices: list[DeviceRecord] = Field(default_factory=list)
    external_signals: list[ExternalSignalRecord] = Field(default_factory=list)
    corroborations: dict[str, CorroborationSummary] = Field(default_factory=dict)
    buying_stage: str | None = None
    likely_next_needs: list[str] = Field(default_factory=list)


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
    def list_prospects(self, auth: AuthContext) -> list[PublicProspectRecord]: ...
    def upsert_prospect(self, prospect: PublicProspectRecord, auth: AuthContext) -> PublicProspectRecord: ...
    def list_entity_types(self, auth: AuthContext) -> list[EntityTypeDefinition]: ...
    def register_entity_type(self, defn: EntityTypeDefinition, auth: AuthContext) -> EntityTypeDefinition: ...
    def list_custom_entities(
        self,
        auth: AuthContext,
        *,
        type_key: str | None = None,
        account_id: str | None = None,
    ) -> list[CustomEntityRecord]: ...
    def upsert_custom_entity(self, entity: CustomEntityRecord, auth: AuthContext) -> CustomEntityRecord: ...
    def list_source_health(self, auth: AuthContext) -> list[SourceHealthEntry]: ...
    def set_source_health(self, entry: SourceHealthEntry, auth: AuthContext) -> SourceHealthEntry: ...
    def find_personal_data(
        self,
        auth: AuthContext,
        identifier: str,
        identifier_type: str,
    ) -> dict[str, object]: ...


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

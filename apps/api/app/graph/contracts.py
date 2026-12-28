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
    excerpt: str
    confidence: float = Field(ge=0.0, le=1.0)
    conflict_with: ProvenanceConflict | None = None


class ClaimItem(CamelModel):
    id: str
    label: str
    value: str
    category: Literal["commercial", "technical", "statutory", "signal"]
    epistemic: EpistemicKind
    stale_over_90d: bool = False
    last_verified_at: str
    provenance_id: str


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


class GraphNodeData(CamelModel):
    id: str
    label: str
    tier: HierarchyTier
    statutory_id: str | None = None
    state_code: str | None = None
    hop: Literal[0, 1, 2]
    relationship: str
    contested: bool = False
    active_fire: bool = False
    provenance_id: str
    tenant_id: str | None = None
    territory: str | None = None


class GraphEdgeData(CamelModel):
    id: str
    source: str
    target: str
    label: str
    epistemic: EpistemicKind


class TimelineEvent(CamelModel):
    id: str
    date: str
    category: Literal["Commercial", "Support", "Statutory", "Stewardship"]
    title: str
    summary: str
    epistemic: EpistemicKind
    provenance_id: str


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

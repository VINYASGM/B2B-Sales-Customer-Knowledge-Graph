export type EpistemicKind = "OBSERVED_FACT" | "AI_INFERENCE";

export type CheckCoverageState = "VERIFIED" | "CHECKED_NONE_FOUND" | "NOT_CHECKED";

export type HierarchyTier =
  | "COMMERCIAL_GROUP"
  | "LEGAL_ENTITY"
  | "TAX_UNIT"
  | "SITE_OR_LAB";

export interface ProvenanceRecord {
  id: string;
  epistemic: EpistemicKind;
  connector: string;
  sourceLabel: string;
  sourceUrl?: string;
  sha256Prefix: string;
  validFrom: string;
  validUntil: string | null;
  ingestedAt: string;
  excerpt: string;
  confidence: number;
  conflictWith?: {
    sourceLabel: string;
    value: string;
    ingestedAt: string;
    excerpt: string;
  };
}

export interface ClaimItem {
  id: string;
  label: string;
  value: string;
  category: "commercial" | "technical" | "statutory" | "signal";
  epistemic: EpistemicKind;
  staleOver90d: boolean;
  lastVerifiedAt: string;
  provenanceId: string;
}

export interface Stakeholder {
  id: string;
  name: string;
  role: string;
  department: string;
  email: string;
  phone?: string;
  lastVerifiedAt: string;
  staleOver90d: boolean;
  suppressed: boolean;
  suppressionReason?: string;
  consentTag: string;
  provenanceId: string;
}

export interface GraphNodeData {
  id: string;
  label: string;
  tier: HierarchyTier;
  statutoryId?: string;
  stateCode?: string;
  hop: 0 | 1 | 2;
  relationship: string;
  contested?: boolean;
  activeFire?: boolean;
  provenanceId: string;
}

export interface GraphEdgeData {
  id: string;
  source: string;
  target: string;
  label: string;
  epistemic: EpistemicKind;
}

export interface TimelineEvent {
  id: string;
  date: string;
  category: "Commercial" | "Support" | "Statutory" | "Stewardship";
  title: string;
  summary: string;
  epistemic: EpistemicKind;
  provenanceId: string;
}

export interface AccountRecord {
  id: string;
  name: string;
  tradeName?: string;
  industry: string;
  region: string;
  owner: string;
  arrInrLakhs: number;
  territory?: string;
  hierarchy: {
    commercialGroup: string;
    legalEntity: string;
    pan: string;
    cin?: string;
    gstin: string;
    siteName: string;
  };
  activeFire: {
    hasFire: boolean;
    ticketId?: string;
    summary?: string;
    severity?: "P1" | "P2";
  };
  contestedCluster: {
    isContested: boolean;
    reason?: string;
    resolutionVersion: number;
  };
  coverageChecks: Array<{
    source: string;
    state: CheckCoverageState;
    checkedAt?: string;
  }>;
  claims: ClaimItem[];
  stakeholders: Stakeholder[];
  graphNodes: GraphNodeData[];
  graphEdges: GraphEdgeData[];
  timeline: TimelineEvent[];
  provenance: Record<string, ProvenanceRecord>;
  draftOutreach: {
    subject: string;
    body: string;
    targetStakeholderId: string;
  };
}

export interface TerritoryChip {
  id: string;
  field: string;
  operator: string;
  value: string;
}

export interface SignalItem {
  id: string;
  accountId: string;
  accountName: string;
  title: string;
  bucket: "Hardware Design-In" | "Expansion" | "Renewal Risk" | "Statutory";
  owner: string;
  detectedAt: string;
  actionable: boolean;
  suppressedByFire: boolean;
  suppressedByDpdp: boolean;
  suppressionReason?: string;
  epistemic: EpistemicKind;
  recommendedAction: string;
  draftSubject: string;
  draftBody: string;
  provenanceSummary: string;
}

export interface PossibleMatchCase {
  id: string;
  confidence: number;
  reason: string;
  sharedEmailWarning?: string;
  left: {
    name: string;
    source: string;
    pan: string;
    gstin: string;
    city: string;
    email: string;
  };
  right: {
    name: string;
    source: string;
    pan: string;
    gstin: string;
    city: string;
    email: string;
  };
  survivorshipWinner: "left" | "right";
  status: "pending" | "merged" | "split";
}

export interface FlaggedIssue {
  id: string;
  accountId: string;
  accountName: string;
  claimLabel: string;
  note: string;
  reportedBy: string;
  reportedAt: string;
  status: "open" | "resolved";
}

export interface DataHealthGauge {
  id: string;
  label: string;
  value: string;
  target: string;
  healthy: boolean;
}

export interface AuditEvent {
  eventId: string;
  tenantId: string;
  actorSubjectId: string;
  action: string;
  resource: string;
  outcome: "allowed" | "denied" | "error";
  timestamp: string;
  metadata: Record<string, string | number | boolean | null>;
}

export interface RecordValidationError {
  lineNumber: number;
  reason: string;
  rawExcerpt: string;
}

export interface NormalizedCustomerPreview {
  sourceRecordId: string;
  name: string;
  canonicalName: string;
  pan?: string | null;
  gstin?: string | null;
  cin?: string | null;
  stateCode?: string | null;
  matchDecision: "NEW_CLUSTER" | "AUTO_MERGE" | "POSSIBLE_MATCH";
  matchedAccountId?: string | null;
  matchConfidence: number;
  conflictsDetected: number;
}

export interface CustomerIngestionSummary {
  zeroMutations: boolean;
  recordsReceived: number;
  recordsAccepted: number;
  recordsRejected: number;
  newAccountsCreated: number;
  accountsMerged: number;
  possibleMatchesQueued: number;
  conflictsFlagged: number;
  errors: RecordValidationError[];
  previews: NormalizedCustomerPreview[];
  createdAccountIds: string[];
  mergedAccountIds?: string[];
}

export interface OnboardingPreviewResult extends Partial<CustomerIngestionSummary> {
  zeroMutations: boolean;
  sourcesAnalyzed: string[];
  resolvedClusters: number;
  panGstinLinkedPct: number;
  contestedQueued: number;
  flagshipAccountId: string | null;
}

export interface TerritoryQueryResult {
  query: string;
  chips: TerritoryChip[];
  hops: 1 | 2;
  totalCount: number;
  totalArrInrLakhs: number;
  results: AccountRecord[];
  summary?: string;
  unsupportedMetric?: string | null;
}

export interface SemanticSearchHit {
  assertionId: string;
  subjectId: string;
  predicate: string;
  objectOrValue: string;
  epistemicTier: string;
  confidence: number;
  territoryId: string;
  validFrom: string;
  validUntil: string;
  similarity: number;
}

export interface SemanticSearchResponse {
  query: string;
  hits: SemanticSearchHit[];
}

export type ComplianceIdentifierType = "email" | "phone" | "pan" | "external_id";
export type SuppressionChannel = "all" | "email" | "whatsapp" | "phone" | "linkedin" | "lead_discovery";

export interface ComplianceNotice {
  noticeId: string;
  tenantId: string;
  version: string;
  languageCode: string;
  section3cIiExempt: boolean;
  noticeTextSha256: string;
  publishedAt: string;
}

export interface GrievanceTicket {
  grievanceId: string;
  tenantId: string;
  principalHash: string;
  requestType: "access" | "correction" | "erasure" | "withdrawal" | "grievance";
  status: "open" | "in_review" | "resolved" | "rejected";
  submittedAt: string;
  dueAt: string;
  resolvedAt: string | null;
}

export interface ErasureJob {
  erasureJobId: string;
  tenantId: string;
  principalHash: string;
  identifierType: ComplianceIdentifierType;
  status: "scheduled_notice" | "completed" | "cancelled";
  noticeSentAt: string;
  executeAfter: string;
  completedAt: string | null;
}

export interface SuppressionEntry {
  suppressionId: string;
  tenantId: string;
  identifierHash: string;
  channel: SuppressionChannel;
  source: string;
  suppressedAt: string;
}

export interface ConnectorStatus {
  sourceSystem: string;
  mode: string;
  staleAfterHours: number;
  lastSyncedAt: string | null;
  lastRecordCount: number;
  lastError: string | null;
  cursorValue: string | null;
  isStale: boolean;
}

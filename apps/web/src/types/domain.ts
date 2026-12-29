export type EpistemicKind = "OBSERVED_FACT" | "AI_INFERENCE";

export type CheckCoverageState = "VERIFIED" | "CHECKED_NONE_FOUND" | "NOT_CHECKED";

export type HierarchyTier =
  | "COMMERCIAL_GROUP"
  | "LEGAL_ENTITY"
  | "TAX_UNIT"
  | "SITE_OR_LAB";

export type DiffState = "unchanged" | "added" | "modified" | "superseded" | "disputed";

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
  invalidatedAt?: string | null;
  excerpt: string;
  confidence: number;
  sourceDocId?: string | null;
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
  validFrom?: string | null;
  validUntil?: string | null;
  ingestedAt?: string | null;
  invalidatedAt?: string | null;
  diffState?: DiffState;
  explanation?: string | null;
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
  isMinorOrB2cStudent?: boolean;
  isChampion?: boolean;
  isBlocker?: boolean;
  jobChanged?: boolean;
  validFrom?: string | null;
  validUntil?: string | null;
  ingestedAt?: string | null;
  invalidatedAt?: string | null;
  diffState?: DiffState;
}

export interface GraphNodeData {
  id: string;
  label: string;
  tier: HierarchyTier | "PERSON";
  entityKind?: "company" | "person";
  statutoryId?: string;
  stateCode?: string;
  hop: 0 | 1 | 2;
  relationship: string;
  accountId?: string | null;
  role?: string | null;
  department?: string | null;
  email?: string | null;
  isChampion?: boolean;
  isBlocker?: boolean;
  jobChanged?: boolean;
  staleOver90d?: boolean;
  suppressed?: boolean;
  contested?: boolean;
  activeFire?: boolean;
  provenanceId: string;
  directClaimIds?: string[];
  inheritedProvenanceIds?: string[];
  validFrom?: string | null;
  validUntil?: string | null;
  ingestedAt?: string | null;
  invalidatedAt?: string | null;
  diffState?: DiffState;
  tenantId?: string | null;
  territory?: string | null;
  confidence?: number | null;
  epistemic?: EpistemicKind | null;
  hasConflict?: boolean;
  commercialGroup?: string | null;
  connector?: string | null;
  sourceLabel?: string | null;
}

export type ConfidenceBucket =
  | "fire"
  | "conflict"
  | "not_checked"
  | "none_found"
  | "very_low"
  | "low"
  | "moderate"
  | "high"
  | "verified";

export type ConfidenceFilterBucket =
  | "all"
  | "low"
  | "moderate"
  | "high"
  | "verified"
  | "conflict"
  | "fire"
  | "stale"
  | "ai";

export type HeatmapAxis = "dimensions" | "connectors" | "tiers";

export interface ConfidenceSummary {
  totalScored: number;
  avgConfidence: number;
  veryLowCount: number;
  lowCount: number;
  moderateCount: number;
  highCount: number;
  verifiedCount: number;
  conflictCount: number;
  fireCount: number;
  staleCount: number;
  aiInferenceCount: number;
}

export interface HeatmapColumn {
  id: string;
  label: string;
  shortLabel: string;
  description: string;
}

export interface HeatmapCell {
  key: string;
  rowId: string;
  colId: string;
  label: string;
  score: number | null;
  bucket: ConfidenceBucket;
  coverageState: CheckCoverageState;
  itemCount: number;
  aiCount: number;
  staleCount: number;
  conflictCount: number;
  fireCount: number;
  delta?: number | null;
  accountId?: string;
  targetNodeIds: string[];
  primaryProvenanceId?: string;
  connector?: string;
}

export interface HeatmapRow {
  id: string;
  label: string;
  subLabel?: string;
  accountId?: string;
  commercialGroup?: string;
  arrInrLakhs?: number;
  overallScore: number | null;
  overallBucket: ConfidenceBucket;
  conflictCount: number;
  fireCount: number;
  staleCount: number;
  aiCount: number;
  cells: Record<string, HeatmapCell>;
  children?: HeatmapRow[];
}

export interface HeatmapModel {
  axis: HeatmapAxis;
  columns: HeatmapColumn[];
  rows: HeatmapRow[];
}

export interface GraphEdgeData {
  id: string;
  source: string;
  target: string;
  label: string;
  epistemic: EpistemicKind;
  relationshipKind?: string | null;
  provenanceId?: string | null;
  confidence?: number;
  validFrom?: string | null;
  validUntil?: string | null;
  ingestedAt?: string | null;
  invalidatedAt?: string | null;
  diffState?: DiffState;
}

export interface TimelineEvent {
  id: string;
  date: string;
  category: "Commercial" | "Support" | "Statutory" | "Stewardship";
  title: string;
  summary: string;
  epistemic: EpistemicKind;
  provenanceId: string;
  validFrom?: string | null;
  validUntil?: string | null;
  ingestedAt?: string | null;
  invalidatedAt?: string | null;
  diffState?: DiffState;
}

export interface InvoiceRecord {
  id: string;
  number: string;
  amountInrLakhs: number;
  status: "paid" | "open" | "overdue" | "disputed";
  issuedAt: string;
  dueAt: string;
  gstin?: string | null;
  validFrom: string;
  validUntil?: string | null;
  ingestedAt?: string | null;
  invalidatedAt?: string | null;
  provenanceId: string;
  epistemic: EpistemicKind;
}

export interface ContractRecord {
  id: string;
  title: string;
  valueInrLakhs: number;
  status: "active" | "renewal_due" | "expired" | "superseded";
  startDate: string;
  endDate: string;
  paymentTerms: string;
  validFrom: string;
  validUntil?: string | null;
  ingestedAt?: string | null;
  invalidatedAt?: string | null;
  provenanceId: string;
  epistemic: EpistemicKind;
}

export interface DealRecord {
  id: string;
  title: string;
  stage: "discovery" | "qualification" | "proposal" | "negotiation" | "closed_won" | "closed_lost";
  amountInrLakhs: number;
  expectedClose: string;
  validFrom: string;
  validUntil?: string | null;
  ingestedAt?: string | null;
  invalidatedAt?: string | null;
  provenanceId: string;
  epistemic: EpistemicKind;
}

export interface SupportTicketRecord {
  id: string;
  ticketRef: string;
  severity: "P1" | "P2" | "P3";
  status: "open" | "mitigated" | "resolved";
  summary: string;
  openedAt: string;
  resolvedAt?: string | null;
  validFrom: string;
  validUntil?: string | null;
  ingestedAt?: string | null;
  invalidatedAt?: string | null;
  provenanceId: string;
  epistemic: EpistemicKind;
}

export interface BomItemRecord {
  id: string;
  partNumber: string;
  description: string;
  quantity: number;
  lifecycleStatus: "ACTIVE" | "NRND" | "EOL";
  replacementPart?: string | null;
  validFrom: string;
  validUntil?: string | null;
  ingestedAt?: string | null;
  invalidatedAt?: string | null;
  provenanceId: string;
  epistemic: EpistemicKind;
}

export interface TenderRecord {
  id: string;
  referenceId: string;
  portal: string;
  title: string;
  valueInrLakhs: number;
  status: "active" | "awarded" | "closed";
  publishedAt: string;
  validFrom: string;
  validUntil?: string | null;
  ingestedAt?: string | null;
  invalidatedAt?: string | null;
  provenanceId: string;
  epistemic: EpistemicKind;
}

export interface CommunicationRecord {
  id: string;
  channel: "email" | "call" | "meeting" | "whatsapp";
  direction: "inbound" | "outbound";
  subject: string;
  excerpt: string;
  contactId?: string | null;
  occurredAt: string;
  validFrom: string;
  validUntil?: string | null;
  ingestedAt?: string | null;
  invalidatedAt?: string | null;
  provenanceId: string;
  epistemic: EpistemicKind;
}

export interface SourceDocumentRecord {
  docId: string;
  episodeId?: string | null;
  sourceSystem: string;
  title: string;
  mimeType: string;
  bodyText: string;
  payloadHash: string;
  validFrom: string;
  ingestedAt: string;
}

export type EvidenceReviewAction = "verified" | "conflict_resolved" | "disputed";

export interface EvidenceReviewRecord {
  reviewId: string;
  accountId: string;
  provenanceId: string;
  action: EvidenceReviewAction;
  winningSource?: string | null;
  note?: string | null;
  actorId: string;
  createdAt: string;
}

export interface EvidenceInspectorBundle {
  accountId: string;
  subjectKind: "node" | "edge" | "claim" | "stakeholder" | "timeline" | "record" | "account";
  subjectId: string;
  subjectLabel: string;
  directClaims: ClaimItem[];
  inheritedClaims: ClaimItem[];
  inheritedFromLabel?: string | null;
  inheritedFromNodeId?: string | null;
  sources: ProvenanceRecord[];
  conflicts: ProvenanceRecord[];
  sourceDocument?: SourceDocumentRecord | null;
  reviews: EvidenceReviewRecord[];
}

export interface BiTemporalDiffSummary {
  added: number;
  modified: number;
  superseded: number;
  disputed: number;
  unchanged: number;
}

export interface TimelineMilestone {
  id: string;
  date: string;
  label: string;
  category: "Commercial" | "Support" | "Statutory" | "Stewardship";
  accountId: string;
  ingestedAt?: string | null;
  kind?: "valid" | "recorded" | "both";
  count?: number;
}

export interface GlobalGraphResponse {
  nodes: GraphNodeData[];
  edges: GraphEdgeData[];
  milestones: TimelineMilestone[];
  diffSummary: BiTemporalDiffSummary;
  asOf?: string | null;
  systemAsOf?: string | null;
  compareAsOf?: string | null;
  totalConglomerates: number;
  totalCompanyNodes: number;
  totalPersonNodes: number;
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
  invoices?: InvoiceRecord[];
  contracts?: ContractRecord[];
  deals?: DealRecord[];
  tickets?: SupportTicketRecord[];
  bomItems?: BomItemRecord[];
  tenders?: TenderRecord[];
  communications?: CommunicationRecord[];
  sourceDocuments?: Record<string, SourceDocumentRecord>;
  diffSummary?: BiTemporalDiffSummary | null;
  milestones?: TimelineMilestone[];
  emailDomains?: string[];
  phones?: string[];
  addresses?: PostalAddress[];
  productCategories?: string[];
  orders?: OrderRecord[];
  webSessions?: WebSessionRecord[];
  devices?: DeviceRecord[];
  externalSignals?: ExternalSignalRecord[];
  corroborations?: Record<string, CorroborationSummary>;
  buyingStage?: string | null;
  likelyNextNeeds?: string[];
}

export type DataClassification = "business" | "personal";
export type CustomFieldType = "string" | "number" | "boolean" | "date" | "string_list";
export type SourceHealthStatus = "healthy" | "degraded" | "unreachable";
export type UncertaintyLabel =
  | "high_confidence"
  | "moderate_confidence"
  | "uncertain_single_weak"
  | "disputed"
  | "degraded_stale"
  | "unknown";

export interface PurposeMetadata {
  purpose: string;
  lawfulBasis: "consent" | "legitimate_interest" | "section_3c_ii_publicly_available" | "contract";
  retentionUntil?: string | null;
  collectedAt: string;
}

export interface PostalAddress {
  street: string;
  city: string;
  district: string;
  state: string;
  stateCode: string;
  pinCode: string;
  addressKind: "billing" | "shipping" | "registered" | "site";
}

export interface OrderLineItem {
  sku: string;
  productName: string;
  productCategory: string;
  hsnCode: string;
  quantity: number;
  unitPriceInr: number;
  lineValueInr: number;
}

export interface OrderRecord {
  id: string;
  orderId: string;
  orderDate: string;
  invoiceGstin: string;
  billingAddress: PostalAddress;
  shippingAddress: PostalAddress;
  lineItems: OrderLineItem[];
  totalValueInr: number;
  validFrom: string;
  validUntil?: string | null;
  ingestedAt: string;
  invalidatedAt?: string | null;
  provenanceId: string;
  epistemic: EpistemicKind;
}

export interface CartEvent {
  sku: string;
  productCategory?: string | null;
  action: "add" | "remove" | "abandon" | "checkout";
  quantity: number;
  occurredAt: string;
}

export interface WebSessionRecord {
  id: string;
  sessionId: string;
  accountId?: string | null;
  anonymousId?: string | null;
  deviceId?: string | null;
  ipAddress?: string | null;
  pagesViewed: string[];
  categoriesViewed: string[];
  searches: string[];
  cartEvents: CartEvent[];
  startedAt: string;
  endedAt?: string | null;
  timeOnSiteSec: number;
  erased: boolean;
  purposeMeta?: PurposeMetadata | null;
  validFrom: string;
  ingestedAt: string;
  provenanceId: string;
}

export interface DeviceRecord {
  id: string;
  deviceId: string;
  typedCompanyName?: string | null;
  contactId?: string | null;
  contactName?: string | null;
  email?: string | null;
  emailDomain?: string | null;
  phone?: string | null;
  gstin?: string | null;
  ipAddress?: string | null;
  deviceType: "mobile" | "desktop" | "tablet";
  userAgent: string;
  platform: "mobile" | "desktop";
  lastSeenAt: string;
  erased: boolean;
  purposeMeta?: PurposeMetadata | null;
  provenanceId: string;
}

export interface CorroborationSummary {
  factKey: string;
  sources: string[];
  independentSourceCount: number;
  baseConfidence: number;
  corroboratedConfidence: number;
  hasDisagreement: boolean;
  degradedByMissingSource: boolean;
  lastSeenAt: string;
  uncertaintyLabel: UncertaintyLabel;
  explanation?: string | null;
}

export interface ExternalSignalRecord {
  id: string;
  signalKind: "import_record" | "tender" | "hiring" | "registry_filing";
  title: string;
  summary: string;
  hsnCodes: string[];
  productCategories: string[];
  valueInrLakhs?: number | null;
  observedAt: string;
  lastSeenAt: string;
  sourceLabel: string;
  sourceUrl?: string | null;
  sourceWeight: number;
  provenanceId: string;
  validFrom: string;
  ingestedAt: string;
  corroboration?: CorroborationSummary;
}

export interface EntityTypeDefinition {
  typeKey: string;
  displayName: string;
  description: string;
  fieldsSchema: Record<string, CustomFieldType>;
  classification: DataClassification;
  createdAt: string;
}

export interface CustomEntityRecord {
  entityId: string;
  typeKey: string;
  accountId?: string | null;
  label: string;
  attributes: Record<string, unknown>;
  provenanceId?: string | null;
  validFrom: string;
  ingestedAt: string;
}

export interface SourceHealthEntry {
  sourceSystem: string;
  status: SourceHealthStatus;
  penalty: number;
  lastCheckedAt: string;
  errorDetail?: string | null;
}

export interface AccountLookupHit {
  accountId: string;
  accountName: string;
  matchedBy: "gstin" | "pan" | "cin" | "email_domain" | "phone" | "name";
  matchedValue: string;
  score: number;
  region: string;
  gstin: string;
  activeFire: boolean;
  orderCount: number;
  totalOrderValueInr: number;
  buyingStage?: string | null;
}

export interface AccountBriefPayload {
  accountId: string;
  accountName: string;
  resolutionVersion: number;
  activeFireBanner?: string | null;
  upsellSuppressed: boolean;
  contestedBanner?: string | null;
  citedClaims: ClaimItem[];
  rawTextEvidence: string[];
  subgraphNodes: GraphNodeData[];
  pprScores: Record<string, number>;
  publicEvidenceSummary?: string | null;
  publicEvidenceDegraded: boolean;
  insufficientEvidence: boolean;
  disclosures: Record<string, string>;
  whoAndWhere?: {
    legalEntity: string;
    commercialGroup: string;
    pan: string;
    cin?: string | null;
    gstin: string;
    region: string;
    industry: string;
    owner: string;
    emailDomains: string[];
    phones: string[];
    addresses: PostalAddress[];
    contacts: Stakeholder[];
  } | null;
  purchaseHistory?: {
    totalOrders: number;
    totalValueInr: number;
    lastOrderDate?: string | null;
    topHsnCodes: string[];
    topCategories: string[];
    recentOrders: OrderRecord[];
  } | null;
  browsingActivity?: {
    sessionCount: number;
    erasedSessionCount: number;
    totalTimeOnSiteSec: number;
    topCategoriesViewed: string[];
    recentSearches: string[];
    abandonedCarts: CartEvent[];
    lastObservedAt?: string | null;
    recentSessions: WebSessionRecord[];
    epistemic: EpistemicKind;
  } | null;
  publicProjects?: ExternalSignalRecord[];
  whatToPitch?: {
    status?: "ready" | "suppressed_by_fire" | "unknown";
    suppressedByFire: boolean;
    buyingStage: string;
    projectActivity: string;
    inferredIndustry: string;
    inferredIndustryConfidence?: number;
    uncertaintyLabel?: UncertaintyLabel;
    stageExplanation?: string;
    industryExplanation?: string;
    explanation?: string;
    likelyNextNeeds: NextNeedItem[];
    degraded: boolean;
    epistemic: EpistemicKind;
  } | null;
  degradedSources?: string[];
  customRecords?: CustomEntityRecord[];
}

export interface TerritoryStructuredFilters {
  pinCode?: string | null;
  city?: string | null;
  district?: string | null;
  state?: string | null;
  industry?: string | null;
  productCategory?: string | null;
  excludeFire?: boolean;
}

export interface TerritoryRankedRow {
  accountId: string;
  accountName: string;
  primaryPin?: string | null;
  district?: string | null;
  city?: string | null;
  region: string;
  industry: string;
  orderValueInr: number;
  arrInrLakhs: number;
  lastOrderDate?: string | null;
  daysSinceLastOrder?: number | null;
  activeFire: boolean;
  topCategory?: string | null;
  nextNeedSummary?: string | null;
  primaryContactName?: string | null;
  primaryContactRole?: string | null;
  rankScore: number;
}

export interface LookalikeEvidenceItem {
  signalId: string;
  signalKind: string;
  title: string;
  sourceLabel: string;
  lastSeenAt: string;
  confidence: number;
  hsnCodes: string[];
}

export interface LookalikeLeadCandidate {
  prospectId: string;
  companyName: string;
  legalEntity: string;
  industry: string;
  city: string;
  district: string;
  state: string;
  pinCode: string;
  gstin?: string | null;
  pan?: string | null;
  similarityScore: number;
  matchedCustomerAnchors: string[];
  evidenceReasons: LookalikeEvidenceItem[];
  productCategories: string[];
  hsnCodes: string[];
  neverOrderedVerified: boolean;
  orderCount: number;
  lastSeenAt: string;
  epistemic: EpistemicKind;
  explanation?: string | null;
}

export interface PublicLeadDiscoveryResult {
  leads: LookalikeLeadCandidate[];
  totalProspectsEvaluated: number;
  excludedExistingOrOrdered: number;
}

export interface NextNeedItem {
  productCategory: string;
  rationale: string;
  confidence: number;
  epistemic: EpistemicKind;
  evidenceIds: string[];
  sources: string[];
  evidencePillars: string[];
  degraded: boolean;
  explanation?: string | null;
}

export interface AccountNeedInference {
  accountId: string;
  accountName: string;
  inferredIndustry: string;
  inferredIndustryConfidence: number;
  projectActivity: string;
  buyingStage: string;
  likelyNextNeeds: NextNeedItem[];
  evidencePillarsUsed: string[];
  degraded: boolean;
  suppressedByFire: boolean;
  uncertaintyLabel?: UncertaintyLabel;
  stageExplanation?: string;
  industryExplanation?: string;
}

export interface DsrLookupResult {
  identifierHash: string;
  identifierType: ComplianceIdentifierType;
  stakeholders: Array<{ accountId: string; accountName: string; stakeholderId: string; name: string; erased: boolean }>;
  devices: Array<{ accountId: string; accountName: string; deviceRecordId: string; deviceId: string; erased: boolean; typedCompanyNameRetained?: string | null }>;
  webSessions: Array<{ accountId: string; accountName: string; sessionId: string; erased: boolean }>;
  contacts?: Array<{ contactId: string; canonicalName: string; erased: boolean }>;
  rawEpisodes?: Array<{ episodeId: string; sourceSystem: string }>;
  rawEpisodeCount?: number;
  tombstoned: boolean;
  tombstoneErasedAt?: string | null;
  erasureJobs: Array<{ erasureJobId: string; status: string; executeAfter?: string | null; completedAt?: string | null }>;
  totalPersonalHits: number;
  businessRecordsRetained: number;
  retainedOrderValueInr: number;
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
  severityTier?: "critical_push" | "daily_digest" | "weekly_review";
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
  hierarchyNodesCount?: number;
  contactsCount?: number;
  invoicesCount?: number;
  contractsCount?: number;
  dealsCount?: number;
  ticketsCount?: number;
  bomItemsCount?: number;
  tendersCount?: number;
  communicationsCount?: number;
  edgesCount?: number;
  provenanceCount?: number;
  episodesPersisted?: number;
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
  rankedRows?: TerritoryRankedRow[];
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

export type ComplianceIdentifierType =
  | "email"
  | "phone"
  | "pan"
  | "external_id"
  | "ip_address"
  | "device_id";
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

export interface WhitespaceRow {
  accountId: string;
  accountName: string;
  commercialGroup: string;
  region: string;
  owner: string;
  arrInrLakhs: number;
  activeCategories: string[];
  missingCategories: string[];
  presentDepartments: string[];
  missingBuyingCommittee: string[];
  siblingUnits: number;
  peerGroupOpportunities: string[];
  whitespaceScore: number;
  blockedByFire: boolean;
  contested: boolean;
  recommendedPlay: string;
  epistemic: EpistemicKind;
}

export interface WhitespaceMatrixResponse {
  totalAccounts: number;
  totalArrInrLakhs: number;
  blockedByFireCount: number;
  contestedCount: number;
  highOpportunityCount: number;
  rows: WhitespaceRow[];
}

export interface SignalAnalyticsResponse {
  totalSignals: number;
  actionableCount: number;
  actionabilityRate: number;
  targetActionabilityRate: number;
  meetsActionabilityTarget: boolean;
  suppressedByFireCount: number;
  suppressedByDpdpCount: number;
  approvedOutreachCount: number;
  signalToMeetingRate: number;
  bySeverityTier: Record<string, number>;
  byBucket: Record<string, number>;
}

export type WriteBackTarget =
  | "salesforce"
  | "hubspot"
  | "zoho_crm"
  | "tally_prime"
  | "zendesk"
  | "shopify";

export interface WriteBackFieldDiff {
  field: string;
  before?: string | null;
  after?: string | null;
  allowClear?: boolean;
}

export interface WriteBackPlan {
  planId: string;
  tenantId: string;
  targetSystem: WriteBackTarget;
  accountId: string;
  diffs: WriteBackFieldDiff[];
  planSha256: string;
  status: "previewed" | "approved" | "blocked" | "executed";
  blockedReasons: string[];
  resolutionVersion: number;
  createdAt: string;
  approvedBy?: string | null;
  approvedAt?: string | null;
  executionMode?: "replay" | "live" | null;
  executedAt?: string | null;
  remoteId?: string | null;
}

export interface ObsolescenceAlert {
  partNumber: string;
  quantity: number;
  lifecycleStatus: "NRND" | "EOL";
  replacementPart: string;
  lastTimeBuyDate: string;
  provenanceSource: string;
}

export interface HardwareDesignInReport {
  accountId: string;
  currentStage:
    | "none"
    | "datasheet_sample"
    | "dev_kit"
    | "custom_pcb_3d"
    | "dfm_review"
    | "volume_bom";
  detectedStages: string[];
  nextStage: string | null;
  obsolescenceAlerts: ObsolescenceAlert[];
  upsellPausedByFire: boolean;
  recommendedAction: string;
  epistemic: EpistemicKind;
}

export interface BriefSnapshot {
  snapshotId: string;
  tenantId: string;
  accountId: string;
  accountName: string;
  resolutionVersion: number;
  summary: string;
  claimCount: number;
  activeFireOpen: boolean;
  snapshotSha256: string;
  createdBy: string;
  createdAt: string;
  expiresAt?: string | null;
  epistemic: "SNAPSHOT_POINT_IN_TIME";
}

export interface AccountNote {
  noteId: string;
  tenantId: string;
  accountId: string;
  authorId: string;
  body: string;
  mentions: string[];
  createdAt: string;
  epistemic: "INTERNAL_NOTE";
}

export interface WarmIntroPath {
  contactName: string;
  relationType: "champion_move" | "commercial_group_peer";
  hopCount: 1 | 2;
  sourceAccountId: string;
  sourceAccountName: string;
  targetAccountId: string;
  staleOver90d: boolean;
  provenanceId: string;
  epistemic: EpistemicKind;
}

export interface WarmIntroResponse {
  accountId: string;
  paths: WarmIntroPath[];
  excludedSuppressedCount: number;
  excludedMinorCount: number;
  complianceNote: string;
}

export interface RepCapacityRow {
  owner: string;
  accountCount: number;
  arrInrLakhs: number;
  avgWhitespaceScore: number;
  overloaded: boolean;
  meetsQuota: boolean;
  quotaAttainmentPct: number | null;
}

export interface TerritorySimulationResponse {
  baseline: RepCapacityRow[];
  simulated: RepCapacityRow[];
  reassignedCount: number;
  excludedCount: number;
  repAccountCeiling: number;
  repQuotaInrLakhs: number | null;
}

export type DecisionOutcome =
  | "brief_viewed"
  | "territory_query"
  | "signal_accepted"
  | "meeting_booked"
  | "pipeline_created"
  | "closed_won"
  | "closed_lost";

export interface DecisionLogEntry {
  decisionId: string;
  tenantId: string;
  accountId: string;
  actorId: string;
  outcome: DecisionOutcome;
  signalBucket?: string | null;
  resolutionVersion: number;
  note?: string | null;
  createdAt: string;
}

export interface BucketCalibrationRow {
  signalBucket: string;
  totalLogged: number;
  positiveCount: number;
  closedLostCount: number;
  positiveRate: number;
  suggestedWeight: number;
}

export interface SignalCalibrationResponse {
  totalDecisions: number;
  buckets: BucketCalibrationRow[];
  disclosure: string;
}

export interface ObjectionPrompt {
  topic: string;
  evidenceBasis: string;
  suggestedResponse: string;
  severity: "high" | "medium" | "low";
  explanation?: string | null;
}

export interface ReadinessCoachResponse {
  accountId: string;
  status: "ready" | "insufficient_evidence";
  objections: ObjectionPrompt[];
  epistemic: EpistemicKind;
  explanation?: string | null;
  disclosure: string;
}

export interface FieldCaptureResult {
  episodeId: string;
  sourceSystem: string;
  sourceRecordId: string;
  payloadHash: string;
  location?: string | null;
  messageKind: string;
  activeFire: boolean;
  gstins: string[];
  emails: string[];
  phones: string[];
  bomItems: Array<{ part_number: string; quantity: number }>;
}

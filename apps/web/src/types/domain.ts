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

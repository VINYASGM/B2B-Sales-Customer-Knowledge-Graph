import {
  ACCOUNTS,
  DATA_HEALTH_GAUGES,
  INITIAL_FLAGS,
  POSSIBLE_MATCHES,
  SIGNALS,
} from "../../data/fixtures";
import type {
  AccountBriefPayload,
  AccountLookupHit,
  AccountNeedInference,
  AccountNote,
  AccountRecord,
  AuditEvent,
  BriefSnapshot,
  ComplianceIdentifierType,
  ComplianceNotice,
  ConnectorStatus,
  CustomEntityRecord,
  CustomerIngestionSummary,
  DataHealthGauge,
  DecisionLogEntry,
  DecisionOutcome,
  DsrLookupResult,
  EntityTypeDefinition,
  ErasureJob,
  EvidenceInspectorBundle,
  EvidenceReviewAction,
  EvidenceReviewRecord,
  FieldCaptureResult,
  FlaggedIssue,
  GlobalGraphResponse,
  GraphNodeData,
  GrievanceTicket,
  HardwareDesignInReport,
  OnboardingPreviewResult,
  PossibleMatchCase,
  PublicLeadDiscoveryResult,
  ReadinessCoachResponse,
  SemanticSearchResponse,
  SignalAnalyticsResponse,
  SignalCalibrationResponse,
  SignalItem,
  SourceHealthEntry,
  SourceHealthStatus,
  SuppressionChannel,
  SuppressionEntry,
  TerritoryChip,
  TerritoryQueryResult,
  TerritorySimulationResponse,
  TerritoryStructuredFilters,
  WarmIntroResponse,
  WhitespaceMatrixResponse,
  WriteBackFieldDiff,
  WriteBackPlan,
  WriteBackTarget,
} from "../../types/domain";

export class ApiAuthError extends Error {
  readonly status: 401 | 403;
  constructor(status: 401 | 403, message = "Session expired or unauthorized") {
    super(message);
    this.name = "ApiAuthError";
    this.status = status;
  }
}

export interface ApiClientOptions {
  baseUrl?: string;
  useDemoFixtures?: boolean;
  getToken?: () => string | null | Promise<string | null>;
  onUnauthorized?: (status: 401 | 403) => void | Promise<void>;
}

export class CkgApiClient {
  private readonly baseUrl: string;
  private readonly useDemoFixtures: boolean;
  private readonly getToken?: () => string | null | Promise<string | null>;
  private readonly onUnauthorized?: (status: 401 | 403) => void | Promise<void>;
  private unauthInFlight: Promise<void> | null = null;

  constructor(options: ApiClientOptions = {}) {
    this.baseUrl = options.baseUrl ?? "";
    this.useDemoFixtures =
      options.useDemoFixtures ??
      process.env.NEXT_PUBLIC_DEMO_FIXTURES === "true";
    this.getToken = options.getToken;
    this.onUnauthorized = options.onUnauthorized;
  }

  private async request<T>(
    path: string,
    init: RequestInit = {},
    demoFallback?: () => T
  ): Promise<T> {
    if (this.useDemoFixtures && demoFallback) {
      return demoFallback();
    }

    const token = this.getToken ? await this.getToken() : null;
    const authHeaders: Record<string, string> = token
      ? { Authorization: `Bearer ${token}` }
      : {};

    const res = await fetch(`${this.baseUrl}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...authHeaders,
        ...(init.headers ?? {}),
      },
    });

    if (res.status === 401) {
      if (this.onUnauthorized) {
        if (!this.unauthInFlight) {
          this.unauthInFlight = Promise.resolve(this.onUnauthorized(401)).finally(() => {
            this.unauthInFlight = null;
          });
        }
        await this.unauthInFlight;
      }
      throw new ApiAuthError(401, "Session expired or unauthorized");
    }

    if (res.status === 403) {
      let detail = "Forbidden: insufficient permissions for this action.";
      try {
        const body = await res.json();
        if (typeof body?.detail === "string" && body.detail.trim()) {
          detail = body.detail;
        }
      } catch {
        // Ignore non-JSON error body
      }
      throw new ApiAuthError(403, detail);
    }

    if (!res.ok) {
      let detail = `API ${path} failed with HTTP ${res.status}`;
      try {
        const body = await res.json();
        if (typeof body?.detail === "string") {
          detail = body.detail;
        } else if (body?.detail?.message) {
          const errs = Array.isArray(body.detail.errors)
            ? body.detail.errors.map((e: { reason?: string }) => e.reason).filter(Boolean).join("; ")
            : "";
          detail = errs ? `${body.detail.message}: ${errs}` : body.detail.message;
        }
      } catch {
        // Ignore non-JSON error body
      }
      throw new Error(detail);
    }

    return (await res.json()) as T;
  }

  async listAccounts(signal?: AbortSignal): Promise<AccountRecord[]> {
    return this.request<AccountRecord[]>(
      "/api/accounts",
      { method: "GET", signal },
      () => ACCOUNTS
    );
  }

  async getAccount(
    id: string,
    asOfOrOpts?: string | { asOf?: string | null; systemAsOf?: string | null },
    signal?: AbortSignal
  ): Promise<AccountRecord> {
    const params = new URLSearchParams();
    if (typeof asOfOrOpts === "string") {
      params.set("as_of", asOfOrOpts);
    } else if (asOfOrOpts) {
      if (asOfOrOpts.asOf) params.set("as_of", asOfOrOpts.asOf);
      if (asOfOrOpts.systemAsOf) params.set("system_as_of", asOfOrOpts.systemAsOf);
    }
    const qs = params.toString() ? `?${params.toString()}` : "";
    return this.request<AccountRecord>(
      `/api/accounts/${encodeURIComponent(id)}${qs}`,
      { method: "GET", signal },
      () => ACCOUNTS.find((a) => a.id === id) ?? ACCOUNTS[0]
    );
  }

  async getGlobalGraph(
    opts: {
      asOf?: string | null;
      systemAsOf?: string | null;
      compareAsOf?: string | null;
      conglomerate?: string | null;
      territory?: string | null;
      entityKind?: "all" | "company" | "person";
      epistemic?: "OBSERVED_FACT" | "AI_INFERENCE";
      onlyConflicts?: boolean;
      onlyFires?: boolean;
    } = {},
    signal?: AbortSignal
  ): Promise<GlobalGraphResponse> {
    const params = new URLSearchParams();
    if (opts.asOf) params.set("as_of", opts.asOf);
    if (opts.systemAsOf) params.set("system_as_of", opts.systemAsOf);
    if (opts.compareAsOf) params.set("compare_as_of", opts.compareAsOf);
    if (opts.conglomerate) params.set("conglomerate", opts.conglomerate);
    if (opts.territory) params.set("territory", opts.territory);
    if (opts.entityKind) params.set("entity_kind", opts.entityKind);
    if (opts.epistemic) params.set("epistemic", opts.epistemic);
    if (opts.onlyConflicts) params.set("only_conflicts", "true");
    if (opts.onlyFires) params.set("only_fires", "true");
    const qs = params.toString() ? `?${params.toString()}` : "";
    return this.request<GlobalGraphResponse>(
      `/api/graph${qs}`,
      { method: "GET", signal },
      () => {
        const companyNodes: GraphNodeData[] = ACCOUNTS.flatMap((a) =>
          a.graphNodes.map((n) => {
            const prov = a.provenance[n.provenanceId];
            return {
              ...n,
              accountId: a.id,
              entityKind: "company" as const,
              commercialGroup: a.hierarchy.commercialGroup,
              confidence: n.confidence ?? prov?.confidence ?? 0.9,
              epistemic: n.epistemic ?? prov?.epistemic ?? "OBSERVED_FACT",
              hasConflict: Boolean(n.hasConflict || n.contested || prov?.conflictWith),
              connector: n.connector ?? prov?.connector ?? null,
              sourceLabel: n.sourceLabel ?? prov?.sourceLabel ?? null,
            };
          })
        );
        const personNodes: GraphNodeData[] = ACCOUNTS.flatMap((a) =>
          a.stakeholders.map((stk) => {
            const prov = a.provenance[stk.provenanceId];
            return {
              id: `person:${stk.id}`,
              label: stk.name,
              tier: "PERSON" as const,
              entityKind: "person" as const,
              hop: 1 as const,
              relationship: stk.isChampion ? "champion" : stk.isBlocker ? "blocker" : "stakeholder",
              accountId: a.id,
              role: stk.role,
              department: stk.department,
              email: stk.email,
              isChampion: stk.isChampion,
              isBlocker: stk.isBlocker,
              jobChanged: stk.jobChanged,
              staleOver90d: stk.staleOver90d,
              suppressed: stk.suppressed,
              contested: false,
              activeFire: Boolean(a.activeFire.hasFire && stk.isChampion),
              provenanceId: stk.provenanceId,
              territory: a.territory ?? null,
              commercialGroup: a.hierarchy.commercialGroup,
              confidence: prov?.confidence ?? (stk.staleOver90d ? 0.71 : 0.92),
              epistemic: prov?.epistemic ?? "OBSERVED_FACT",
              hasConflict: Boolean(prov?.conflictWith),
              connector: prov?.connector ?? null,
              sourceLabel: prov?.sourceLabel ?? null,
            };
          })
        );
        const allNodes = [...companyNodes, ...personNodes].filter((n) => {
          if (opts.entityKind && opts.entityKind !== "all" && n.entityKind !== opts.entityKind) return false;
          if (opts.conglomerate && n.commercialGroup !== opts.conglomerate) return false;
          if (opts.territory && n.territory && n.territory !== opts.territory) return false;
          if (opts.onlyConflicts && !n.hasConflict && !n.contested) return false;
          if (opts.onlyFires && !n.activeFire) return false;
          return true;
        });
        const keptIds = new Set(allNodes.map((n) => n.id));
        const companyEdges = ACCOUNTS.flatMap((a) =>
          a.graphEdges.map((e) => {
            const prov = e.provenanceId ? a.provenance[e.provenanceId] : undefined;
            return {
              ...e,
              confidence: e.confidence ?? prov?.confidence ?? 0.95,
            };
          })
        );
        const personEdges = ACCOUNTS.flatMap((a) => {
          const legal = a.graphNodes.find((n) => n.tier === "LEGAL_ENTITY" && n.hop === 0) ?? a.graphNodes[0];
          if (!legal) return [];
          return a.stakeholders.map((stk) => {
            const prov = a.provenance[stk.provenanceId];
            return {
              id: `e-stk-legal-${a.id}-${stk.id}`,
              source: `person:${stk.id}`,
              target: legal.id,
              label: stk.isChampion ? "champion_for" : stk.isBlocker ? "blocker_on" : "works_at",
              epistemic: prov?.epistemic ?? ("OBSERVED_FACT" as const),
              relationshipKind: "stakeholder",
              provenanceId: stk.provenanceId,
              confidence: prov?.confidence ?? (stk.staleOver90d ? 0.71 : 0.92),
            };
          });
        });
        const edges = [...companyEdges, ...personEdges].filter((e) => {
          if (!keptIds.has(e.source) || !keptIds.has(e.target)) return false;
          if (opts.epistemic && e.epistemic !== opts.epistemic) return false;
          return true;
        });
        return {
          nodes: allNodes,
          edges,
          milestones: ACCOUNTS.flatMap((a) =>
            a.timeline.map((t) => ({
              id: `${a.id}:${t.id}`,
              date: t.date,
              label: t.title,
              category: t.category,
              accountId: a.id,
            }))
          ),
          diffSummary: { added: 0, modified: 0, superseded: 0, disputed: 0, unchanged: allNodes.length },
          asOf: opts.asOf ?? null,
          systemAsOf: opts.systemAsOf ?? null,
          totalConglomerates: new Set(allNodes.map((n) => n.commercialGroup).filter(Boolean)).size,
          totalCompanyNodes: allNodes.filter((n) => n.entityKind === "company").length,
          totalPersonNodes: allNodes.filter((n) => n.entityKind === "person").length,
        };
      }
    );
  }

  async getEvidenceBundle(
    accountId: string,
    opts: { nodeId?: string; edgeId?: string; provenanceId?: string },
    signal?: AbortSignal
  ): Promise<EvidenceInspectorBundle> {
    const params = new URLSearchParams();
    if (opts.nodeId) params.set("node_id", opts.nodeId);
    if (opts.edgeId) params.set("edge_id", opts.edgeId);
    if (opts.provenanceId) params.set("provenance_id", opts.provenanceId);
    const qs = params.toString() ? `?${params.toString()}` : "";
    return this.request<EvidenceInspectorBundle>(
      `/api/accounts/${encodeURIComponent(accountId)}/evidence${qs}`,
      { method: "GET", signal },
      () => {
        const acc = ACCOUNTS.find((a) => a.id === accountId) ?? ACCOUNTS[0];
        const prov = opts.provenanceId ? acc.provenance[opts.provenanceId] : Object.values(acc.provenance)[0];
        return {
          accountId: acc.id,
          subjectKind: opts.edgeId ? "edge" : opts.nodeId ? "node" : "claim",
          subjectId: opts.edgeId ?? opts.nodeId ?? opts.provenanceId ?? acc.id,
          subjectLabel: prov?.sourceLabel ?? acc.name,
          directClaims: acc.claims.filter((c) => !prov || c.provenanceId === prov.id),
          inheritedClaims: [],
          sources: prov ? [prov] : [],
          conflicts: prov?.conflictWith ? [prov] : [],
          sourceDocument: null,
          reviews: [],
        };
      }
    );
  }

  async reviewEvidence(
    accountId: string,
    provenanceId: string,
    payload: { action: EvidenceReviewAction; winningSource?: string; note?: string },
    signal?: AbortSignal
  ): Promise<EvidenceReviewRecord> {
    return this.request<EvidenceReviewRecord>(
      `/api/accounts/${encodeURIComponent(accountId)}/evidence/${encodeURIComponent(provenanceId)}/review`,
      {
        method: "POST",
        body: JSON.stringify(payload),
        signal,
      },
      () => ({
        reviewId: `rev-${Date.now()}`,
        accountId,
        provenanceId,
        action: payload.action,
        winningSource: payload.winningSource ?? null,
        note: payload.note ?? null,
        actorId: "demo-user",
        createdAt: new Date().toISOString(),
      })
    );
  }

  async downloadOnboardingSample(kind: "bundle-json" | "flat-csv", signal?: AbortSignal): Promise<string> {
    const token = this.getToken ? await this.getToken() : null;
    const headers: Record<string, string> = token ? { Authorization: `Bearer ${token}` } : {};
    const res = await fetch(`${this.baseUrl}/api/onboarding/samples/${kind}`, {
      method: "GET",
      headers,
      signal,
    });
    if (!res.ok) {
      throw new Error(`Could not download sample (${res.status}).`);
    }
    return res.text();
  }

  async createAccount(
    payload: {
      name: string;
      pan?: string;
      gstin?: string;
      cin?: string;
      industry?: string;
      city?: string;
      owner?: string;
      arrInrLakhs?: number;
      email?: string;
      phone?: string;
      contactName?: string;
      contactRole?: string;
      paymentTerms?: string;
    },
    signal?: AbortSignal
  ): Promise<CustomerIngestionSummary> {
    return this.request<CustomerIngestionSummary>("/api/accounts", {
      method: "POST",
      body: JSON.stringify(payload),
      signal,
    });
  }

  async listSignals(signal?: AbortSignal): Promise<SignalItem[]> {
    return this.request<SignalItem[]>(
      "/api/signals",
      { method: "GET", signal },
      () => SIGNALS
    );
  }

  async listMatches(signal?: AbortSignal): Promise<PossibleMatchCase[]> {
    return this.request<PossibleMatchCase[]>(
      "/api/stewardship/matches",
      { method: "GET", signal },
      () => POSSIBLE_MATCHES
    );
  }

  async listFlags(signal?: AbortSignal): Promise<FlaggedIssue[]> {
    return this.request<FlaggedIssue[]>(
      "/api/stewardship/flags",
      { method: "GET", signal },
      () => INITIAL_FLAGS
    );
  }

  async getStewardshipHealth(signal?: AbortSignal): Promise<DataHealthGauge[]> {
    return this.request<DataHealthGauge[]>(
      "/api/stewardship/health",
      { method: "GET", signal },
      () => DATA_HEALTH_GAUGES
    );
  }

  async listAuditEvents(signal?: AbortSignal): Promise<AuditEvent[]> {
    return this.request<AuditEvent[]>(
      "/api/stewardship/audit",
      { method: "GET", signal },
      () => []
    );
  }

  async createFlag(
    flag: Omit<FlaggedIssue, "id" | "reportedAt" | "status">,
    signal?: AbortSignal
  ): Promise<FlaggedIssue> {
    return this.request<FlaggedIssue>(
      "/api/stewardship/flags",
      {
        method: "POST",
        body: JSON.stringify(flag),
        signal,
      },
      () => ({
        ...flag,
        id: `flag-${Date.now()}`,
        reportedAt: new Date().toISOString().slice(0, 10),
        status: "open",
      })
    );
  }

  async resolveFlag(id: string, signal?: AbortSignal): Promise<{ id: string; status: "resolved" }> {
    return this.request<{ id: string; status: "resolved" }>(
      `/api/stewardship/flags/${encodeURIComponent(id)}/resolve`,
      { method: "POST", signal },
      () => ({ id, status: "resolved" })
    );
  }

  async adjudicateMatch(
    id: string,
    decision: "merged" | "split",
    signal?: AbortSignal
  ): Promise<{ id: string; status: "merged" | "split" }> {
    return this.request<{ id: string; status: "merged" | "split" }>(
      `/api/stewardship/matches/${encodeURIComponent(id)}/adjudicate`,
      {
        method: "POST",
        body: JSON.stringify({ decision }),
        signal,
      },
      () => ({ id, status: decision })
    );
  }

  async rollbackMatch(
    id: string,
    signal?: AbortSignal
  ): Promise<{ id: string; status: "pending" }> {
    return this.request<{ id: string; status: "pending" }>(
      `/api/stewardship/matches/${encodeURIComponent(id)}/rollback`,
      { method: "POST", signal },
      () => ({ id, status: "pending" })
    );
  }

  async approveDraft(id: string, signal?: AbortSignal): Promise<{ id: string; approved: true }> {
    return this.request<{ id: string; approved: true }>(
      `/api/drafts/${encodeURIComponent(id)}/approve`,
      { method: "POST", signal },
      () => ({ id, approved: true })
    );
  }

  async previewOnboarding(
    req: { sources?: string[]; content?: string; format?: "csv" | "json" | "ndjson"; sourceSystem?: string },
    signal?: AbortSignal
  ): Promise<OnboardingPreviewResult> {
    return this.request<OnboardingPreviewResult>("/api/onboarding/preview", {
      method: "POST",
      body: JSON.stringify(req),
      signal,
    });
  }

  async ingestOnboarding(
    req: { content: string; format: "csv" | "json" | "ndjson"; sourceSystem: string },
    signal?: AbortSignal
  ): Promise<CustomerIngestionSummary> {
    return this.request<CustomerIngestionSummary>("/api/onboarding/ingest", {
      method: "POST",
      body: JSON.stringify(req),
      signal,
    });
  }

  async queryTerritory(
    req: { query: string; chips?: TerritoryChip[]; filters?: TerritoryStructuredFilters; hops: 1 | 2 },
    signal?: AbortSignal
  ): Promise<TerritoryQueryResult> {
    return this.request<TerritoryQueryResult>("/api/territory/query", {
      method: "POST",
      body: JSON.stringify(req),
      signal,
    });
  }

  async semanticSearch(
    query: string,
    limit = 10,
    signal?: AbortSignal
  ): Promise<SemanticSearchResponse> {
    return this.request<SemanticSearchResponse>(
      "/api/accounts/semantic-search",
      {
        method: "POST",
        body: JSON.stringify({ query, limit }),
        signal,
      },
      () => ({ query, hits: [] })
    );
  }

  async listComplianceNotices(signal?: AbortSignal): Promise<ComplianceNotice[]> {
    return this.request<ComplianceNotice[]>(
      "/api/compliance/notices",
      { method: "GET", signal },
      () => []
    );
  }

  async registerComplianceNotice(
    payload: {
      version: string;
      languageCode: string;
      noticeText: string;
      section3cIiExempt: boolean;
    },
    signal?: AbortSignal
  ): Promise<ComplianceNotice> {
    return this.request<ComplianceNotice>("/api/compliance/notices", {
      method: "POST",
      body: JSON.stringify(payload),
      signal,
    });
  }

  async listGrievances(overdueOnly = false, signal?: AbortSignal): Promise<GrievanceTicket[]> {
    const qs = overdueOnly ? "?overdueOnly=true" : "";
    return this.request<GrievanceTicket[]>(
      `/api/compliance/grievances${qs}`,
      { method: "GET", signal },
      () => []
    );
  }

  async submitGrievance(
    payload: {
      principalIdentifier: string;
      identifierType: ComplianceIdentifierType;
      requestType: GrievanceTicket["requestType"];
    },
    signal?: AbortSignal
  ): Promise<GrievanceTicket> {
    return this.request<GrievanceTicket>("/api/compliance/grievances", {
      method: "POST",
      body: JSON.stringify(payload),
      signal,
    });
  }

  async resolveGrievance(grievanceId: string, signal?: AbortSignal): Promise<GrievanceTicket> {
    return this.request<GrievanceTicket>(
      `/api/compliance/grievances/${encodeURIComponent(grievanceId)}/resolve`,
      { method: "POST", signal }
    );
  }

  async listErasureJobs(signal?: AbortSignal): Promise<ErasureJob[]> {
    return this.request<ErasureJob[]>(
      "/api/compliance/erasure",
      { method: "GET", signal },
      () => []
    );
  }

  async scheduleErasure(
    payload: {
      principalIdentifier: string;
      identifierType: ComplianceIdentifierType;
      noticeSentAt?: string;
    },
    signal?: AbortSignal
  ): Promise<ErasureJob> {
    return this.request<ErasureJob>("/api/compliance/erasure", {
      method: "POST",
      body: JSON.stringify(payload),
      signal,
    });
  }

  async executeErasure(
    jobId: string,
    principalIdentifier: string,
    signal?: AbortSignal
  ): Promise<ErasureJob> {
    return this.request<ErasureJob>(
      `/api/compliance/erasure/${encodeURIComponent(jobId)}/execute`,
      {
        method: "POST",
        body: JSON.stringify({ principalIdentifier }),
        signal,
      }
    );
  }

  async listSuppressions(signal?: AbortSignal): Promise<SuppressionEntry[]> {
    return this.request<SuppressionEntry[]>(
      "/api/compliance/suppressions",
      { method: "GET", signal },
      () => []
    );
  }

  async createSuppression(
    payload: {
      identifier: string;
      identifierType: ComplianceIdentifierType;
      channel: SuppressionChannel;
      source: string;
    },
    signal?: AbortSignal
  ): Promise<SuppressionEntry> {
    return this.request<SuppressionEntry>("/api/compliance/suppressions", {
      method: "POST",
      body: JSON.stringify(payload),
      signal,
    });
  }

  async listConnectors(signal?: AbortSignal): Promise<ConnectorStatus[]> {
    return this.request<ConnectorStatus[]>(
      "/api/compliance/connectors",
      { method: "GET", signal },
      () => []
    );
  }

  async getWhitespaceMatrix(signal?: AbortSignal): Promise<WhitespaceMatrixResponse> {
    return this.request<WhitespaceMatrixResponse>(
      "/api/accounts/whitespace",
      { method: "GET", signal },
      () => {
        const categories = ["commercial", "technical", "statutory", "signal"];
        const depts = ["Engineering", "Procurement", "Finance", "Operations"];
        const rows = ACCOUNTS.map((a) => {
          const activeSet = new Set(a.claims.map((c) => c.category));
          const missingCategories = categories.filter((c) => !activeSet.has(c as never));
          const presentSet = new Set(
            a.stakeholders.filter((s) => !s.suppressed).map((s) => s.department.trim())
          );
          const presentLower = new Set([...presentSet].map((d) => d.toLowerCase()));
          const missingBuyingCommittee = depts.filter((d) => !presentLower.has(d.toLowerCase()));
          const siblingUnits = a.graphNodes.filter(
            (n) => n.tier === "TAX_UNIT" || n.tier === "SITE_OR_LAB"
          ).length;
          const peers = ACCOUNTS.filter(
            (p) => p.hierarchy.commercialGroup === a.hierarchy.commercialGroup && p.id !== a.id
          ).map((p) => p.id);
          const score = Math.min(
            1,
            Number(
              (
                0.45 * (missingCategories.length / categories.length) +
                0.4 * (missingBuyingCommittee.length / depts.length) +
                (siblingUnits > 1 || peers.length > 0 ? 0.15 : 0)
              ).toFixed(2)
            )
          );
          return {
            accountId: a.id,
            accountName: a.name,
            commercialGroup: a.hierarchy.commercialGroup,
            region: a.region,
            owner: a.owner,
            arrInrLakhs: a.arrInrLakhs,
            activeCategories: [...activeSet].sort(),
            missingCategories,
            presentDepartments: [...presentSet].sort(),
            missingBuyingCommittee,
            siblingUnits,
            peerGroupOpportunities: peers.sort(),
            whitespaceScore: score,
            blockedByFire: a.activeFire.hasFire,
            contested: a.contestedCluster.isContested,
            recommendedPlay: a.activeFire.hasFire
              ? `Hold outreach until active operational fire resolves (${a.activeFire.ticketId ?? "open P1"}).`
              : missingBuyingCommittee.length > 0
                ? `Expand buying committee: engage ${missingBuyingCommittee[0]} stakeholder.`
                : "Maintain account health and monitor next-need triggers.",
            epistemic: "OBSERVED_FACT" as const,
          };
        });
        return {
          totalAccounts: rows.length,
          totalArrInrLakhs: Number(ACCOUNTS.reduce((s, a) => s + a.arrInrLakhs, 0).toFixed(2)),
          blockedByFireCount: rows.filter((r) => r.blockedByFire).length,
          contestedCount: rows.filter((r) => r.contested).length,
          highOpportunityCount: rows.filter((r) => r.whitespaceScore >= 0.5 && !r.blockedByFire).length,
          rows,
        };
      }
    );
  }

  async getSignalAnalytics(signal?: AbortSignal): Promise<SignalAnalyticsResponse> {
    return this.request<SignalAnalyticsResponse>(
      "/api/signals/analytics",
      { method: "GET", signal },
      () => {
        const total = SIGNALS.length;
        const actionable = SIGNALS.filter((s) => s.actionable).length;
        const rate = total > 0 ? Number((actionable / total).toFixed(4)) : 0;
        const bySeverityTier: Record<string, number> = {};
        const byBucket: Record<string, number> = {};
        for (const sig of SIGNALS) {
          bySeverityTier[sig.severityTier ?? "daily_digest"] =
            (bySeverityTier[sig.severityTier ?? "daily_digest"] ?? 0) + 1;
          byBucket[sig.bucket] = (byBucket[sig.bucket] ?? 0) + 1;
        }
        return {
          totalSignals: total,
          actionableCount: actionable,
          actionabilityRate: rate,
          targetActionabilityRate: 0.3,
          meetsActionabilityTarget: rate >= 0.3,
          suppressedByFireCount: SIGNALS.filter((s) => s.suppressedByFire).length,
          suppressedByDpdpCount: SIGNALS.filter((s) => s.suppressedByDpdp).length,
          approvedOutreachCount: 0,
          signalToMeetingRate: 0,
          bySeverityTier,
          byBucket,
        };
      }
    );
  }

  async listWriteBackPlans(signal?: AbortSignal): Promise<WriteBackPlan[]> {
    return this.request<WriteBackPlan[]>(
      "/api/stewardship/writebacks",
      { method: "GET", signal },
      () => []
    );
  }

  async previewWriteBack(
    payload: { accountId: string; targetSystem: WriteBackTarget; diffs: WriteBackFieldDiff[] },
    signal?: AbortSignal
  ): Promise<WriteBackPlan> {
    return this.request<WriteBackPlan>("/api/stewardship/writebacks/preview", {
      method: "POST",
      body: JSON.stringify(payload),
      signal,
    });
  }

  async approveWriteBack(
    planId: string,
    expectedSha256: string,
    signal?: AbortSignal
  ): Promise<WriteBackPlan> {
    return this.request<WriteBackPlan>(`/api/stewardship/writebacks/${planId}/approve`, {
      method: "POST",
      body: JSON.stringify({ expectedSha256 }),
      signal,
    });
  }

  async executeWriteBack(
    planId: string,
    mode: "replay" | "live" = "replay",
    signal?: AbortSignal
  ): Promise<WriteBackPlan> {
    return this.request<WriteBackPlan>(`/api/stewardship/writebacks/${planId}/execute`, {
      method: "POST",
      body: JSON.stringify({ mode }),
      signal,
    });
  }

  async getHardwareDesignIn(accountId: string, signal?: AbortSignal): Promise<HardwareDesignInReport> {
    return this.request<HardwareDesignInReport>(
      `/api/accounts/${accountId}/hardware-design-in`,
      { method: "GET", signal },
      () => ({
        accountId,
        currentStage: "none",
        detectedStages: [],
        nextStage: "datasheet_sample",
        obsolescenceAlerts: [],
        upsellPausedByFire: ACCOUNTS.find((a) => a.id === accountId)?.activeFire.hasFire ?? false,
        recommendedAction: "Insufficient Evidence: connect live API for full BOM/lifecycle analysis.",
        epistemic: "OBSERVED_FACT",
      })
    );
  }

  async checkHardwareBom(
    accountId: string,
    parts: Array<{ partNumber: string; quantity: number }>,
    signal?: AbortSignal
  ): Promise<HardwareDesignInReport> {
    return this.request<HardwareDesignInReport>(
      `/api/accounts/${accountId}/hardware-design-in/bom-check`,
      {
        method: "POST",
        body: JSON.stringify({ parts }),
        signal,
      }
    );
  }

  async listBriefSnapshots(accountId: string, signal?: AbortSignal): Promise<BriefSnapshot[]> {
    return this.request<BriefSnapshot[]>(
      `/api/accounts/${accountId}/snapshots`,
      { method: "GET", signal },
      () => []
    );
  }

  async createBriefSnapshot(
    accountId: string,
    payload: { summary: string; ttlHours?: number },
    signal?: AbortSignal
  ): Promise<BriefSnapshot> {
    return this.request<BriefSnapshot>(`/api/accounts/${accountId}/snapshots`, {
      method: "POST",
      body: JSON.stringify(payload),
      signal,
    });
  }

  async listAccountNotes(accountId: string, signal?: AbortSignal): Promise<AccountNote[]> {
    return this.request<AccountNote[]>(
      `/api/accounts/${accountId}/notes`,
      { method: "GET", signal },
      () => []
    );
  }

  async createAccountNote(
    accountId: string,
    body: string,
    signal?: AbortSignal
  ): Promise<AccountNote> {
    return this.request<AccountNote>(`/api/accounts/${accountId}/notes`, {
      method: "POST",
      body: JSON.stringify({ body }),
      signal,
    });
  }

  async getWarmIntros(accountId: string, signal?: AbortSignal): Promise<WarmIntroResponse> {
    return this.request<WarmIntroResponse>(
      `/api/accounts/${accountId}/warm-intros`,
      { method: "GET", signal },
      () => ({
        accountId,
        paths: [],
        excludedSuppressedCount: 0,
        excludedMinorCount: 0,
        complianceNote: "Authorized tenant records only; zero unauthorized scraping.",
      })
    );
  }

  async getReadinessCoach(accountId: string, signal?: AbortSignal): Promise<ReadinessCoachResponse> {
    return this.request<ReadinessCoachResponse>(
      `/api/accounts/${accountId}/readiness-coach`,
      { method: "GET", signal },
      () => ({
        accountId,
        status: "insufficient_evidence",
        objections: [],
        epistemic: "AI_INFERENCE",
        disclosure: "AI-generated draft rehearsal suggestions (EU AI Act Art. 50 disclosure).",
      })
    );
  }

  async simulateTerritory(
    payload: {
      reassignments: Record<string, string>;
      excludeIndustries?: string[];
      repAccountCeiling: number;
      repQuotaInrLakhs?: number | null;
    },
    signal?: AbortSignal
  ): Promise<TerritorySimulationResponse> {
    return this.request<TerritorySimulationResponse>("/api/territory/simulate", {
      method: "POST",
      body: JSON.stringify(payload),
      signal,
    });
  }

  async listDecisionLogs(signal?: AbortSignal): Promise<DecisionLogEntry[]> {
    return this.request<DecisionLogEntry[]>(
      "/api/signals/decisions",
      { method: "GET", signal },
      () => []
    );
  }

  async recordDecisionLog(
    payload: { accountId: string; outcome: DecisionOutcome; signalBucket?: string; note?: string },
    signal?: AbortSignal
  ): Promise<DecisionLogEntry> {
    return this.request<DecisionLogEntry>("/api/signals/decisions", {
      method: "POST",
      body: JSON.stringify(payload),
      signal,
    });
  }

  async getSignalCalibration(signal?: AbortSignal): Promise<SignalCalibrationResponse> {
    return this.request<SignalCalibrationResponse>(
      "/api/signals/calibration",
      { method: "GET", signal },
      () => ({
        totalDecisions: 0,
        buckets: [],
        disclosure: "Aggregate signal-bucket calibration only; never individual scoring.",
      })
    );
  }

  async submitFieldCapture(
    payload: { captureId: string; body: string; location?: string },
    signal?: AbortSignal
  ): Promise<FieldCaptureResult> {
    return this.request<FieldCaptureResult>("/api/onboarding/field-capture", {
      method: "POST",
      body: JSON.stringify(payload),
      signal,
    });
  }

  async lookupAccounts(q: string, signal?: AbortSignal): Promise<AccountLookupHit[]> {
    const qs = q.trim() ? `?q=${encodeURIComponent(q.trim())}` : "";
    return this.request<AccountLookupHit[]>(
      `/api/accounts/lookup${qs}`,
      { method: "GET", signal },
      () => {
        const needle = q.trim().toLowerCase();
        return ACCOUNTS.filter(
          (a) =>
            !needle ||
            a.name.toLowerCase().includes(needle) ||
            a.hierarchy.gstin.toLowerCase().includes(needle) ||
            a.hierarchy.pan.toLowerCase().includes(needle) ||
            a.region.toLowerCase().includes(needle)
        ).map((a) => ({
          accountId: a.id,
          accountName: a.name,
          matchedBy: a.hierarchy.gstin.toLowerCase().includes(needle) && needle.length >= 6 ? "gstin" : "name",
          matchedValue: a.name,
          score: 0.9,
          region: a.region,
          gstin: a.hierarchy.gstin,
          activeFire: a.activeFire.hasFire,
          orderCount: a.orders?.length ?? 0,
          totalOrderValueInr: (a.orders ?? []).reduce((s, o) => s + o.totalValueInr, 0),
          buyingStage: a.buyingStage ?? null,
        }));
      }
    );
  }

  async getAccountBrief(
    accountId: string,
    opts?: { asOf?: string | null; systemAsOf?: string | null; maxHops?: 1 | 2 },
    signal?: AbortSignal
  ): Promise<AccountBriefPayload> {
    const params = new URLSearchParams();
    if (opts?.asOf) params.set("as_of", opts.asOf);
    if (opts?.systemAsOf) params.set("system_as_of", opts.systemAsOf);
    if (opts?.maxHops) params.set("max_hops", String(opts.maxHops));
    const qs = params.toString() ? `?${params.toString()}` : "";
    return this.request<AccountBriefPayload>(
      `/api/accounts/${encodeURIComponent(accountId)}/brief${qs}`,
      { method: "GET", signal }
    );
  }

  async discoverPublicLeads(
    opts?: { topK?: number; industry?: string; pinPrefix?: string; minSimilarity?: number },
    signal?: AbortSignal
  ): Promise<PublicLeadDiscoveryResult> {
    const params = new URLSearchParams();
    if (opts?.topK) params.set("top_k", String(opts.topK));
    if (opts?.industry) params.set("industry", opts.industry);
    if (opts?.pinPrefix) params.set("pin_prefix", opts.pinPrefix);
    if (opts?.minSimilarity !== undefined) params.set("min_similarity", String(opts.minSimilarity));
    const qs = params.toString() ? `?${params.toString()}` : "";
    return this.request<PublicLeadDiscoveryResult>(
      `/api/leads/discover${qs}`,
      { method: "GET", signal },
      () => ({ leads: [], totalProspectsEvaluated: 0, excludedExistingOrOrdered: 0 })
    );
  }

  async getAccountNextNeeds(accountId: string, signal?: AbortSignal): Promise<AccountNeedInference> {
    return this.request<AccountNeedInference>(
      `/api/accounts/${encodeURIComponent(accountId)}/next-needs`,
      { method: "GET", signal }
    );
  }

  async listInferredSignals(signal?: AbortSignal): Promise<AccountNeedInference[]> {
    return this.request<AccountNeedInference[]>(
      "/api/signals/inferred",
      { method: "GET", signal },
      () => []
    );
  }

  async lookupPersonalData(
    payload: { identifier: string; identifierType: ComplianceIdentifierType },
    signal?: AbortSignal
  ): Promise<DsrLookupResult> {
    return this.request<DsrLookupResult>("/api/compliance/dsr/lookup", {
      method: "POST",
      body: JSON.stringify(payload),
      signal,
    });
  }

  async listEntityTypes(signal?: AbortSignal): Promise<EntityTypeDefinition[]> {
    return this.request<EntityTypeDefinition[]>(
      "/api/graph/schema/types",
      { method: "GET", signal },
      () => []
    );
  }

  async registerEntityType(
    payload: {
      typeKey: string;
      displayName: string;
      description: string;
      fieldsSchema: Record<string, "string" | "number" | "boolean" | "date" | "string_list">;
      classification?: "business" | "personal";
    },
    signal?: AbortSignal
  ): Promise<EntityTypeDefinition> {
    return this.request<EntityTypeDefinition>("/api/graph/schema/types", {
      method: "POST",
      body: JSON.stringify(payload),
      signal,
    });
  }

  async createCustomEntity(
    payload: {
      typeKey: string;
      accountId?: string | null;
      label: string;
      attributes: Record<string, unknown>;
      validFrom?: string;
    },
    signal?: AbortSignal
  ): Promise<CustomEntityRecord> {
    return this.request<CustomEntityRecord>("/api/graph/entities", {
      method: "POST",
      body: JSON.stringify(payload),
      signal,
    });
  }

  async ingestEvent(
    events: Array<{
      eventKind: "order" | "web_session" | "device" | "external_signal" | "custom_entity";
      accountId?: string | null;
      payload: Record<string, unknown>;
    }>,
    signal?: AbortSignal
  ): Promise<{ accepted: number; ingested: Array<Record<string, unknown>> }> {
    return this.request<{ accepted: number; ingested: Array<Record<string, unknown>> }>(
      "/api/onboarding/events",
      {
        method: "POST",
        body: JSON.stringify({ events }),
        signal,
      }
    );
  }

  async getSourceHealth(signal?: AbortSignal): Promise<SourceHealthEntry[]> {
    return this.request<SourceHealthEntry[]>(
      "/api/compliance/source-health",
      { method: "GET", signal },
      () => []
    );
  }

  async setSourceHealth(
    sourceSystem: string,
    payload: { status: SourceHealthStatus; penalty?: number; errorDetail?: string | null },
    signal?: AbortSignal
  ): Promise<SourceHealthEntry> {
    return this.request<SourceHealthEntry>(
      `/api/compliance/source-health/${encodeURIComponent(sourceSystem)}`,
      {
        method: "PUT",
        body: JSON.stringify(payload),
        signal,
      }
    );
  }

  async downloadSyntheticBundle(signal?: AbortSignal): Promise<string> {
    const token = this.getToken ? await this.getToken() : null;
    const headers: Record<string, string> = token ? { Authorization: `Bearer ${token}` } : {};
    const res = await fetch(`${this.baseUrl}/api/onboarding/samples/synthetic-bundle`, {
      method: "GET",
      headers,
      signal,
    });
    if (!res.ok) {
      throw new Error(`Could not download synthetic bundle (${res.status}).`);
    }
    return res.text();
  }
}

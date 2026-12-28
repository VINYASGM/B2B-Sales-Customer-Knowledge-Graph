import {
  ACCOUNTS,
  DATA_HEALTH_GAUGES,
  INITIAL_FLAGS,
  POSSIBLE_MATCHES,
  SIGNALS,
} from "../../data/fixtures";
import type {
  AccountRecord,
  AuditEvent,
  ComplianceIdentifierType,
  ComplianceNotice,
  ConnectorStatus,
  CustomerIngestionSummary,
  DataHealthGauge,
  ErasureJob,
  FlaggedIssue,
  GrievanceTicket,
  OnboardingPreviewResult,
  PossibleMatchCase,
  SemanticSearchResponse,
  SignalItem,
  SuppressionChannel,
  SuppressionEntry,
  TerritoryChip,
  TerritoryQueryResult,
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

  async getAccount(id: string, asOf?: string, signal?: AbortSignal): Promise<AccountRecord> {
    const qs = asOf ? `?as_of=${encodeURIComponent(asOf)}` : "";
    return this.request<AccountRecord>(
      `/api/accounts/${encodeURIComponent(id)}${qs}`,
      { method: "GET", signal }
    );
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
    req: { query: string; chips?: TerritoryChip[]; hops: 1 | 2 },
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
}

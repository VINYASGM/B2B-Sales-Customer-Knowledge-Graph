import {
  ACCOUNTS,
  INITIAL_FLAGS,
  POSSIBLE_MATCHES,
  SIGNALS,
} from "../../data/fixtures";
import type {
  AccountRecord,
  FlaggedIssue,
  PossibleMatchCase,
  SignalItem,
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
  onUnauthorized?: (status: 401 | 403) => void | Promise<void>;
}

export class CkgApiClient {
  private readonly baseUrl: string;
  private readonly useDemoFixtures: boolean;
  private readonly onUnauthorized?: (status: 401 | 403) => void | Promise<void>;

  constructor(options: ApiClientOptions = {}) {
    this.baseUrl = options.baseUrl ?? "";
    this.useDemoFixtures =
      options.useDemoFixtures ??
      process.env.NEXT_PUBLIC_DEMO_FIXTURES !== "false";
    this.onUnauthorized = options.onUnauthorized;
  }

  private async request<T>(
    path: string,
    init: RequestInit = {},
    fallback?: () => T
  ): Promise<T> {
    if (this.useDemoFixtures && fallback) {
      return fallback();
    }

    try {
      const res = await fetch(`${this.baseUrl}${path}`, {
        ...init,
        headers: {
          "Content-Type": "application/json",
          ...(init.headers ?? {}),
        },
      });

      if (res.status === 401 || res.status === 403) {
        if (this.onUnauthorized) {
          await this.onUnauthorized(res.status);
        }
        throw new ApiAuthError(res.status);
      }

      if (!res.ok) {
        throw new Error(`API ${path} failed with HTTP ${res.status}`);
      }

      return (await res.json()) as T;
    } catch (err) {
      if (err instanceof ApiAuthError) {
        throw err;
      }
      if (fallback) {
        return fallback();
      }
      throw err;
    }
  }

  async listAccounts(signal?: AbortSignal): Promise<AccountRecord[]> {
    return this.request<AccountRecord[]>(
      "/api/accounts",
      { method: "GET", signal },
      () => ACCOUNTS
    );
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

  async approveDraft(id: string, signal?: AbortSignal): Promise<{ id: string; approved: true }> {
    return this.request<{ id: string; approved: true }>(
      `/api/drafts/${encodeURIComponent(id)}/approve`,
      { method: "POST", signal },
      () => ({ id, approved: true })
    );
  }
}

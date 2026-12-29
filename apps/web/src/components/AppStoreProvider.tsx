"use client";

import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import {
  QueryClient,
  QueryClientProvider,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";
import { CkgApiClient } from "@/lib/api/client";
import {
  buildAuthorizationUrl,
  buildTenantUserKey,
  completeAuthCallback,
  createSingleFlightCallbackRunner,
  createSingleFlightTokenGetter,
  discoverOidcEndpoints,
  getOidcConfig,
  isDevStubAuthEnabled,
  isSessionExpired,
  refreshOidcSession,
  sessionFromToken,
  type OidcCallbackParams,
  type OidcPrincipal,
  type OidcSession,
} from "@/lib/auth/oidc";
import {
  cacheAccountBrief,
  enqueueOfflineFlag,
  purgeAllOfflineData,
  purgeTenantUserCache,
} from "@/lib/offline/db";
import type {
  AccountRecord,
  AuditEvent,
  DataHealthGauge,
  FlaggedIssue,
  PossibleMatchCase,
  SignalItem,
} from "@/types/domain";

interface AppStoreContextValue {
  api: CkgApiClient;
  authStatus: "loading" | "authenticated" | "unauthenticated";
  principal: OidcPrincipal | null;
  authError: string | null;
  isDemoMode: boolean;
  login: () => Promise<void>;
  loginWithDevStub: () => Promise<void>;
  loginWithToken: (token: string) => void;
  handleOidcCallback: (params: {
    code?: string | null;
    state?: string | null;
    error?: string | null;
    errorDescription?: string | null;
  }) => Promise<void>;
  accounts: AccountRecord[];
  signals: SignalItem[];
  matches: PossibleMatchCase[];
  flags: FlaggedIssue[];
  healthGauges: DataHealthGauge[];
  auditEvents: AuditEvent[];
  isLoading: boolean;
  apiError: string | null;
  approvedDraftIds: string[];
  dismissedSignalIds: string[];
  dismissedMatchIds: string[];
  dismissedFlagIds: string[];
  theme: "light" | "dark";
  toggleTheme: () => void;
  addFlag: (flag: Omit<FlaggedIssue, "id" | "reportedAt" | "status">) => void;
  resolveFlag: (id: string) => void;
  adjudicateMatch: (id: string, decision: "merged" | "split") => void;
  rollbackMatch: (id: string) => void;
  approveDraft: (id: string) => void;
  dismissSignal: (id: string) => void;
  clearApprovedSignals: (ids: string[]) => void;
  clearCompletedMatches: () => void;
  clearResolvedFlags: () => void;
  refreshAll: () => Promise<void>;
  logoutAndPurge: () => Promise<void>;
  searchOpen: boolean;
  setSearchOpen: (open: boolean) => void;
}

const AppStoreContext = createContext<AppStoreContextValue | null>(null);

function AppStoreInner({ children }: { children: React.ReactNode }) {
  const qc = useQueryClient();
  const isDemoMode = process.env.NEXT_PUBLIC_DEMO_FIXTURES === "true";
  const [session, setSession] = useState<OidcSession | null>(null);
  const sessionRef = useRef<OidcSession | null>(null);
  sessionRef.current = session;
  const sessionGenRef = useRef(0);
  const [authError, setAuthError] = useState<string | null>(null);
  const [approvedDraftIds, setApprovedDraftIds] = useState<string[]>([]);
  const [dismissedSignalIds, setDismissedSignalIds] = useState<string[]>([]);
  const [dismissedMatchIds, setDismissedMatchIds] = useState<string[]>([]);
  const [dismissedFlagIds, setDismissedFlagIds] = useState<string[]>([]);
  const [theme, setTheme] = useState<"light" | "dark">("light");
  const [searchOpen, setSearchOpen] = useState(false);

  const principal = session?.principal ?? null;
  const authStatus: "loading" | "authenticated" | "unauthenticated" = isDemoMode
    ? "authenticated"
    : session && !isSessionExpired(session, 0)
      ? "authenticated"
      : "unauthenticated";

  const tenantUserKey = useMemo(() => {
    const verified = buildTenantUserKey(principal);
    if (verified) return verified;
    return isDemoMode ? "demo-tenant:demo" : null;
  }, [principal, isDemoMode]);

  const prevTenantKeyRef = useRef<string | null>(null);
  useEffect(() => {
    const prev = prevTenantKeyRef.current;
    if (prev && prev !== tenantUserKey) {
      void purgeTenantUserCache(prev);
      qc.clear();
      setApprovedDraftIds([]);
      setDismissedSignalIds([]);
      setDismissedMatchIds([]);
      setDismissedFlagIds([]);
    }
    prevTenantKeyRef.current = tenantUserKey;
  }, [tenantUserKey, qc]);

  const clearSessionState = useCallback(() => {
    sessionGenRef.current += 1;
    sessionRef.current = null;
    setSession(null);
  }, []);

  const getToken = useMemo(
    () =>
      createSingleFlightTokenGetter({
        getSession: () => sessionRef.current,
        getGeneration: () => sessionGenRef.current,
        getConfig: getOidcConfig,
        refresh: async (cur, cfg) => {
          const endpoints = await discoverOidcEndpoints(cfg);
          return refreshOidcSession(cur, cfg, endpoints);
        },
        onSessionRefreshed: (renewed) => {
          sessionRef.current = renewed;
          setSession(renewed);
        },
        onSessionInvalidated: clearSessionState,
      }),
    [clearSessionState]
  );

  const api = useMemo(
    () =>
      new CkgApiClient({
        getToken,
        onUnauthorized: async (status) => {
          if (status !== 401) return;
          if (sessionRef.current !== null) {
            clearSessionState();
          }
          await purgeAllOfflineData();
          qc.clear();
          setApprovedDraftIds([]);
          setDismissedSignalIds([]);
          setDismissedMatchIds([]);
          setDismissedFlagIds([]);
        },
      }),
    [getToken, clearSessionState, qc]
  );

  const login = useCallback(async () => {
    setAuthError(null);
    const cfg = getOidcConfig();
    if (!cfg) {
      setAuthError(
        "Sign-in is not set up yet. Ask your admin to turn on work sign-in."
      );
      return;
    }
    try {
      const endpoints = await discoverOidcEndpoints(cfg);
      const { url } = await buildAuthorizationUrl(cfg, endpoints);
      window.location.assign(url);
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Could not start sign-in. Please try again.");
    }
  }, []);

  const loginWithDevStub = useCallback(async () => {
    setAuthError(null);
    if (!isDevStubAuthEnabled()) {
      setAuthError("Test sign-in is turned off.");
      return;
    }
    try {
      const res = await fetch("/api/auth/dev-token", { method: "POST" });
      if (!res.ok) {
        const msg = await res.text().catch(() => "");
        throw new Error(msg || `Test sign-in failed (${res.status}).`);
      }
      const data = (await res.json()) as { accessToken?: string };
      if (!data.accessToken) {
        throw new Error("Test sign-in did not send back a pass key.");
      }
      const next = sessionFromToken(data.accessToken.trim());
      sessionGenRef.current += 1;
      sessionRef.current = next;
      setSession(next);
      setAuthError(null);
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Test sign-in failed.");
    }
  }, []);

  const loginWithToken = useCallback((token: string) => {
    if (!isDevStubAuthEnabled()) {
      setAuthError("Manual key sign-in is turned off.");
      return;
    }
    try {
      const next = sessionFromToken(token.trim());
      sessionGenRef.current += 1;
      sessionRef.current = next;
      setSession(next);
      setAuthError(null);
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "That sign-in key is not valid.");
    }
  }, []);

  const runOidcCallback = useMemo(
    () =>
      createSingleFlightCallbackRunner(async (params: OidcCallbackParams) => {
        const cfg = getOidcConfig();
        if (!cfg) {
          throw new Error("Sign-in is not set up yet.");
        }
        const endpoints = await discoverOidcEndpoints(cfg);
        const nextSession = await completeAuthCallback(params, cfg, endpoints);
        sessionGenRef.current += 1;
        sessionRef.current = nextSession;
        setSession(nextSession);
        setAuthError(null);
        return nextSession;
      }),
    []
  );

  const handleOidcCallback = useCallback(
    async (params: OidcCallbackParams) => {
      await runOidcCallback(params);
    },
    [runOidcCallback]
  );

  // Register DPDP-safe static-shell Service Worker
  useEffect(() => {
    if (typeof window !== "undefined" && "serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => {
        // Non-blocking in unsupported/private browser contexts
      });
    }
  }, []);

  useEffect(() => {
    const root = document.documentElement;
    if (theme === "dark") {
      root.classList.add("dark");
      root.classList.remove("light");
    } else {
      root.classList.remove("dark");
      root.classList.add("light");
    }
  }, [theme]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setSearchOpen((prev) => !prev);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const queriesEnabled = isDemoMode || authStatus === "authenticated";

  const accountsQuery = useQuery({
    queryKey: ["accounts", tenantUserKey],
    queryFn: ({ signal }) => api.listAccounts(signal),
    enabled: queriesEnabled,
  });

  const accounts = accountsQuery.data ?? [];

  // Cache account briefs in Dexie with 15-min DPDP TTL scoped by verified tenant+user
  useEffect(() => {
    if (!tenantUserKey) return;
    accounts.forEach((acc) => {
      void cacheAccountBrief(tenantUserKey, acc);
    });
  }, [accounts, tenantUserKey]);

  const signalsQuery = useQuery({
    queryKey: ["signals", tenantUserKey],
    queryFn: ({ signal }) => api.listSignals(signal),
    enabled: queriesEnabled,
  });

  const matchesQuery = useQuery({
    queryKey: ["matches", tenantUserKey],
    queryFn: ({ signal }) => api.listMatches(signal),
    enabled: queriesEnabled,
  });

  const flagsQuery = useQuery({
    queryKey: ["flags", tenantUserKey],
    queryFn: ({ signal }) => api.listFlags(signal),
    enabled: queriesEnabled,
  });

  const healthQuery = useQuery({
    queryKey: ["stewardship-health", tenantUserKey],
    queryFn: ({ signal }) => api.getStewardshipHealth(signal),
    enabled: queriesEnabled,
  });

  const auditQuery = useQuery({
    queryKey: ["stewardship-audit", tenantUserKey],
    queryFn: ({ signal }) => api.listAuditEvents(signal),
    enabled: queriesEnabled,
  });

  const refreshAll = useCallback(async () => {
    await Promise.all([
      qc.invalidateQueries({ queryKey: ["accounts"] }),
      qc.invalidateQueries({ queryKey: ["signals"] }),
      qc.invalidateQueries({ queryKey: ["matches"] }),
      qc.invalidateQueries({ queryKey: ["flags"] }),
      qc.invalidateQueries({ queryKey: ["stewardship-health"] }),
      qc.invalidateQueries({ queryKey: ["stewardship-audit"] }),
    ]);
  }, [qc]);

  const addFlagMutation = useMutation({
    mutationFn: async (flag: Omit<FlaggedIssue, "id" | "reportedAt" | "status">) => {
      try {
        return await api.createFlag(flag);
      } catch (err) {
        if (tenantUserKey) {
          await enqueueOfflineFlag(tenantUserKey, flag);
        }
        throw err;
      }
    },
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["flags"] });
      void qc.invalidateQueries({ queryKey: ["stewardship-audit"] });
    },
  });

  const resolveFlagMutation = useMutation({
    mutationFn: (id: string) => api.resolveFlag(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["flags"] });
      void qc.invalidateQueries({ queryKey: ["stewardship-audit"] });
    },
  });

  const adjudicateMatchMutation = useMutation({
    mutationFn: ({ id, decision }: { id: string; decision: "merged" | "split" }) =>
      api.adjudicateMatch(id, decision),
    onSuccess: () => {
      void refreshAll();
    },
  });

  const rollbackMatchMutation = useMutation({
    mutationFn: (id: string) => api.rollbackMatch(id),
    onSuccess: () => {
      void refreshAll();
    },
  });

  const approveDraftMutation = useMutation({
    mutationFn: (id: string) => api.approveDraft(id),
    onSuccess: (_data, id) => {
      setApprovedDraftIds((prev) => (prev.includes(id) ? prev : [...prev, id]));
      void qc.invalidateQueries({ queryKey: ["stewardship-audit"] });
    },
  });

  const dismissSignal = useCallback((id: string) => {
    setDismissedSignalIds((prev) => (prev.includes(id) ? prev : [...prev, id]));
  }, []);

  const clearApprovedSignals = useCallback((ids: string[]) => {
    if (ids.length === 0) return;
    setDismissedSignalIds((prev) => {
      const next = new Set(prev);
      ids.forEach((id) => next.add(id));
      return Array.from(next);
    });
  }, []);

  const clearCompletedMatches = useCallback(() => {
    const completedIds = (matchesQuery.data ?? [])
      .filter((m) => m.status !== "pending")
      .map((m) => m.id);
    if (completedIds.length === 0) return;
    setDismissedMatchIds((prev) => {
      const next = new Set(prev);
      completedIds.forEach((id) => next.add(id));
      return Array.from(next);
    });
  }, [matchesQuery.data]);

  const clearResolvedFlags = useCallback(() => {
    const resolvedIds = (flagsQuery.data ?? [])
      .filter((f) => f.status !== "open")
      .map((f) => f.id);
    if (resolvedIds.length === 0) return;
    setDismissedFlagIds((prev) => {
      const next = new Set(prev);
      resolvedIds.forEach((id) => next.add(id));
      return Array.from(next);
    });
  }, [flagsQuery.data]);

  const toggleTheme = () => setTheme((t) => (t === "light" ? "dark" : "light"));

  const logoutAndPurge = async () => {
    const idToken = sessionRef.current?.idToken;
    clearSessionState();
    await purgeAllOfflineData();
    qc.clear();
    setApprovedDraftIds([]);
    setDismissedSignalIds([]);
    setDismissedMatchIds([]);
    setDismissedFlagIds([]);
    const cfg = getOidcConfig();
    if (cfg && typeof window !== "undefined") {
      try {
        const endpoints = await discoverOidcEndpoints(cfg);
        if (endpoints.endSessionEndpoint) {
          const params = new URLSearchParams({
            post_logout_redirect_uri: window.location.origin,
          });
          if (idToken) params.set("id_token_hint", idToken);
          window.location.assign(`${endpoints.endSessionEndpoint}?${params.toString()}`);
        }
      } catch {
        // Non-blocking if discovery unavailable during logout
      }
    }
  };

  const firstError =
    accountsQuery.error ||
    signalsQuery.error ||
    matchesQuery.error ||
    flagsQuery.error;

  return (
    <AppStoreContext.Provider
      value={{
        api,
        authStatus,
        principal,
        authError,
        isDemoMode,
        login,
        loginWithDevStub,
        loginWithToken,
        handleOidcCallback,
        accounts,
        signals: signalsQuery.data ?? [],
        matches: matchesQuery.data ?? [],
        flags: flagsQuery.data ?? [],
        healthGauges: healthQuery.data ?? [],
        auditEvents: auditQuery.data ?? [],
        isLoading:
          accountsQuery.isLoading ||
          signalsQuery.isLoading ||
          matchesQuery.isLoading ||
          flagsQuery.isLoading,
        apiError: firstError instanceof Error ? firstError.message : null,
        approvedDraftIds,
        dismissedSignalIds,
        dismissedMatchIds,
        dismissedFlagIds,
        theme,
        toggleTheme,
        addFlag: (flag) => addFlagMutation.mutate(flag),
        resolveFlag: (id) => resolveFlagMutation.mutate(id),
        adjudicateMatch: (id, decision) =>
          adjudicateMatchMutation.mutate({ id, decision }),
        rollbackMatch: (id) => rollbackMatchMutation.mutate(id),
        approveDraft: (id) => approveDraftMutation.mutate(id),
        dismissSignal,
        clearApprovedSignals,
        clearCompletedMatches,
        clearResolvedFlags,
        refreshAll,
        logoutAndPurge,
        searchOpen,
        setSearchOpen,
      }}
    >
      {children}
    </AppStoreContext.Provider>
  );
}

export function AppStoreProvider({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 30_000,
            retry: 1,
          },
        },
      })
  );

  return (
    <QueryClientProvider client={queryClient}>
      <AppStoreInner>{children}</AppStoreInner>
    </QueryClientProvider>
  );
}

export function useAppStore() {
  const ctx = useContext(AppStoreContext);
  if (!ctx) throw new Error("useAppStore must be used inside AppStoreProvider");
  return ctx;
}

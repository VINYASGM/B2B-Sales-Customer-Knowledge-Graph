"use client";

import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import {
  QueryClient,
  QueryClientProvider,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";
import { CkgApiClient } from "@/lib/api/client";
import {
  cacheAccountBrief,
  enqueueOfflineFlag,
  purgeAllOfflineData,
} from "@/lib/offline/db";
import type {
  AccountRecord,
  AuditEvent,
  DataHealthGauge,
  FlaggedIssue,
  PossibleMatchCase,
  SignalItem,
} from "@/types/domain";

const TENANT_USER_KEY = "demo-tenant:rohan.deshmukh";

interface AppStoreContextValue {
  api: CkgApiClient;
  accounts: AccountRecord[];
  signals: SignalItem[];
  matches: PossibleMatchCase[];
  flags: FlaggedIssue[];
  healthGauges: DataHealthGauge[];
  auditEvents: AuditEvent[];
  isLoading: boolean;
  apiError: string | null;
  approvedDraftIds: string[];
  theme: "light" | "dark";
  toggleTheme: () => void;
  addFlag: (flag: Omit<FlaggedIssue, "id" | "reportedAt" | "status">) => void;
  resolveFlag: (id: string) => void;
  adjudicateMatch: (id: string, decision: "merged" | "split") => void;
  rollbackMatch: (id: string) => void;
  approveDraft: (id: string) => void;
  refreshAll: () => Promise<void>;
  logoutAndPurge: () => Promise<void>;
  searchOpen: boolean;
  setSearchOpen: (open: boolean) => void;
}

const AppStoreContext = createContext<AppStoreContextValue | null>(null);

function AppStoreInner({ children }: { children: React.ReactNode }) {
  const qc = useQueryClient();
  const [approvedDraftIds, setApprovedDraftIds] = useState<string[]>([]);
  const [theme, setTheme] = useState<"light" | "dark">("light");
  const [searchOpen, setSearchOpen] = useState(false);

  const api = useMemo(
    () =>
      new CkgApiClient({
        onUnauthorized: async () => {
          await purgeAllOfflineData();
          qc.clear();
          setApprovedDraftIds([]);
        },
      }),
    [qc]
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
    } else {
      root.classList.remove("dark");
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

  const accountsQuery = useQuery({
    queryKey: ["accounts"],
    queryFn: ({ signal }) => api.listAccounts(signal),
  });

  const accounts = accountsQuery.data ?? [];

  // Cache account briefs in Dexie with 15-min DPDP TTL
  useEffect(() => {
    accounts.forEach((acc) => {
      void cacheAccountBrief(TENANT_USER_KEY, acc);
    });
  }, [accounts]);

  const signalsQuery = useQuery({
    queryKey: ["signals"],
    queryFn: ({ signal }) => api.listSignals(signal),
  });

  const matchesQuery = useQuery({
    queryKey: ["matches"],
    queryFn: ({ signal }) => api.listMatches(signal),
  });

  const flagsQuery = useQuery({
    queryKey: ["flags"],
    queryFn: ({ signal }) => api.listFlags(signal),
  });

  const healthQuery = useQuery({
    queryKey: ["stewardship-health"],
    queryFn: ({ signal }) => api.getStewardshipHealth(signal),
  });

  const auditQuery = useQuery({
    queryKey: ["stewardship-audit"],
    queryFn: ({ signal }) => api.listAuditEvents(signal),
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
        await enqueueOfflineFlag(TENANT_USER_KEY, flag);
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

  const toggleTheme = () => setTheme((t) => (t === "light" ? "dark" : "light"));

  const logoutAndPurge = async () => {
    await purgeAllOfflineData();
    qc.clear();
    setApprovedDraftIds([]);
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
        theme,
        toggleTheme,
        addFlag: (flag) => addFlagMutation.mutate(flag),
        resolveFlag: (id) => resolveFlagMutation.mutate(id),
        adjudicateMatch: (id, decision) =>
          adjudicateMatchMutation.mutate({ id, decision }),
        rollbackMatch: (id) => rollbackMatchMutation.mutate(id),
        approveDraft: (id) => approveDraftMutation.mutate(id),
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

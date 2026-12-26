"use client";

import React, { createContext, useContext, useEffect, useMemo, useState } from "react";
import {
  QueryClient,
  QueryClientProvider,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";
import {
  ACCOUNTS,
  INITIAL_FLAGS,
  POSSIBLE_MATCHES,
  SIGNALS,
} from "@/data/fixtures";
import { CkgApiClient } from "@/lib/api/client";
import {
  cacheAccountBrief,
  enqueueOfflineFlag,
  purgeAllOfflineData,
} from "@/lib/offline/db";
import type {
  AccountRecord,
  FlaggedIssue,
  PossibleMatchCase,
  SignalItem,
} from "@/types/domain";

const TENANT_USER_KEY = "demo-tenant:rohan.deshmukh";

interface AppStoreContextValue {
  accounts: AccountRecord[];
  signals: SignalItem[];
  matches: PossibleMatchCase[];
  flags: FlaggedIssue[];
  approvedDraftIds: string[];
  theme: "light" | "dark";
  toggleTheme: () => void;
  addFlag: (flag: Omit<FlaggedIssue, "id" | "reportedAt" | "status">) => void;
  resolveFlag: (id: string) => void;
  adjudicateMatch: (id: string, decision: "merged" | "split") => void;
  approveDraft: (id: string) => void;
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
        },
      }),
    []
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

  const { data: accounts = ACCOUNTS } = useQuery({
    queryKey: ["accounts"],
    queryFn: ({ signal }) => api.listAccounts(signal),
    initialData: ACCOUNTS,
  });

  // Cache account briefs in Dexie with 15-min DPDP TTL
  useEffect(() => {
    accounts.forEach((acc) => {
      void cacheAccountBrief(TENANT_USER_KEY, acc);
    });
  }, [accounts]);

  const { data: signals = SIGNALS } = useQuery({
    queryKey: ["signals"],
    queryFn: ({ signal }) => api.listSignals(signal),
    initialData: SIGNALS,
  });

  const { data: matches = POSSIBLE_MATCHES } = useQuery({
    queryKey: ["matches"],
    queryFn: ({ signal }) => api.listMatches(signal),
    initialData: POSSIBLE_MATCHES,
  });

  const { data: flags = INITIAL_FLAGS } = useQuery({
    queryKey: ["flags"],
    queryFn: ({ signal }) => api.listFlags(signal),
    initialData: INITIAL_FLAGS,
  });

  const addFlagMutation = useMutation({
    mutationFn: async (flag: Omit<FlaggedIssue, "id" | "reportedAt" | "status">) => {
      try {
        return await api.createFlag(flag);
      } catch (err) {
        await enqueueOfflineFlag(TENANT_USER_KEY, flag);
        throw err;
      }
    },
    onMutate: async (flag) => {
      const optimistic: FlaggedIssue = {
        ...flag,
        id: `flag-${Date.now()}`,
        reportedAt: new Date().toISOString().slice(0, 10),
        status: "open",
      };
      qc.setQueryData<FlaggedIssue[]>(["flags"], (prev = INITIAL_FLAGS) => [
        optimistic,
        ...prev,
      ]);
    },
  });

  const resolveFlagMutation = useMutation({
    mutationFn: (id: string) => api.resolveFlag(id),
    onMutate: (id) => {
      qc.setQueryData<FlaggedIssue[]>(["flags"], (prev = INITIAL_FLAGS) =>
        prev.map((f) => (f.id === id ? { ...f, status: "resolved" } : f))
      );
    },
  });

  const adjudicateMatchMutation = useMutation({
    mutationFn: ({ id, decision }: { id: string; decision: "merged" | "split" }) =>
      api.adjudicateMatch(id, decision),
    onMutate: ({ id, decision }) => {
      qc.setQueryData<PossibleMatchCase[]>(["matches"], (prev = POSSIBLE_MATCHES) =>
        prev.map((m) => (m.id === id ? { ...m, status: decision } : m))
      );
    },
  });

  const approveDraftMutation = useMutation({
    mutationFn: (id: string) => api.approveDraft(id),
    onMutate: (id) => {
      setApprovedDraftIds((prev) => (prev.includes(id) ? prev : [...prev, id]));
    },
  });

  const toggleTheme = () => setTheme((t) => (t === "light" ? "dark" : "light"));

  const logoutAndPurge = async () => {
    await purgeAllOfflineData();
    qc.clear();
    setApprovedDraftIds([]);
  };

  return (
    <AppStoreContext.Provider
      value={{
        accounts,
        signals,
        matches,
        flags,
        approvedDraftIds,
        theme,
        toggleTheme,
        addFlag: (flag) => addFlagMutation.mutate(flag),
        resolveFlag: (id) => resolveFlagMutation.mutate(id),
        adjudicateMatch: (id, decision) =>
          adjudicateMatchMutation.mutate({ id, decision }),
        approveDraft: (id) => approveDraftMutation.mutate(id),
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

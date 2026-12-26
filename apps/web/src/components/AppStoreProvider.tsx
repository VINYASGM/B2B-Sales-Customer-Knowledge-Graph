"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  ACCOUNTS,
  INITIAL_FLAGS,
  POSSIBLE_MATCHES,
  SIGNALS,
} from "@/data/fixtures";
import type {
  AccountRecord,
  FlaggedIssue,
  PossibleMatchCase,
  SignalItem,
} from "@/types/domain";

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
  searchOpen: boolean;
  setSearchOpen: (open: boolean) => void;
}

const AppStoreContext = createContext<AppStoreContextValue | null>(null);

export function AppStoreProvider({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(() => new QueryClient());
  const [matches, setMatches] = useState<PossibleMatchCase[]>(POSSIBLE_MATCHES);
  const [flags, setFlags] = useState<FlaggedIssue[]>(INITIAL_FLAGS);
  const [approvedDraftIds, setApprovedDraftIds] = useState<string[]>([]);
  const [theme, setTheme] = useState<"light" | "dark">("light");
  const [searchOpen, setSearchOpen] = useState(false);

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

  const toggleTheme = () => setTheme((t) => (t === "light" ? "dark" : "light"));

  const addFlag = (flag: Omit<FlaggedIssue, "id" | "reportedAt" | "status">) => {
    setFlags((prev) => [
      {
        ...flag,
        id: `flag-${Date.now()}`,
        reportedAt: "2026-12-26",
        status: "open",
      },
      ...prev,
    ]);
  };

  const resolveFlag = (id: string) => {
    setFlags((prev) =>
      prev.map((f) => (f.id === id ? { ...f, status: "resolved" } : f))
    );
  };

  const adjudicateMatch = (id: string, decision: "merged" | "split") => {
    setMatches((prev) =>
      prev.map((m) => (m.id === id ? { ...m, status: decision } : m))
    );
  };

  const approveDraft = (id: string) => {
    setApprovedDraftIds((prev) => (prev.includes(id) ? prev : [...prev, id]));
  };

  return (
    <QueryClientProvider client={queryClient}>
      <AppStoreContext.Provider
        value={{
          accounts: ACCOUNTS,
          signals: SIGNALS,
          matches,
          flags,
          approvedDraftIds,
          theme,
          toggleTheme,
          addFlag,
          resolveFlag,
          adjudicateMatch,
          approveDraft,
          searchOpen,
          setSearchOpen,
        }}
      >
        {children}
      </AppStoreContext.Provider>
    </QueryClientProvider>
  );
}

export function useAppStore() {
  const ctx = useContext(AppStoreContext);
  if (!ctx) throw new Error("useAppStore must be used inside AppStoreProvider");
  return ctx;
}

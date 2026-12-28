"use client";

import React, { Suspense, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { AlertOctagon, AlertTriangle, ArrowRight, Search } from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import { MonochromeBarCard, MonochromeTrendCard } from "@/components/MinimalistCharts";
import { LiquidSegmentedControl } from "@/components/LiquidSegmentedControl";
import type { SemanticSearchHit } from "@/types/domain";

type StatusFilter = "all" | "fire" | "contested";
type SortMode = "arr_desc" | "name_asc";

function AccountsHubContent() {
  const { api, accounts, isLoading, apiError } = useAppStore();
  const router = useRouter();
  const searchParams = useSearchParams();
  const [semanticQuery, setSemanticQuery] = useState("");
  const [semanticHits, setSemanticHits] = useState<SemanticSearchHit[] | null>(null);
  const [semanticLoading, setSemanticLoading] = useState(false);
  const [semanticError, setSemanticError] = useState<string | null>(null);
  const [territoryFilter, setTerritoryFilter] = useState<string>("all");
  const [industryFilter, setIndustryFilter] = useState<string>("all");
  const [sortMode, setSortMode] = useState<SortMode>("arr_desc");

  const runSemanticSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = semanticQuery.trim();
    if (!trimmed) return;
    setSemanticLoading(true);
    setSemanticError(null);
    try {
      const res = await api.semanticSearch(trimmed, 8);
      setSemanticHits(res.hits);
    } catch (err) {
      setSemanticError(err instanceof Error ? err.message : "Semantic search failed.");
      setSemanticHits(null);
    } finally {
      setSemanticLoading(false);
    }
  };

  const query = searchParams.get("q") ?? "";
  const status = (searchParams.get("status") as StatusFilter) ?? "all";

  const updateParams = (nextQ: string, nextStatus: StatusFilter) => {
    const params = new URLSearchParams();
    if (nextQ.trim()) params.set("q", nextQ.trim());
    if (nextStatus !== "all") params.set("status", nextStatus);
    const qs = params.toString();
    router.replace(qs ? `/?${qs}` : "/", { scroll: false });
  };

  const territories = useMemo(
    () =>
      Array.from(
        new Set(accounts.map((a) => a.territory).filter((t): t is string => Boolean(t)))
      ).sort(),
    [accounts]
  );

  const industries = useMemo(
    () => Array.from(new Set(accounts.map((a) => a.industry).filter(Boolean))).sort(),
    [accounts]
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    const list = accounts.filter((a) => {
      if (status === "fire" && !a.activeFire.hasFire) return false;
      if (status === "contested" && !a.contestedCluster.isContested) return false;
      if (territoryFilter !== "all" && a.territory !== territoryFilter) return false;
      if (industryFilter !== "all" && a.industry !== industryFilter) return false;
      if (!q) return true;
      return (
        a.name.toLowerCase().includes(q) ||
        a.hierarchy.legalEntity.toLowerCase().includes(q) ||
        a.hierarchy.pan.toLowerCase().includes(q) ||
        a.hierarchy.gstin.toLowerCase().includes(q) ||
        (a.hierarchy.cin ?? "").toLowerCase().includes(q) ||
        a.region.toLowerCase().includes(q) ||
        a.industry.toLowerCase().includes(q)
      );
    });
    return [...list].sort((a, b) =>
      sortMode === "arr_desc"
        ? b.arrInrLakhs - a.arrInrLakhs
        : a.name.localeCompare(b.name)
    );
  }, [accounts, query, status, territoryFilter, industryFilter, sortMode]);

  const totalArr = useMemo(
    () => accounts.reduce((sum, a) => sum + a.arrInrLakhs, 0),
    [accounts]
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-white">Account Intelligence Hub</h1>
          <p className="mt-1 text-sm text-white/80 max-w-[68ch]">
            Pre-resolved 4-tier Indian B2B customer hierarchy with bi-temporal provenance, active support circuit breakers, and human-verified rollups.
          </p>
        </div>
        <Link
          href="/onboarding"
          className="min-h-[44px] px-5 glass-pill inline-flex items-center justify-center text-sm font-medium hover:bg-[var(--color-surface-raised)] shrink-0"
        >
          Import Shadow Data
        </Link>
      </div>

      {/* Sleek Monochrome-Slate KPI & Chart Row */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="glass-card p-5 flex flex-col justify-between">
          <div>
            <div className="text-xs font-medium text-[var(--color-text-secondary)]">
              Monitored FY26 Portfolio ARR
            </div>
            <div className="text-3xl kpi-number mt-1">
              INR {totalArr.toFixed(1)}L
            </div>
          </div>
          <div className="mt-4 pt-3 border-t border-[var(--color-border-subtle)] flex items-center justify-between text-xs text-[var(--color-text-secondary)]">
            <span>{accounts.length} Active Legal Entities</span>
            <span className="font-mono">100% Provenance Cited</span>
          </div>
        </div>

        <MonochromeTrendCard />
        <MonochromeBarCard />
      </div>

      {/* Filter & Search Bar */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1 min-w-0">
          <label htmlFor="account-filter-input" className="sr-only">
            Filter accounts by name, PAN, GSTIN, or city
          </label>
          <Search
            className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-[var(--color-text-secondary)] pointer-events-none"
            strokeWidth={1.5}
          />
          <input
            id="account-filter-input"
            type="search"
            value={query}
            onChange={(e) => updateParams(e.target.value, status)}
            placeholder="Filter by account, PAN, GSTIN, or region…"
            className="w-full min-h-[44px] pl-10 pr-4 glass-input text-sm placeholder:text-[var(--color-text-secondary)]"
          />
        </div>

        <LiquidSegmentedControl
          ariaLabel="Account status filter"
          value={status}
          onChange={(nextStatus) => updateParams(query, nextStatus)}
          options={[
            { id: "all", label: "All Accounts" },
            { id: "fire", label: "Active Fire" },
            { id: "contested", label: "Contested Rollup" },
          ]}
        />
      </div>

      {/* Dynamic Territory, Industry & Sort Controls */}
      <div className="flex flex-wrap items-center gap-3 text-xs">
        <label className="inline-flex items-center gap-2">
          <span className="font-medium text-white/90">Territory:</span>
          <select
            aria-label="Filter by territory"
            value={territoryFilter}
            onChange={(e) => setTerritoryFilter(e.target.value)}
            className="min-h-[38px] px-3 glass-input text-xs"
          >
            <option value="all">All Territories</option>
            {territories.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </label>

        <label className="inline-flex items-center gap-2">
          <span className="font-medium text-white/90">Industry:</span>
          <select
            aria-label="Filter by industry"
            value={industryFilter}
            onChange={(e) => setIndustryFilter(e.target.value)}
            className="min-h-[38px] px-3 glass-input text-xs"
          >
            <option value="all">All Industries</option>
            {industries.map((ind) => (
              <option key={ind} value={ind}>
                {ind}
              </option>
            ))}
          </select>
        </label>

        <label className="inline-flex items-center gap-2">
          <span className="font-medium text-white/90">Sort:</span>
          <select
            aria-label="Sort accounts"
            value={sortMode}
            onChange={(e) => setSortMode(e.target.value as SortMode)}
            className="min-h-[38px] px-3 glass-input text-xs"
          >
            <option value="arr_desc">ARR (High → Low)</option>
            <option value="name_asc">Name (A → Z)</option>
          </select>
        </label>

        {(territoryFilter !== "all" || industryFilter !== "all" || query.trim() || status !== "all") && (
          <button
            type="button"
            onClick={() => {
              setTerritoryFilter("all");
              setIndustryFilter("all");
              updateParams("", "all");
            }}
            className="min-h-[38px] px-3.5 glass-pill text-xs font-medium hover:bg-[var(--color-surface-raised)]"
          >
            Clear All Filters
          </button>
        )}
      </div>

      {/* Natural-Language Semantic Assertion Search */}
      <section aria-label="Semantic assertion search" className="glass-card p-4 space-y-3">
        <form onSubmit={runSemanticSearch} className="flex flex-col sm:flex-row gap-2">
          <label htmlFor="semantic-search-input" className="sr-only">
            Semantic search across customer assertions
          </label>
          <input
            id="semantic-search-input"
            type="search"
            value={semanticQuery}
            onChange={(e) => setSemanticQuery(e.target.value)}
            placeholder="Ask across assertions (e.g. robotics expansion deal in Pune)…"
            className="flex-1 min-h-[44px] px-4 glass-input text-sm placeholder:text-[var(--color-text-secondary)]"
          />
          <button
            type="submit"
            disabled={semanticLoading || !semanticQuery.trim()}
            className="min-h-[44px] px-5 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-sm font-medium disabled:opacity-50"
          >
            {semanticLoading ? "Searching…" : "Semantic Search"}
          </button>
        </form>

        {semanticError ? (
          <p role="alert" className="text-xs text-[var(--color-status-danger)]">
            {semanticError}
          </p>
        ) : semanticHits !== null && semanticHits.length === 0 ? (
          <p className="text-xs text-[var(--color-text-secondary)]">
            No matching assertions found for this query.
          </p>
        ) : semanticHits && semanticHits.length > 0 ? (
          <ul className="space-y-2">
            {semanticHits.map((hit) => (
              <li
                key={hit.assertionId}
                className="p-3 rounded-xl border border-[var(--color-border-subtle)] flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs"
              >
                <div className="min-w-0 space-y-0.5">
                  <div className="font-medium text-[var(--color-text-primary)] truncate">
                    {hit.objectOrValue}
                  </div>
                  <div className="text-[var(--color-text-secondary)]">
                    {hit.predicate} · {hit.epistemicTier} · Territory {hit.territoryId}
                  </div>
                </div>
                <div className="font-mono shrink-0 text-[var(--color-text-secondary)]">
                  {(hit.similarity * 100).toFixed(1)}% match
                </div>
              </li>
            ))}
          </ul>
        ) : null}
      </section>

      {/* Accounts List */}
      {isLoading ? (
        <div className="glass-card p-8 text-center text-sm text-[var(--color-text-secondary)]">
          Loading accounts from Knowledge Graph API…
        </div>
      ) : apiError ? (
        <div role="alert" className="glass-card p-8 text-center space-y-2 border border-[var(--color-status-danger)]">
          <p className="text-sm font-medium text-[var(--color-status-danger)]">
            Unable to load accounts from backend API
          </p>
          <p className="text-xs text-[var(--color-text-secondary)]">{apiError}</p>
        </div>
      ) : accounts.length === 0 ? (
        <div className="glass-card p-8 text-center space-y-3">
          <p className="text-sm font-medium">No customer accounts in the Knowledge Graph yet.</p>
          <p className="text-xs text-[var(--color-text-secondary)]">
            Ingest CSV, JSON, or NDJSON customer records to resolve entities and build your graph.
          </p>
          <Link
            href="/onboarding"
            className="inline-flex items-center justify-center min-h-[44px] px-5 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-sm font-medium"
          >
            Import Customer Data
          </Link>
        </div>
      ) : filtered.length === 0 ? (
        <div className="glass-card p-8 text-center">
          <p className="text-sm font-medium">No accounts match your current filter.</p>
          <p className="text-xs text-[var(--color-text-secondary)] mt-1">
            Try clearing the search text or switching back to All Accounts.
          </p>
          <button
            type="button"
            onClick={() => updateParams("", "all")}
            className="mt-4 min-h-[44px] px-5 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-sm font-medium"
          >
            Reset Filters
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-3">
          {filtered.map((acc) => (
            <article
              key={acc.id}
              className="glass-card p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
            >
              <div className="min-w-0 space-y-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  <Link
                    href={`/accounts/${acc.id}`}
                    className="text-base font-medium hover:underline"
                  >
                    {acc.name}
                  </Link>
                  {acc.activeFire.hasFire && (
                    <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium bg-[var(--color-status-danger-bg)] text-[var(--color-status-danger)]">
                      <AlertOctagon className="w-3.5 h-3.5" strokeWidth={1.5} />
                      <span>Active Fire ({acc.activeFire.ticketId})</span>
                    </span>
                  )}
                  {acc.contestedCluster.isContested && (
                    <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium bg-[var(--color-status-warning-bg)] text-[var(--color-status-warning)]">
                      <AlertTriangle className="w-3.5 h-3.5" strokeWidth={1.5} />
                      <span>Under Resolution Review</span>
                    </span>
                  )}
                </div>

                <div className="text-xs text-[var(--color-text-secondary)] flex flex-wrap items-center gap-x-3 gap-y-1">
                  <span>{acc.industry}</span>
                  <span>·</span>
                  <span>{acc.region}</span>
                  <span>·</span>
                  <span>Owner: {acc.owner}</span>
                </div>

                <div className="flex flex-wrap items-center gap-2 pt-1">
                  <span className="glass-pill text-xs font-mono px-2.5 py-0.5">
                    PAN {acc.hierarchy.pan}
                  </span>
                  <span className="glass-pill text-xs font-mono px-2.5 py-0.5">
                    GSTIN {acc.hierarchy.gstin}
                  </span>
                  <span className="glass-pill text-xs font-mono tabular-nums px-2.5 py-0.5">
                    FY26: INR {acc.arrInrLakhs.toFixed(1)}L
                  </span>
                </div>
              </div>

              <Link
                href={`/accounts/${acc.id}`}
                className="min-h-[44px] px-5 inline-flex items-center justify-center gap-1.5 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-sm font-medium shrink-0 hover:opacity-90"
              >
                <span>Open Brief</span>
                <ArrowRight className="w-4 h-4" strokeWidth={1.5} />
              </Link>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}

export default function AccountsHubPage() {
  return (
    <Suspense fallback={<div className="p-6 text-sm">Loading accounts…</div>}>
      <AccountsHubContent />
    </Suspense>
  );
}

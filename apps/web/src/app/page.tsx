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
      setSemanticError(err instanceof Error ? err.message : "Search did not work. Try again.");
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
    const qDigits = q.replace(/\D+/g, "");
    const list = accounts.filter((a) => {
      if (status === "fire" && !a.activeFire.hasFire) return false;
      if (status === "contested" && !a.contestedCluster.isContested) return false;
      if (territoryFilter !== "all" && a.territory !== territoryFilter) return false;
      if (industryFilter !== "all" && a.industry !== industryFilter) return false;
      if (!q) return true;
      const inDomains = (a.emailDomains ?? []).some((d) => d.toLowerCase().includes(q));
      const inEmails = a.stakeholders.some((s) => !s.suppressed && s.email.toLowerCase().includes(q));
      const inPhones =
        qDigits.length >= 6 &&
        [...(a.phones ?? []), ...a.stakeholders.map((s) => s.phone ?? "")].some((ph) =>
          ph.replace(/\D+/g, "").includes(qDigits)
        );
      return (
        a.name.toLowerCase().includes(q) ||
        a.hierarchy.legalEntity.toLowerCase().includes(q) ||
        a.hierarchy.pan.toLowerCase().includes(q) ||
        a.hierarchy.gstin.toLowerCase().includes(q) ||
        (a.hierarchy.cin ?? "").toLowerCase().includes(q) ||
        a.region.toLowerCase().includes(q) ||
        a.industry.toLowerCase().includes(q) ||
        inDomains ||
        inEmails ||
        inPhones
      );
    });
    return [...list].sort((a, b) =>
      sortMode === "arr_desc"
        ? b.arrInrLakhs - a.arrInrLakhs
        : a.name.localeCompare(b.name)
    );
  }, [accounts, query, status, territoryFilter, industryFilter, sortMode]);

  const matchBadgeFor = (a: (typeof accounts)[number]): string | null => {
    const q = query.trim().toLowerCase();
    if (!q) return null;
    const qDigits = q.replace(/\D+/g, "");
    if (a.hierarchy.gstin.toLowerCase().includes(q)) return `Matched GSTIN: ${a.hierarchy.gstin}`;
    if (a.hierarchy.pan.toLowerCase().includes(q)) return `Matched PAN: ${a.hierarchy.pan}`;
    const dom = (a.emailDomains ?? []).find((d) => d.toLowerCase().includes(q));
    if (dom) return `Matched email domain: ${dom}`;
    if (q.includes("@")) {
      const stk = a.stakeholders.find((s) => !s.suppressed && s.email.toLowerCase().includes(q));
      if (stk) return `Matched email: ${stk.email}`;
    }
    if (qDigits.length >= 6) {
      const ph = [...(a.phones ?? []), ...a.stakeholders.map((s) => s.phone ?? "")].find((p) =>
        p.replace(/\D+/g, "").includes(qDigits)
      );
      if (ph) return `Matched phone: ${ph}`;
    }
    return `Matched name / region`;
  };

  const totalArr = useMemo(
    () => accounts.reduce((sum, a) => sum + a.arrInrLakhs, 0),
    [accounts]
  );

  return (
    <div className="space-y-5">
      <header className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-[var(--color-text-primary)]">Accounts</h1>
          <p className="mt-1 text-sm text-[var(--color-text-secondary)] max-w-[68ch]">
            See your customers, their group links, and any urgent issues in one place. Every fact shows where it came from.
          </p>
        </div>
        <Link
          href="/onboarding"
          className="min-h-[40px] px-4 btn-primary inline-flex items-center justify-center text-sm shrink-0"
        >
          Import data
        </Link>
      </header>

      {/* Balanced Enterprise KPI Strip */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 items-stretch">
        <div className="glass-card p-4 flex flex-col justify-between gap-2">
          <div className="flex items-start justify-between gap-2">
            <div>
              <div className="text-[14px] font-medium text-[var(--color-text-secondary)]">
                Yearly sales (FY26)
              </div>
              <div className="text-[30px] leading-tight kpi-number mt-0.5">
                INR {totalArr.toFixed(1)}L
              </div>
            </div>
            <span className="text-[13px] px-2.5 py-0.5 rounded-md bg-[var(--color-surface-subtle)] border border-[var(--color-border-frosted)] font-medium text-[var(--color-text-secondary)]">
              FY26
            </span>
          </div>
          <div className="h-[68px] flex items-end text-[14px] text-[var(--color-text-secondary)]">
            {accounts.length} active {accounts.length === 1 ? "company" : "companies"} tracked across your territories.
          </div>
          <div className="pt-2 border-t border-[var(--color-border-subtle)] flex items-center justify-between text-[13px] text-[var(--color-text-secondary)]">
            <span>{accounts.length} Companies</span>
            <span className="font-mono">All facts have a source</span>
          </div>
        </div>

        <MonochromeTrendCard />
        <MonochromeBarCard />
      </div>

      {/* Unified Search, Filter & Question Toolbar */}
      <section aria-label="Filter and search accounts" className="glass-card divide-y divide-[var(--color-border-subtle)]">
        <div className="p-4 space-y-3">
          <div className="flex flex-col lg:flex-row gap-3 lg:items-center">
            <div className="relative flex-1 min-w-0">
              <label htmlFor="account-filter-input" className="sr-only">
                Filter accounts by company name, GSTIN, email domain, or phone
              </label>
              <Search
                className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-[var(--color-text-secondary)] pointer-events-none"
                strokeWidth={1.6}
              />
              <input
                id="account-filter-input"
                type="search"
                value={query}
                onChange={(e) => updateParams(e.target.value, status)}
                placeholder="Company name, GSTIN, email domain, or phone…"
                className="w-full min-h-[40px] pl-9 pr-3.5 glass-input text-sm placeholder:text-[var(--color-text-secondary)]"
              />
            </div>

            <LiquidSegmentedControl
              ariaLabel="Filter by status"
              size="sm"
              value={status}
              onChange={(nextStatus) => updateParams(query, nextStatus)}
              options={[
                { id: "all", label: "All" },
                { id: "fire", label: "Urgent issue" },
                { id: "contested", label: "Needs review" },
              ]}
            />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 text-[14px]">
            <div className="flex flex-wrap items-center gap-4">
              <label className="inline-flex items-center gap-2">
                <span className="font-medium text-[var(--color-text-secondary)]">Region</span>
                <select
                  aria-label="Filter by region"
                  value={territoryFilter}
                  onChange={(e) => setTerritoryFilter(e.target.value)}
                  className="min-h-[38px] px-3 glass-input text-[14px]"
                >
                  <option value="all">All regions</option>
                  {territories.map((t) => (
                    <option key={t} value={t}>
                      {t}
                    </option>
                  ))}
                </select>
              </label>

              <label className="inline-flex items-center gap-2">
                <span className="font-medium text-[var(--color-text-secondary)]">Industry</span>
                <select
                  aria-label="Filter by industry"
                  value={industryFilter}
                  onChange={(e) => setIndustryFilter(e.target.value)}
                  className="min-h-[38px] px-3 glass-input text-[14px]"
                >
                  <option value="all">All industries</option>
                  {industries.map((ind) => (
                    <option key={ind} value={ind}>
                      {ind}
                    </option>
                  ))}
                </select>
              </label>

              <label className="inline-flex items-center gap-2">
                <span className="font-medium text-[var(--color-text-secondary)]">Sort</span>
                <select
                  aria-label="Sort accounts"
                  value={sortMode}
                  onChange={(e) => setSortMode(e.target.value as SortMode)}
                  className="min-h-[38px] px-3 glass-input text-[14px]"
                >
                  <option value="arr_desc">Sales (High → Low)</option>
                  <option value="name_asc">Name (A → Z)</option>
                </select>
              </label>
            </div>

            {(territoryFilter !== "all" || industryFilter !== "all" || query.trim() || status !== "all") && (
              <button
                type="button"
                onClick={() => {
                  setTerritoryFilter("all");
                  setIndustryFilter("all");
                  updateParams("", "all");
                }}
                className="min-h-[38px] px-3.5 btn-secondary text-[13.5px]"
              >
                Clear filters
              </button>
            )}
          </div>
        </div>

        {/* Natural-Language Semantic Assertion Search grouped quietly in the toolbar */}
        <div className="px-4 py-3.5 bg-[var(--color-surface-recessed)]/70 space-y-2.5 rounded-b-xl">
          <form onSubmit={runSemanticSearch} className="flex flex-col sm:flex-row gap-2.5 sm:items-center">
            <label htmlFor="semantic-search-input" className="text-[14px] font-medium text-[var(--color-text-primary)] shrink-0">
              Ask notes
            </label>
            <input
              id="semantic-search-input"
              type="search"
              value={semanticQuery}
              onChange={(e) => setSemanticQuery(e.target.value)}
              placeholder="Ask a question across customer notes (example: robot deal in Pune)…"
              className="flex-1 min-h-[40px] px-3.5 glass-input text-[14.5px] placeholder:text-[var(--color-text-secondary)]"
            />
            <button
              type="submit"
              disabled={semanticLoading || !semanticQuery.trim()}
              className="min-h-[40px] px-4 btn-secondary text-[14px] disabled:opacity-50 shrink-0"
            >
              {semanticLoading ? "Searching…" : "Search"}
            </button>
          </form>

          {semanticError ? (
            <p role="alert" className="text-xs text-[var(--color-status-danger)]">
              {semanticError}
            </p>
          ) : semanticHits !== null && semanticHits.length === 0 ? (
            <p className="text-xs text-[var(--color-text-secondary)]">
              No matching notes found. Try other words.
            </p>
          ) : semanticHits && semanticHits.length > 0 ? (
            <ul className="divide-y divide-[var(--color-border-subtle)] rounded-lg border border-[var(--color-border-subtle)] bg-[var(--color-surface-raised)]">
              {semanticHits.map((hit) => (
                <li
                  key={hit.assertionId}
                  className="px-3.5 py-2.5 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-[13px]"
                >
                  <div className="min-w-0 space-y-0.5">
                    <div className="font-medium text-[var(--color-text-primary)] truncate">
                      {hit.objectOrValue}
                    </div>
                    <div className="text-xs text-[var(--color-text-secondary)]">
                      {hit.predicate} · {hit.epistemicTier} · Region {hit.territoryId}
                    </div>
                  </div>
                  <div className="text-xs font-mono shrink-0 text-[var(--color-text-secondary)] tabular-nums">
                    {(hit.similarity * 100).toFixed(1)}% match
                  </div>
                </li>
              ))}
            </ul>
          ) : null}
        </div>
      </section>

      {/* Primary Focus: Crisp Enterprise Accounts Table */}
      {isLoading ? (
        <div className="glass-card p-8 text-center text-sm text-[var(--color-text-secondary)]">
          Loading accounts…
        </div>
      ) : apiError ? (
        <div role="alert" className="glass-card p-8 text-center space-y-2 border border-[var(--color-status-danger)]">
          <p className="text-sm font-medium text-[var(--color-status-danger)]">
            Could not load accounts.
          </p>
          <p className="text-xs text-[var(--color-text-secondary)]">{apiError}</p>
        </div>
      ) : accounts.length === 0 ? (
        <div className="glass-card p-10 text-center space-y-3">
          <p className="text-[15px] font-semibold">No accounts yet.</p>
          <p className="text-sm text-[var(--color-text-secondary)]">
            Upload a CSV, JSON, or NDJSON file to add your first customers.
          </p>
          <Link
            href="/onboarding"
            className="inline-flex items-center justify-center min-h-[40px] px-5 btn-primary text-sm"
          >
            Import data
          </Link>
        </div>
      ) : filtered.length === 0 ? (
        <div className="glass-card p-10 text-center space-y-2">
          <p className="text-[15px] font-semibold">No accounts match your search.</p>
          <p className="text-sm text-[var(--color-text-secondary)]">
            Clear your search or choose All.
          </p>
          <button
            type="button"
            onClick={() => updateParams("", "all")}
            className="mt-2 min-h-[40px] px-5 btn-primary text-sm"
          >
            Clear filters
          </button>
        </div>
      ) : (
        <section aria-label="Accounts table" className="glass-card overflow-hidden">
          <div className="px-5 py-3.5 border-b border-[var(--color-border-subtle)] flex items-center justify-between gap-2">
            <h2 className="text-[17px] font-semibold">
              Customer accounts
            </h2>
            <span className="text-[13.5px] text-[var(--color-text-secondary)] tabular-nums">
              Showing {filtered.length} of {accounts.length}
            </span>
          </div>
          <div className="overflow-x-auto lg:overflow-x-visible">
            <table className="w-full text-left border-collapse text-[14.5px]">
              <thead className="bg-[var(--color-surface-subtle)] border-b border-[var(--color-border-subtle)] text-[13px] text-[var(--color-text-secondary)]">
                <tr>
                  <th scope="col" className="px-5 py-3 font-medium">Account</th>
                  <th scope="col" className="px-4 py-3 font-medium">Region &amp; Owner</th>
                  <th scope="col" className="px-4 py-3 font-medium">Tax IDs</th>
                  <th scope="col" className="px-4 py-3 font-medium">Status</th>
                  <th scope="col" className="px-4 py-3 font-medium text-right">FY26 Sales</th>
                  <th scope="col" className="px-5 py-3 font-medium text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--color-border-subtle)]">
                {filtered.map((acc) => (
                  <tr
                    key={acc.id}
                    className="hover:bg-[var(--color-surface-recessed)] transition-colors"
                  >
                    <td className="px-5 py-4 align-middle">
                      <Link
                        href={`/accounts/${acc.id}`}
                        className="font-semibold text-[15px] text-[var(--color-text-primary)] hover:text-[var(--color-accent-teal)] hover:underline block"
                      >
                        {acc.name}
                      </Link>
                      <div className="text-[13.5px] text-[var(--color-text-secondary)] mt-0.5">
                        {acc.industry}
                      </div>
                      {matchBadgeFor(acc) && (
                        <span className="inline-block mt-1 px-2 py-0.5 rounded bg-[var(--color-status-observed-bg)] text-[var(--color-status-observed)] text-[11.5px] font-mono">
                          {matchBadgeFor(acc)}
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-4 align-middle">
                      <div className="text-[var(--color-text-primary)]">{acc.region}</div>
                      <div className="text-[13px] text-[var(--color-text-secondary)] mt-0.5">
                        Owner: {acc.owner}
                      </div>
                    </td>
                    <td className="px-4 py-4 align-middle font-mono text-[13px] text-[var(--color-text-secondary)] break-all sm:break-normal">
                      <div>PAN {acc.hierarchy.pan}</div>
                      <div className="mt-0.5">GSTIN {acc.hierarchy.gstin}</div>
                    </td>
                    <td className="px-4 py-4 align-middle">
                      <div className="flex flex-wrap items-center gap-1.5">
                        {acc.activeFire.hasFire && (
                          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-md text-[13px] font-medium bg-[var(--color-status-danger-bg)] text-[var(--color-status-danger)] border border-[var(--color-status-danger)]/20">
                            <AlertOctagon className="w-3.5 h-3.5 shrink-0" strokeWidth={1.6} />
                            <span>Urgent issue ({acc.activeFire.ticketId})</span>
                          </span>
                        )}
                        {acc.contestedCluster.isContested && (
                          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-md text-[13px] font-medium bg-[var(--color-status-warning-bg)] text-[var(--color-status-warning)] border border-[var(--color-status-warning)]/20">
                            <AlertTriangle className="w-3.5 h-3.5 shrink-0" strokeWidth={1.6} />
                            <span>Needs review</span>
                          </span>
                        )}
                        {!acc.activeFire.hasFire && !acc.contestedCluster.isContested && (
                          <span className="inline-flex items-center px-2.5 py-0.5 rounded-md text-[13px] font-medium bg-[var(--color-status-observed-bg)] text-[var(--color-status-observed)] border border-[var(--color-status-observed)]/20">
                            Clean
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="px-4 py-4 align-middle text-right font-mono tabular-nums font-semibold text-[var(--color-text-primary)]">
                      INR {acc.arrInrLakhs.toFixed(1)}L
                    </td>
                    <td className="px-5 py-4 align-middle text-right">
                      <Link
                        href={`/accounts/${acc.id}`}
                        className="min-h-[38px] px-3.5 btn-secondary inline-flex items-center justify-center gap-1.5 text-[13.5px]"
                      >
                        <span>Open</span>
                        <ArrowRight className="w-4 h-4" strokeWidth={1.6} />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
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

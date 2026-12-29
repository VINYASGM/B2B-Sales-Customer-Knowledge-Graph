"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { AlertOctagon, RefreshCw, ShieldAlert } from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import { EpistemicBadge } from "@/components/EpistemicBadge";
import { LiquidSegmentedControl } from "@/components/LiquidSegmentedControl";

type MatrixFilter = "all" | "high" | "blocked" | "contested";

export default function WhitespaceMatrixPage() {
  const { api, authStatus, isDemoMode } = useAppStore();
  const [filter, setFilter] = useState<MatrixFilter>("all");
  const enabled = isDemoMode || authStatus === "authenticated";

  const query = useQuery({
    queryKey: ["whitespace-matrix"],
    queryFn: ({ signal }) => api.getWhitespaceMatrix(signal),
    enabled,
  });

  const analyticsQuery = useQuery({
    queryKey: ["signal-analytics"],
    queryFn: ({ signal }) => api.getSignalAnalytics(signal),
    enabled,
  });

  const rows = useMemo(() => {
    const all = query.data?.rows ?? [];
    return all.filter((row) => {
      if (filter === "high") return row.whitespaceScore >= 0.5 && !row.blockedByFire;
      if (filter === "blocked") return row.blockedByFire;
      if (filter === "contested") return row.contested;
      return true;
    });
  }, [query.data, filter]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-[var(--color-text-primary)]">Sales gaps</h1>
          <p className="mt-1 text-sm text-[var(--color-text-secondary)] max-w-[68ch]">
            See missing contacts, missing facts, and other branches you could sell to. Accounts with urgent issues stay paused.
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            void query.refetch();
            void analyticsQuery.refetch();
          }}
          className="glass-pill min-h-[44px] px-4 inline-flex items-center gap-2 text-xs font-medium text-[var(--color-text-primary)] hover:bg-[var(--color-surface-interactive)] shrink-0"
        >
          <RefreshCw className="w-3.5 h-3.5" strokeWidth={1.5} />
          Refresh
        </button>
      </div>

      {/* Summary KPI Row */}
      <section
        aria-label="Sales gap summary"
        className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3"
      >
        <div className="glass-card p-4">
          <div className="text-xs text-[var(--color-text-secondary)]">Your accounts</div>
          <div className="mt-1 text-2xl font-medium font-mono tabular-nums">
            {query.data?.totalAccounts ?? "—"}
          </div>
          <div className="mt-0.5 text-xs text-[var(--color-text-muted)] font-mono tabular-nums">
            INR {query.data ? query.data.totalArrInrLakhs.toFixed(1) : "0.0"} L yearly sales
          </div>
        </div>
        <div className="glass-card p-4">
          <div className="text-xs text-[var(--color-text-secondary)]">Good chances to sell</div>
          <div className="mt-1 text-2xl font-medium font-mono tabular-nums text-[var(--color-status-observed)]">
            {query.data?.highOpportunityCount ?? "—"}
          </div>
          <div className="mt-0.5 text-xs text-[var(--color-text-muted)]">Score 50% or more, no urgent issue</div>
        </div>
        <div className="glass-card p-4">
          <div className="text-xs text-[var(--color-text-secondary)]">Paused (urgent issue)</div>
          <div className="mt-1 text-2xl font-medium font-mono tabular-nums text-[var(--color-status-danger)]">
            {query.data?.blockedByFireCount ?? "—"}
          </div>
          <div className="mt-0.5 text-xs text-[var(--color-text-muted)]">
            {query.data?.contestedCount ?? 0} need review
          </div>
        </div>
        <div className="glass-card p-4">
          <div className="text-xs text-[var(--color-text-secondary)]">Alerts ready to act</div>
          <div className="mt-1 text-2xl font-medium font-mono tabular-nums">
            {analyticsQuery.data
              ? `${Math.round(analyticsQuery.data.actionabilityRate * 100)}%`
              : "—"}
          </div>
          <div className="mt-0.5 text-xs text-[var(--color-text-muted)] font-mono tabular-nums">
            {analyticsQuery.data
              ? `${analyticsQuery.data.approvedOutreachCount} approved of ${analyticsQuery.data.actionableCount} ready`
              : "Goal: 30% or more"}
          </div>
        </div>
      </section>

      <LiquidSegmentedControl
        ariaLabel="Filter sales gaps"
        value={filter}
        onChange={setFilter}
        options={[
          { id: "all", label: "All" },
          { id: "high", label: "Best chances" },
          { id: "blocked", label: "Urgent issue" },
          { id: "contested", label: "Needs review" },
        ]}
      />

      {query.isLoading ? (
        <div className="glass-card p-6 text-sm text-[var(--color-text-secondary)]" role="status">
          Loading sales gaps…
        </div>
      ) : query.isError ? (
        <div
          className="glass-card p-6 text-sm text-[var(--color-status-danger)] space-y-2"
          role="alert"
        >
          <p className="font-medium">Could not load sales gaps.</p>
          <p className="text-xs text-[var(--color-text-secondary)]">
            {query.error instanceof Error ? query.error.message : "Something went wrong."}
          </p>
        </div>
      ) : rows.length === 0 ? (
        <div className="glass-card p-6 text-sm text-[var(--color-text-secondary)]">
          No accounts match this filter.
        </div>
      ) : (
        <div className="glass-card overflow-x-auto">
          <table className="w-full text-left border-collapse min-w-[760px]">
            <caption className="sr-only">
              Sales gaps, missing roles, and next steps for each account
            </caption>
            <thead className="border-b border-[var(--color-border-subtle)] text-xs text-[var(--color-text-secondary)]">
              <tr>
                <th scope="col" className="py-3 px-4 font-medium">Account</th>
                <th scope="col" className="py-3 px-3 font-medium">Gap score</th>
                <th scope="col" className="py-3 px-3 font-medium">Missing people</th>
                <th scope="col" className="py-3 px-3 font-medium">Missing facts</th>
                <th scope="col" className="py-3 px-3 font-medium">Branches</th>
                <th scope="col" className="py-3 px-4 font-medium">Next step</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--color-border-subtle)] text-sm">
              {rows.map((row) => (
                <tr key={row.accountId} className="align-top hover:bg-[var(--color-surface-subtle)]/50">
                  <td className="py-3.5 px-4">
                    <Link
                      href={`/accounts/${row.accountId}`}
                      className="font-medium text-[var(--color-text-primary)] hover:underline focus-visible:outline-2 focus-visible:outline-[var(--color-border-focus)]"
                    >
                      {row.accountName}
                    </Link>
                    <div className="text-xs text-[var(--color-text-secondary)] mt-0.5">
                      {row.commercialGroup} · {row.region}
                    </div>
                    <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
                      <EpistemicBadge kind={row.epistemic} />
                      {row.blockedByFire && (
                        <span className="inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] bg-[var(--color-status-danger-bg)] text-[var(--color-status-danger)] font-medium">
                          <AlertOctagon className="w-3 h-3" strokeWidth={1.5} />
                          Urgent issue
                        </span>
                      )}
                      {row.contested && (
                        <span className="inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] bg-[var(--color-status-warning-bg)] text-[var(--color-status-warning)] font-medium">
                          <ShieldAlert className="w-3 h-3" strokeWidth={1.5} />
                          Needs review
                        </span>
                      )}
                    </div>
                  </td>
                  <td className="py-3.5 px-3 font-mono tabular-nums text-xs">
                    {Math.round(row.whitespaceScore * 100)}%
                  </td>
                  <td className="py-3.5 px-3 text-xs text-[var(--color-text-secondary)]">
                    {row.missingBuyingCommittee.length > 0
                      ? row.missingBuyingCommittee.join(", ")
                      : "Complete"}
                  </td>
                  <td className="py-3.5 px-3 text-xs text-[var(--color-text-secondary)]">
                    {row.missingCategories.length > 0
                      ? row.missingCategories.join(", ")
                      : "None"}
                  </td>
                  <td className="py-3.5 px-3 font-mono tabular-nums text-xs">
                    {row.siblingUnits}
                  </td>
                  <td className="py-3.5 px-4 text-xs text-[var(--color-text-primary)] max-w-[280px]">
                    {row.recommendedPlay}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

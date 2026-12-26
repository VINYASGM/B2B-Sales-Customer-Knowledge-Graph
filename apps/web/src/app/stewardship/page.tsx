"use client";

import React from "react";
import { AlertTriangle, CheckCircle2, GitMerge, GitPullRequest, ShieldCheck } from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import { DATA_HEALTH_GAUGES } from "@/data/fixtures";

export default function StewardshipWorkbenchPage() {
  const { matches, flags, adjudicateMatch, resolveFlag } = useAppStore();

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-white">RevOps Stewardship Workbench</h1>
        <p className="mt-1 text-sm text-white/80 max-w-[68ch]">
          Reversible entity merge/split adjudication, Flag-and-Log resolution queue, and continuous Data-Health gauges.
        </p>
      </div>

      {/* 5 Data-Health Gauges */}
      <section aria-labelledby="health-gauges-heading" className="space-y-3">
        <h2 id="health-gauges-heading">5 Continuous Data-Health Gauges</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          {DATA_HEALTH_GAUGES.map((g) => (
            <div key={g.id} className="glass-card p-4 space-y-1">
              <div className="text-xs text-[var(--color-text-secondary)]">{g.label}</div>
              <div className="text-2xl kpi-number">{g.value}</div>
              <div
                className={`text-xs font-mono ${
                  g.healthy
                    ? "text-[var(--color-status-observed)]"
                    : "text-[var(--color-status-warning)]"
                }`}
              >
                Target {g.target}
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Possible Match Merge/Split Workbench */}
      <section aria-labelledby="matches-heading" className="space-y-3">
        <h2 id="matches-heading">Possible Match Queue (Reversible Merge / Split)</h2>
        <div className="space-y-4">
          {matches.map((m) => (
            <article key={m.id} className="glass-card p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="glass-pill text-xs font-mono px-2.5 py-0.5">
                    Splink Score {(m.confidence * 100).toFixed(0)}%
                  </span>
                  <span className="text-xs text-[var(--color-text-secondary)]">{m.reason}</span>
                </div>
                {m.status !== "pending" && (
                  <span className="inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-medium bg-[var(--color-status-observed-bg)] text-[var(--color-status-observed)]">
                    <CheckCircle2 className="w-3.5 h-3.5" strokeWidth={1.5} />
                    <span>{m.status === "merged" ? "Merged (Reversible)" : "Split & Rollup Invalidated"}</span>
                  </span>
                )}
              </div>

              {m.sharedEmailWarning && (
                <div className="p-3 rounded-2xl bg-[var(--color-status-warning-bg)] text-[var(--color-status-warning)] text-xs font-medium flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4 shrink-0" strokeWidth={1.5} />
                  <span>{m.sharedEmailWarning}</span>
                </div>
              )}

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                {[
                  { side: "Left (Survivorship Winner)", data: m.left },
                  { side: "Right (Candidate Record)", data: m.right },
                ].map((col) => (
                  <div
                    key={col.side}
                    className="p-4 rounded-2xl border border-[var(--color-border-subtle)] bg-[var(--color-surface-recessed)] space-y-1.5"
                  >
                    <div className="text-[11px] font-medium uppercase tracking-wide text-[var(--color-text-secondary)]">
                      {col.side}
                    </div>
                    <div className="text-sm font-medium">{col.data.name}</div>
                    <div className="font-mono">PAN: {col.data.pan}</div>
                    <div className="font-mono">GSTIN: {col.data.gstin}</div>
                    <div>
                      {col.data.city} · <span className="font-mono">{col.data.email}</span>
                    </div>
                    <div className="text-[var(--color-text-secondary)]">Source: {col.data.source}</div>
                  </div>
                ))}
              </div>

              {m.status === "pending" && (
                <div className="flex flex-wrap items-center gap-3 pt-1">
                  <button
                    type="button"
                    onClick={() => adjudicateMatch(m.id, "merged")}
                    className="min-h-[44px] px-5 inline-flex items-center gap-1.5 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-xs font-medium hover:opacity-90"
                  >
                    <GitMerge className="w-4 h-4" strokeWidth={1.5} />
                    <span>Approve Merge</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => adjudicateMatch(m.id, "split")}
                    className="min-h-[44px] px-5 glass-pill inline-flex items-center gap-1.5 text-xs font-medium hover:bg-[var(--color-surface-raised)]"
                  >
                    <GitPullRequest className="w-4 h-4" strokeWidth={1.5} />
                    <span>Split & Invalidate Rollup</span>
                  </button>
                </div>
              )}
            </article>
          ))}
        </div>
      </section>

      {/* Flag-and-Log Queue */}
      <section aria-labelledby="flags-heading" className="space-y-3">
        <h2 id="flags-heading">Frontline Flag-and-Log Queue</h2>
        <div className="glass-card divide-y divide-[var(--color-border-subtle)] overflow-hidden">
          {flags.map((f) => (
            <div key={f.id} className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-sm font-medium">{f.accountName}</span>
                  <span className="glass-pill text-xs px-2.5 py-0.5">{f.claimLabel}</span>
                </div>
                <p className="text-sm text-[var(--color-text-secondary)]">{f.note}</p>
                <div className="text-xs font-mono text-[var(--color-text-secondary)]">
                  Reported by {f.reportedBy} on {f.reportedAt}
                </div>
              </div>
              {f.status === "open" ? (
                <button
                  type="button"
                  onClick={() => resolveFlag(f.id)}
                  className="min-h-[44px] px-4 glass-pill inline-flex items-center gap-1.5 text-xs font-medium hover:bg-[var(--color-surface-raised)] shrink-0"
                >
                  <ShieldCheck className="w-4 h-4" strokeWidth={1.5} />
                  <span>Mark Resolved</span>
                </button>
              ) : (
                <span className="text-xs font-medium text-[var(--color-status-observed)] shrink-0">
                  Resolved
                </span>
              )}
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

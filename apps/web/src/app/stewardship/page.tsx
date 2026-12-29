"use client";

import React from "react";
import { AlertTriangle, CheckCircle2, GitMerge, GitPullRequest, RotateCcw, ShieldCheck } from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import { WriteBackPlansPanel } from "@/components/WriteBackPlansPanel";

export default function StewardshipWorkbenchPage() {
  const {
    matches,
    flags,
    healthGauges,
    auditEvents,
    adjudicateMatch,
    rollbackMatch,
    resolveFlag,
  } = useAppStore();

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-[var(--color-text-primary)]">Fix data</h1>
        <p className="mt-1 text-sm text-[var(--color-text-secondary)] max-w-[68ch]">
          Review possible duplicates, fix reported issues, check data health, and see past changes. You can undo any merge.
        </p>
      </div>

      {/* 5 Data-Health Gauges */}
      <section aria-labelledby="health-gauges-heading" className="space-y-3">
        <h2 id="health-gauges-heading">Data health</h2>
        {healthGauges.length === 0 ? (
          <div className="glass-card p-6 text-sm text-[var(--color-text-secondary)]">
            Loading data health…
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
            {healthGauges.map((g) => (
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
                  Goal {g.target}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Possible Match Merge/Split Workbench */}
      <section aria-labelledby="matches-heading" className="space-y-3">
        <h2 id="matches-heading">Possible duplicates</h2>
        {matches.length === 0 ? (
          <div className="glass-card p-6 text-sm text-[var(--color-text-secondary)]">
            No possible duplicates to check.
          </div>
        ) : (
          <div className="space-y-4">
            {matches.map((m) => (
              <article key={m.id} className="glass-card p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="glass-pill text-xs font-mono px-2.5 py-0.5">
                      Match score {(m.confidence * 100).toFixed(0)}%
                    </span>
                    <span className="text-xs text-[var(--color-text-secondary)]">{m.reason}</span>
                  </div>
                  {m.status !== "pending" && (
                    <div className="flex items-center gap-2">
                      <span className="inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-medium bg-[var(--color-status-observed-bg)] text-[var(--color-status-observed)]">
                        <CheckCircle2 className="w-3.5 h-3.5" strokeWidth={1.5} />
                        <span>{m.status === "merged" ? "Combined (can undo)" : "Kept separate"}</span>
                      </span>
                      <button
                        type="button"
                        onClick={() => rollbackMatch(m.id)}
                        className="min-h-[36px] px-3.5 glass-pill inline-flex items-center gap-1.5 text-xs font-medium hover:bg-[var(--color-surface-raised)]"
                      >
                        <RotateCcw className="w-3.5 h-3.5" strokeWidth={1.5} />
                        <span>Undo</span>
                      </button>
                    </div>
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
                    { side: "Main record to keep", data: m.left },
                    { side: "Other record", data: m.right },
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
                      <span>Combine records</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => adjudicateMatch(m.id, "split")}
                      className="min-h-[44px] px-5 glass-pill inline-flex items-center gap-1.5 text-xs font-medium hover:bg-[var(--color-surface-raised)]"
                    >
                      <GitPullRequest className="w-4 h-4" strokeWidth={1.5} />
                      <span>Keep separate</span>
                    </button>
                  </div>
                )}
              </article>
            ))}
          </div>
        )}
      </section>

      {/* Flag-and-Log Queue */}
      <section aria-labelledby="flags-heading" className="space-y-3">
        <h2 id="flags-heading">Reported issues</h2>
        {flags.length === 0 ? (
          <div className="glass-card p-6 text-sm text-[var(--color-text-secondary)]">
            No open issues right now.
          </div>
        ) : (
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
                    Reported by {f.reportedBy} · {f.reportedAt}
                  </div>
                </div>
                {f.status === "open" ? (
                  <button
                    type="button"
                    onClick={() => resolveFlag(f.id)}
                    className="min-h-[44px] px-4 glass-pill inline-flex items-center gap-1.5 text-xs font-medium hover:bg-[var(--color-surface-raised)] shrink-0"
                  >
                    <ShieldCheck className="w-4 h-4" strokeWidth={1.5} />
                    <span>Mark done</span>
                  </button>
                ) : (
                  <span className="text-xs font-medium text-[var(--color-status-observed)] shrink-0">
                    Done
                  </span>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Audit History */}
      <WriteBackPlansPanel />

      <section aria-labelledby="audit-heading" className="space-y-3">
        <h2 id="audit-heading">Change history</h2>
        {auditEvents.length === 0 ? (
          <div className="glass-card p-6 text-sm text-[var(--color-text-secondary)]">
            No changes yet. Imports, merges, undos, and fixed issues show up here.
          </div>
        ) : (
          <div className="glass-card overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead className="bg-[var(--color-surface-subtle)] border-b border-[var(--color-border-subtle)]">
                <tr>
                  <th scope="col" className="px-4 py-2.5 font-medium">When</th>
                  <th scope="col" className="px-4 py-2.5 font-medium">Action</th>
                  <th scope="col" className="px-4 py-2.5 font-medium">Item</th>
                  <th scope="col" className="px-4 py-2.5 font-medium">By</th>
                  <th scope="col" className="px-4 py-2.5 font-medium">Result</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--color-border-subtle)]">
                {auditEvents.map((ev) => (
                  <tr key={ev.eventId}>
                    <td className="px-4 py-2.5 font-mono text-[var(--color-text-secondary)]">{ev.timestamp.slice(0, 19).replace("T", " ")}</td>
                    <td className="px-4 py-2.5 font-mono font-medium">{ev.action}</td>
                    <td className="px-4 py-2.5 font-mono">{ev.resource}</td>
                    <td className="px-4 py-2.5">{ev.actorSubjectId}</td>
                    <td className="px-4 py-2.5 font-mono">{ev.outcome}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}

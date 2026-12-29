"use client";

import React, { useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  GitMerge,
  GitPullRequest,
  RotateCcw,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import { WriteBackPlansPanel } from "@/components/WriteBackPlansPanel";

export default function StewardshipWorkbenchPage() {
  const {
    matches,
    flags,
    healthGauges,
    auditEvents,
    dismissedMatchIds,
    dismissedFlagIds,
    adjudicateMatch,
    rollbackMatch,
    resolveFlag,
    clearCompletedMatches,
    clearResolvedFlags,
  } = useAppStore();
  const [auditOpen, setAuditOpen] = useState(false);
  const [visibleAuditCount, setVisibleAuditCount] = useState(5);

  const visibleMatches = matches.filter((m) => !dismissedMatchIds.includes(m.id));
  const completedMatchCount = visibleMatches.filter((m) => m.status !== "pending").length;
  const visibleFlags = flags.filter((f) => !dismissedFlagIds.includes(f.id));
  const resolvedFlagCount = visibleFlags.filter((f) => f.status !== "open").length;
  const totalCompletedCount = completedMatchCount + resolvedFlagCount;

  const visibleAuditEvents = auditEvents.slice(0, visibleAuditCount);
  const remainingAuditCount = Math.max(0, auditEvents.length - visibleAuditEvents.length);

  return (
    <div className="space-y-6">
      <header className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div>
          <h1 className="text-[var(--color-text-primary)]">Fix data</h1>
          <p className="mt-1 text-sm text-[var(--color-text-secondary)] max-w-[68ch]">
            Review possible duplicates, fix reported issues, check data health, and see past changes. You can undo any merge.
          </p>
        </div>
        {totalCompletedCount > 0 && (
          <button
            type="button"
            onClick={() => {
              clearCompletedMatches();
              clearResolvedFlags();
            }}
            className="min-h-[36px] px-3.5 btn-secondary inline-flex items-center gap-1.5 text-[13px] shrink-0 self-start sm:self-auto"
          >
            <Trash2 className="w-3.5 h-3.5" strokeWidth={1.6} />
            <span>Clear finished ({totalCompletedCount})</span>
          </button>
        )}
      </header>

      {/* 5 Data-Health Gauges */}
      <section aria-labelledby="health-gauges-heading" className="space-y-3">
        <h2 id="health-gauges-heading" className="text-[16px] font-semibold">Data health</h2>
        {healthGauges.length === 0 ? (
          <div className="glass-card p-6 text-sm text-[var(--color-text-secondary)]">
            Loading data health…
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
            {healthGauges.map((g) => (
              <div key={g.id} className="glass-card p-4 flex flex-col justify-between gap-1.5">
                <div className="text-[13px] text-[var(--color-text-secondary)]">{g.label}</div>
                <div className="text-[26px] leading-tight kpi-number">{g.value}</div>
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
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 id="matches-heading" className="text-[16px] font-semibold">Possible duplicates</h2>
          {completedMatchCount > 0 && (
            <button
              type="button"
              onClick={clearCompletedMatches}
              className="min-h-[34px] px-3 btn-secondary inline-flex items-center gap-1.5 text-[13px]"
            >
              <Trash2 className="w-3.5 h-3.5" strokeWidth={1.6} />
              <span>Clear completed ({completedMatchCount})</span>
            </button>
          )}
        </div>
        {visibleMatches.length === 0 ? (
          <div className="glass-card p-6 text-sm text-[var(--color-text-secondary)]">
            {matches.length === 0
              ? "No possible duplicates to check."
              : "All reviewed duplicates have been cleared from this section."}
          </div>
        ) : (
          <div className="space-y-4">
            {visibleMatches.map((m) => (
              <article key={m.id} className="glass-card overflow-hidden">
                <div className="px-5 py-3.5 border-b border-[var(--color-border-subtle)] bg-[var(--color-surface-subtle)] flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2.5">
                    <span className="px-2.5 py-0.5 rounded-md bg-[var(--color-surface-raised)] border border-[var(--color-border-frosted)] text-xs font-mono font-medium">
                      Match {(m.confidence * 100).toFixed(0)}%
                    </span>
                    <span className="text-[13px] text-[var(--color-text-secondary)]">{m.reason}</span>
                  </div>
                  {m.status !== "pending" && (
                    <div className="flex items-center gap-2">
                      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-md text-xs font-medium bg-[var(--color-status-observed-bg)] text-[var(--color-status-observed)]">
                        <CheckCircle2 className="w-3.5 h-3.5" strokeWidth={1.6} />
                        <span>{m.status === "merged" ? "Combined (can undo)" : "Kept separate"}</span>
                      </span>
                      <button
                        type="button"
                        onClick={() => rollbackMatch(m.id)}
                        className="min-h-[32px] px-3 btn-secondary inline-flex items-center gap-1.5 text-xs"
                      >
                        <RotateCcw className="w-3.5 h-3.5" strokeWidth={1.5} />
                        <span>Undo</span>
                      </button>
                    </div>
                  )}
                </div>

                <div className="p-5 space-y-4">
                  {m.sharedEmailWarning && (
                    <div className="p-3 rounded-lg bg-[var(--color-status-warning-bg)] border border-[var(--color-status-warning)]/25 text-[var(--color-status-warning)] text-[13px] font-medium flex items-center gap-2">
                      <AlertTriangle className="w-4 h-4 shrink-0" strokeWidth={1.6} />
                      <span>{m.sharedEmailWarning}</span>
                    </div>
                  )}
                  <div className="flex flex-wrap gap-1.5 text-[11.5px] font-mono">
                    <span className="px-2 py-0.5 rounded bg-[var(--color-surface-subtle)] border border-[var(--color-border-frosted)]">
                      {m.sharedEmailWarning ? "shared email guarded" : "corporate email/domain"}
                    </span>
                    <span className="px-2 py-0.5 rounded bg-[var(--color-surface-subtle)] border border-[var(--color-border-frosted)]">
                      {m.reason.toLowerCase().includes("ip")
                        ? "shared IP / NAT supernode ignored"
                        : "shared IP / NAT guard active"}
                    </span>
                    <span className="px-2 py-0.5 rounded bg-[var(--color-surface-subtle)] border border-[var(--color-border-frosted)]">
                      {m.reason.toLowerCase().includes("pin")
                        ? "PIN-only match capped"
                        : "statutory PAN/GSTIN weighted"}
                    </span>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-[13px]">
                    {[
                      { side: "Main record to keep", data: m.left },
                      { side: "Other record", data: m.right },
                    ].map((col) => (
                      <div
                        key={col.side}
                        className="p-4 rounded-lg border border-[var(--color-border-subtle)] bg-[var(--color-surface-recessed)] space-y-2"
                      >
                        <div className="text-[13px] font-medium text-[var(--color-text-secondary)]">
                          {col.side}
                        </div>
                        <div className="text-[16px] font-semibold text-[var(--color-text-primary)]">{col.data.name}</div>
                        <dl className="grid grid-cols-[76px_1fr] gap-y-1.5 text-[13.5px] pt-1">
                          <dt className="text-[var(--color-text-secondary)]">PAN</dt>
                          <dd className="font-mono">{col.data.pan}</dd>
                          <dt className="text-[var(--color-text-secondary)]">GSTIN</dt>
                          <dd className="font-mono">{col.data.gstin}</dd>
                          <dt className="text-[var(--color-text-secondary)]">City</dt>
                          <dd>{col.data.city}</dd>
                          <dt className="text-[var(--color-text-secondary)]">Email</dt>
                          <dd className="font-mono truncate">{col.data.email}</dd>
                          <dt className="text-[var(--color-text-secondary)]">Source</dt>
                          <dd className="text-[var(--color-text-secondary)]">{col.data.source}</dd>
                        </dl>
                      </div>
                    ))}
                  </div>
                </div>

                {m.status === "pending" && (
                  <div className="px-5 py-3.5 border-t border-[var(--color-border-subtle)] bg-[var(--color-surface-recessed)]/60 flex flex-wrap items-center justify-end gap-2.5">
                    <button
                      type="button"
                      onClick={() => adjudicateMatch(m.id, "split")}
                      className="min-h-[38px] px-4 btn-secondary inline-flex items-center gap-1.5 text-[13px]"
                    >
                      <GitPullRequest className="w-4 h-4" strokeWidth={1.5} />
                      <span>Keep separate</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => adjudicateMatch(m.id, "merged")}
                      className="min-h-[38px] px-4 btn-primary inline-flex items-center gap-1.5 text-[13px]"
                    >
                      <GitMerge className="w-4 h-4" strokeWidth={1.5} />
                      <span>Combine records</span>
                    </button>
                  </div>
                )}
              </article>
            ))}
          </div>
        )}
      </section>

      {/* Flag-and-Log Queue */}
      <section aria-labelledby="flags-heading" className="glass-card overflow-hidden">
        <div className="px-5 py-3.5 border-b border-[var(--color-border-subtle)] flex flex-wrap items-center justify-between gap-2">
          <h2 id="flags-heading" className="text-[16px] font-semibold">Reported issues</h2>
          <div className="flex items-center gap-3">
            {resolvedFlagCount > 0 && (
              <button
                type="button"
                onClick={clearResolvedFlags}
                className="min-h-[32px] px-3 btn-secondary inline-flex items-center gap-1.5 text-[12px]"
              >
                <Trash2 className="w-3.5 h-3.5" strokeWidth={1.6} />
                <span>Clear done ({resolvedFlagCount})</span>
              </button>
            )}
            <span className="text-xs text-[var(--color-text-secondary)] tabular-nums">{visibleFlags.length} items</span>
          </div>
        </div>
        {visibleFlags.length === 0 ? (
          <div className="p-6 text-sm text-[var(--color-text-secondary)]">
            {flags.length === 0
              ? "No open issues right now."
              : "All finished issues have been cleared from this section."}
          </div>
        ) : (
          <div className="divide-y divide-[var(--color-border-subtle)]">
            {visibleFlags.map((f) => (
              <div key={f.id} className="px-5 py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:bg-[var(--color-surface-recessed)]/60">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-[14px] font-medium">{f.accountName}</span>
                    <span className="px-2 py-0.5 rounded-md bg-[var(--color-surface-subtle)] border border-[var(--color-border-frosted)] text-xs">{f.claimLabel}</span>
                  </div>
                  <p className="text-sm text-[var(--color-text-secondary)]">{f.note}</p>
                  <div className="text-[13px] font-mono text-[var(--color-text-secondary)]">
                    Reported by {f.reportedBy} · {f.reportedAt}
                  </div>
                </div>
                {f.status === "open" ? (
                  <button
                    type="button"
                    onClick={() => resolveFlag(f.id)}
                    className="min-h-[36px] px-3.5 btn-secondary inline-flex items-center gap-1.5 text-[13px] shrink-0"
                  >
                    <ShieldCheck className="w-4 h-4" strokeWidth={1.5} />
                    <span>Mark done</span>
                  </button>
                ) : (
                  <span className="text-xs font-medium px-2.5 py-1 rounded-md bg-[var(--color-status-observed-bg)] text-[var(--color-status-observed)] shrink-0">
                    Done
                  </span>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      <WriteBackPlansPanel />

      {/* Collapsible Audit History Dropdown (5 events at a time) */}
      <section aria-labelledby="audit-heading" className="glass-card overflow-hidden">
        <button
          type="button"
          aria-expanded={auditOpen}
          aria-controls="audit-history-panel"
          onClick={() => setAuditOpen((open) => !open)}
          className="w-full px-5 py-3.5 flex items-center justify-between gap-2 text-left hover:bg-[var(--color-surface-recessed)]/60 transition-colors cursor-pointer"
        >
          <span className="inline-flex items-center gap-2">
            {auditOpen ? (
              <ChevronDown className="w-4 h-4 text-[var(--color-text-secondary)] shrink-0" strokeWidth={1.7} />
            ) : (
              <ChevronRight className="w-4 h-4 text-[var(--color-text-secondary)] shrink-0" strokeWidth={1.7} />
            )}
            <h2 id="audit-heading" className="text-[16px] font-semibold text-[var(--color-text-primary)]">
              Change history
            </h2>
          </span>
          <span className="text-[13px] text-[var(--color-text-secondary)] tabular-nums">
            {auditEvents.length} {auditEvents.length === 1 ? "event" : "events"} · {auditOpen ? "Hide" : "Show"}
          </span>
        </button>

        {auditOpen && (
          <div id="audit-history-panel" className="border-t border-[var(--color-border-subtle)]">
            {auditEvents.length === 0 ? (
              <div className="p-6 text-sm text-[var(--color-text-secondary)]">
                No changes yet. Imports, merges, undos, and fixed issues show up here.
              </div>
            ) : (
              <>
                <div className="overflow-x-auto lg:overflow-x-visible">
                  <table className="w-full text-left border-collapse text-[14px]">
                    <thead className="bg-[var(--color-surface-subtle)] border-b border-[var(--color-border-subtle)] text-[13px] text-[var(--color-text-secondary)]">
                      <tr>
                        <th scope="col" className="px-5 py-3 font-medium">When</th>
                        <th scope="col" className="px-4 py-3 font-medium">Action</th>
                        <th scope="col" className="px-4 py-3 font-medium">Item</th>
                        <th scope="col" className="px-4 py-3 font-medium">By</th>
                        <th scope="col" className="px-5 py-3 font-medium">Result</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[var(--color-border-subtle)]">
                      {visibleAuditEvents.map((ev) => {
                        const shortActor =
                          ev.actorSubjectId.length > 20
                            ? `${ev.actorSubjectId.slice(0, 8)}…${ev.actorSubjectId.slice(-4)}`
                            : ev.actorSubjectId;
                        return (
                          <tr key={ev.eventId} className="hover:bg-[var(--color-surface-recessed)]">
                            <td className="px-5 py-3 font-mono text-[13px] text-[var(--color-text-secondary)] whitespace-nowrap">
                              {ev.timestamp.slice(0, 19).replace("T", " ")}
                            </td>
                            <td className="px-4 py-3 font-mono font-medium text-[13px]">{ev.action}</td>
                            <td className="px-4 py-3 font-mono text-[13px]">{ev.resource}</td>
                            <td className="px-4 py-3 font-mono text-[13px]" title={ev.actorSubjectId}>
                              {shortActor}
                            </td>
                            <td className="px-5 py-3 font-mono text-[13px]">{ev.outcome}</td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>

                <div className="px-5 py-3 border-t border-[var(--color-border-subtle)] bg-[var(--color-surface-recessed)]/60 flex flex-wrap items-center justify-between gap-2 text-[13px]">
                  <span className="text-[var(--color-text-secondary)] tabular-nums">
                    Showing {visibleAuditEvents.length} of {auditEvents.length} events
                  </span>
                  <div className="flex items-center gap-2">
                    {visibleAuditCount > 5 && (
                      <button
                        type="button"
                        onClick={() => setVisibleAuditCount(5)}
                        className="min-h-[34px] px-3 btn-secondary text-[13px]"
                      >
                        Show less
                      </button>
                    )}
                    {remainingAuditCount > 0 && (
                      <button
                        type="button"
                        onClick={() => setVisibleAuditCount((count) => count + 5)}
                        className="min-h-[34px] px-4 btn-primary text-[13px]"
                      >
                        Show more ({Math.min(5, remainingAuditCount)} more)
                      </button>
                    )}
                  </div>
                </div>
              </>
            )}
          </div>
        )}
      </section>
    </div>
  );
}

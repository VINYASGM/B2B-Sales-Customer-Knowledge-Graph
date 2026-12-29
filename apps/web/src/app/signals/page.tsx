"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { AlertOctagon, CheckCircle2, Send, ShieldAlert, Trash2 } from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import { EpistemicBadge } from "@/components/EpistemicBadge";
import { LiquidSegmentedControl } from "@/components/LiquidSegmentedControl";
import { DecisionCalibrationPanel } from "@/components/DecisionCalibrationPanel";
import type { SignalItem } from "@/types/domain";

type SignalFilter = "all" | "actionable" | "paused";

export default function SignalsTriagePage() {
  const {
    api,
    signals,
    approvedDraftIds,
    dismissedSignalIds,
    approveDraft,
    dismissSignal,
    clearApprovedSignals,
  } = useAppStore();
  const [filter, setFilter] = useState<SignalFilter>("all");
  const inferredQuery = useQuery({
    queryKey: ["signals-inferred"],
    queryFn: ({ signal }) => api.listInferredSignals(signal),
  });
  const inferredItems = inferredQuery.data ?? [];

  const isSignalApproved = (sig: SignalItem) =>
    approvedDraftIds.includes(sig.id) || approvedDraftIds.includes(sig.accountId);

  const undismissedSignals = useMemo(
    () => signals.filter((s) => !dismissedSignalIds.includes(s.id)),
    [signals, dismissedSignalIds]
  );

  const visibleSignals = useMemo(() => {
    return undismissedSignals.filter((s) => {
      if (filter === "actionable") return s.actionable;
      if (filter === "paused") return s.suppressedByFire || s.suppressedByDpdp;
      return true;
    });
  }, [undismissedSignals, filter]);

  const approvedSignals = undismissedSignals.filter(
    (s) => approvedDraftIds.includes(s.id) || approvedDraftIds.includes(s.accountId)
  );

  const actionablePct =
    undismissedSignals.length === 0
      ? 0
      : Math.round(
          (undismissedSignals.filter((s) => s.actionable).length / undismissedSignals.length) * 100
        );

  return (
    <div className="space-y-5">
      <header className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-[var(--color-text-primary)]">Alerts</h1>
          <p className="mt-1 text-sm text-[var(--color-text-secondary)] max-w-[68ch]">
            We check for urgent issues and do-not-contact rules before you approve any email.
          </p>
        </div>
        <div className="px-3.5 py-2 rounded-lg bg-[var(--color-surface-raised)] border border-[var(--color-border-frosted)] text-[13px] tabular-nums text-[var(--color-text-secondary)] shrink-0">
          Ready to act: <strong className="font-semibold text-[var(--color-text-primary)]">{actionablePct}%</strong> <span className="text-xs">(goal: 30%+)</span>
        </div>
      </header>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <LiquidSegmentedControl
          ariaLabel="Filter alerts"
          size="sm"
          value={filter}
          onChange={setFilter}
          options={[
            { id: "all", label: "All" },
            { id: "actionable", label: "Ready now" },
            { id: "paused", label: "Paused" },
          ]}
        />
        <div className="flex items-center gap-3">
          {approvedSignals.length > 0 && (
            <button
              type="button"
              onClick={() => clearApprovedSignals(approvedSignals.map((s) => s.id))}
              className="min-h-[34px] px-3 btn-secondary inline-flex items-center gap-1.5 text-[13px]"
            >
              <Trash2 className="w-3.5 h-3.5" strokeWidth={1.6} />
              <span>Clear approved ({approvedSignals.length})</span>
            </button>
          )}
          <span className="text-xs text-[var(--color-text-secondary)] tabular-nums">
            {visibleSignals.length} {visibleSignals.length === 1 ? "alert" : "alerts"}
          </span>
        </div>
      </div>

      <div className="space-y-3">
        {visibleSignals.length === 0 ? (
          <div className="glass-card p-6 text-sm text-[var(--color-text-secondary)] text-center">
            {undismissedSignals.length === 0
              ? "All alerts have been cleared from this section."
              : "No alerts match this filter."}
          </div>
        ) : visibleSignals.map((sig) => {
          const isApproved = isSignalApproved(sig);
          return (
            <article
              key={sig.id}
              className="glass-card p-5 grid grid-cols-1 lg:grid-cols-[minmax(0,1fr)_270px] gap-4 items-start"
            >
              <div className="min-w-0 space-y-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="px-2.5 py-0.5 rounded-md bg-[var(--color-surface-subtle)] border border-[var(--color-border-frosted)] text-[13px] font-medium">
                    {sig.bucket}
                  </span>
                  <EpistemicBadge kind={sig.epistemic} />
                  <span className="text-[13px] font-mono text-[var(--color-text-secondary)]">
                    {sig.detectedAt}
                  </span>
                </div>

                <div>
                  <h2 className="text-[17px] font-semibold text-[var(--color-text-primary)]">{sig.title}</h2>
                  <p className="text-[15px] text-[var(--color-text-secondary)] mt-1 leading-relaxed">
                    {sig.recommendedAction}
                  </p>
                </div>

                <div className="text-[13px] font-mono text-[var(--color-text-secondary)] flex flex-wrap gap-x-2 gap-y-1">
                  <span>Source: {sig.provenanceSummary}</span>
                  <span>·</span>
                  <span>Owner: {sig.owner}</span>
                </div>
              </div>

              <div className="lg:pl-5 lg:border-l border-[var(--color-border-subtle)] space-y-2.5 flex flex-col justify-between">
                <Link
                  href={`/accounts/${sig.accountId}`}
                  className="min-h-[36px] px-3 btn-secondary inline-flex items-center justify-between gap-2 text-[13px]"
                >
                  <span className="truncate">Open {sig.accountName}</span>
                  <span aria-hidden="true">→</span>
                </Link>

                {isApproved ? (
                  <div className="space-y-2">
                    <div className="p-3 rounded-lg bg-[var(--color-status-observed-bg)] border border-[var(--color-status-observed)]/25 text-[var(--color-status-observed)] text-xs font-medium flex items-start gap-2">
                      <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" strokeWidth={1.6} />
                      <span>Approved ({sig.draftSubject || sig.accountName}).</span>
                    </div>
                    <button
                      type="button"
                      onClick={() => dismissSignal(sig.id)}
                      className="min-h-[34px] w-full px-3 btn-secondary inline-flex items-center justify-center gap-1.5 text-[13px]"
                    >
                      <Trash2 className="w-3.5 h-3.5" strokeWidth={1.6} />
                      <span>Clear</span>
                    </button>
                  </div>
                ) : sig.suppressedByDpdp ? (
                  <div className="p-3 rounded-lg bg-[var(--color-status-danger-bg)] border border-[var(--color-status-danger)]/25 text-[var(--color-status-danger)] text-xs font-medium flex items-start gap-2">
                    <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" strokeWidth={1.6} />
                    <span>{sig.suppressionReason || "Blocked by privacy opt-out."}</span>
                  </div>
                ) : sig.suppressedByFire ? (
                  <div className="space-y-2">
                    <div className="p-3 rounded-lg bg-[var(--color-status-danger-bg)] border border-[var(--color-status-danger)]/25 text-[var(--color-status-danger)] text-xs font-medium flex items-start gap-2">
                      <AlertOctagon className="w-4 h-4 shrink-0 mt-0.5" strokeWidth={1.6} />
                      <span>{sig.suppressionReason}</span>
                    </div>
                    <button
                      type="button"
                      onClick={() => approveDraft(sig.id)}
                      className="min-h-[36px] w-full px-3 btn-secondary inline-flex items-center justify-center gap-1.5 text-[13px]"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5" strokeWidth={1.6} />
                      <span>Acknowledge &amp; approve</span>
                    </button>
                  </div>
                ) : (
                  <div className="space-y-2">
                    <div className="text-[13px] text-[var(--color-text-secondary)]">
                      <span className="font-medium text-[var(--color-text-primary)]">Draft: </span>
                      {sig.draftSubject}
                    </div>
                    <button
                      type="button"
                      onClick={() => approveDraft(sig.id)}
                      className="min-h-[38px] w-full px-4 btn-primary inline-flex items-center justify-center gap-1.5 text-[13px]"
                    >
                      <Send className="w-3.5 h-3.5" strokeWidth={1.6} />
                      <span>Approve draft</span>
                    </button>
                  </div>
                )}
              </div>
            </article>
          );
        })}
      </div>

      {inferredItems.length > 0 && (
        <section aria-labelledby="inferred-signals-heading" className="glass-card p-5 space-y-3">
          <h2 id="inferred-signals-heading" className="text-[16px] font-semibold">
            Inferred buying stages &amp; next needs
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {inferredItems.slice(0, 6).map((inf) => (
              <article
                key={inf.accountId}
                className="p-3.5 rounded-lg bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)] text-xs space-y-1.5"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <Link href={`/accounts/${inf.accountId}`} className="font-semibold text-[13.5px] hover:underline">
                    {inf.accountName}
                  </Link>
                  <span className="px-2 py-0.5 rounded bg-[var(--color-surface-subtle)] border border-[var(--color-border-frosted)] font-mono">
                    {inf.buyingStage}
                  </span>
                </div>
                <p className="text-[var(--color-text-secondary)]">{inf.projectActivity}</p>
                <div className="font-mono text-[var(--color-text-secondary)]">
                  Evidence: {inf.evidencePillarsUsed.join(" + ") || "baseline"}
                  {inf.degraded ? " · degraded source penalty active" : ""}
                </div>
              </article>
            ))}
          </div>
        </section>
      )}

      <DecisionCalibrationPanel />
    </div>
  );
}

"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import { AlertOctagon, CheckCircle2, Send } from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import { EpistemicBadge } from "@/components/EpistemicBadge";
import { LiquidSegmentedControl } from "@/components/LiquidSegmentedControl";
import { DecisionCalibrationPanel } from "@/components/DecisionCalibrationPanel";

type SignalFilter = "all" | "actionable" | "paused";

export default function SignalsTriagePage() {
  const { signals, approvedDraftIds, approveDraft } = useAppStore();
  const [filter, setFilter] = useState<SignalFilter>("all");

  const visibleSignals = useMemo(() => {
    return signals.filter((s) => {
      if (filter === "actionable") return s.actionable;
      if (filter === "paused") return s.suppressedByFire || s.suppressedByDpdp;
      return true;
    });
  }, [signals, filter]);

  const actionablePct = Math.round(
    (signals.filter((s) => s.actionable).length / Math.max(1, signals.length)) * 100
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-white">Alerts</h1>
          <p className="mt-1 text-sm text-white/80 max-w-[68ch]">
            We check for urgent issues and do-not-contact rules before you approve any email.
          </p>
        </div>
        <div className="glass-pill px-4 py-2 text-xs font-mono tabular-nums text-[var(--color-text-primary)]">
          Ready to act: <strong className="font-medium">{actionablePct}%</strong> (goal: 30% or more)
        </div>
      </div>

      <LiquidSegmentedControl
        ariaLabel="Filter alerts"
        value={filter}
        onChange={setFilter}
        options={[
          { id: "all", label: "All" },
          { id: "actionable", label: "Ready now" },
          { id: "paused", label: "Paused" },
        ]}
      />

      <div className="space-y-4">
        {visibleSignals.map((sig) => {
          const isApproved = approvedDraftIds.includes(sig.id);
          return (
            <article key={sig.id} className="glass-card p-5 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="glass-pill text-xs px-2.5 py-0.5 font-medium">
                    {sig.bucket}
                  </span>
                  <EpistemicBadge kind={sig.epistemic} />
                  <span className="text-xs font-mono text-[var(--color-text-secondary)]">
                    {sig.detectedAt}
                  </span>
                </div>
                <Link
                  href={`/accounts/${sig.accountId}`}
                  className="glass-pill px-3 py-1 text-xs font-medium text-[var(--color-text-primary)]"
                >
                  Open {sig.accountName} →
                </Link>
              </div>

              <div>
                <h2 className="text-base font-medium">{sig.title}</h2>
                <p className="text-sm text-[var(--color-text-secondary)] mt-1">
                  {sig.recommendedAction}
                </p>
                <p className="text-xs font-mono text-[var(--color-text-secondary)] mt-1">
                  Source: {sig.provenanceSummary} · Owner: {sig.owner}
                </p>
              </div>

              {sig.suppressedByFire ? (
                <div className="p-3 rounded-2xl bg-[var(--color-status-danger-bg)] text-[var(--color-status-danger)] text-xs font-medium flex items-center gap-2">
                  <AlertOctagon className="w-4 h-4 shrink-0" strokeWidth={1.5} />
                  <span>{sig.suppressionReason}</span>
                </div>
              ) : isApproved ? (
                <div className="p-3 rounded-2xl bg-[var(--color-status-observed-bg)] text-[var(--color-status-observed)] text-xs font-medium flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 shrink-0" strokeWidth={1.5} />
                  <span>Draft approved. Ready for you to send ({sig.draftSubject}).</span>
                </div>
              ) : (
                <div className="pt-3 border-t border-[var(--color-border-subtle)] flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div className="text-xs text-[var(--color-text-secondary)] min-w-0">
                    <span className="font-medium text-[var(--color-text-primary)]">
                      Draft email (needs your OK):{" "}
                    </span>
                    <span className="truncate">{sig.draftSubject}</span>
                  </div>
                  <button
                    type="button"
                    onClick={() => approveDraft(sig.id)}
                    className="min-h-[44px] px-5 inline-flex items-center justify-center gap-1.5 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-xs font-medium shrink-0 hover:opacity-90"
                  >
                    <Send className="w-3.5 h-3.5" strokeWidth={1.5} />
                    <span>Approve draft</span>
                  </button>
                </div>
              )}
            </article>
          );
        })}
      </div>

      <DecisionCalibrationPanel />
    </div>
  );
}

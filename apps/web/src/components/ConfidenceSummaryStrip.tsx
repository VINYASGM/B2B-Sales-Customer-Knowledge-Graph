"use client";

import React from "react";
import { AlertTriangle, Clock, Flame, Sparkles } from "lucide-react";
import type { ConfidenceFilterBucket, ConfidenceSummary } from "@/types/domain";
import { formatPct, getBucketMeta } from "@/lib/graph/confidence";

interface ConfidenceSummaryStripProps {
  summary: ConfidenceSummary;
  activeBucket: ConfidenceFilterBucket;
  onBucketChange: (next: ConfidenceFilterBucket) => void;
  totalNodes: number;
  visibleNodes: number;
}

export function ConfidenceSummaryStrip({
  summary,
  activeBucket,
  onBucketChange,
  totalNodes,
  visibleNodes,
}: ConfidenceSummaryStripProps) {
  const denom = Math.max(1, summary.totalScored);
  const lowTotal = summary.veryLowCount + summary.lowCount;
  const aiTotal = summary.aiInferenceCount;

  const segments: Array<{
    id: ConfidenceFilterBucket;
    count: number;
    label: string;
    metaBucket: "very_low" | "low" | "moderate" | "high" | "verified";
  }> = [
    { id: "low", count: summary.veryLowCount, label: "<60%", metaBucket: "very_low" },
    { id: "low", count: summary.lowCount, label: "60–74%", metaBucket: "low" },
    { id: "moderate", count: summary.moderateCount, label: "75–84%", metaBucket: "moderate" },
    { id: "high", count: summary.highCount, label: "85–94%", metaBucket: "high" },
    { id: "verified", count: summary.verifiedCount, label: "95–100%", metaBucket: "verified" },
  ];

  const toggle = (target: ConfidenceFilterBucket) => {
    onBucketChange(activeBucket === target ? "all" : target);
  };

  return (
    <section
      aria-label="Graph confidence summary"
      className="glass-card p-4 space-y-3.5"
    >
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="p-3 rounded-2xl bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)] min-w-0">
          <div className="text-xs text-[var(--color-text-secondary)]">Average confidence</div>
          <div className="mt-1 text-2xl kpi-number text-[var(--color-text-primary)]">
            {summary.totalScored > 0 ? formatPct(summary.avgConfidence) : "—"}
          </div>
          <div className="text-[11px] font-mono text-[var(--color-text-muted)] tabular-nums">
            {visibleNodes} of {totalNodes} nodes shown
          </div>
        </div>

        <button
          type="button"
          aria-pressed={activeBucket === "low"}
          onClick={() => toggle("low")}
          className={`p-3 rounded-2xl border text-left min-w-0 transition-colors ${
            activeBucket === "low"
              ? "border-[var(--color-heat-1-border)] bg-[var(--color-heat-1-bg)] text-[var(--color-heat-1-ink)]"
              : "bg-[var(--color-surface-recessed)] border-[var(--color-border-subtle)] hover:border-[var(--color-border-strong)]"
          }`}
        >
          <div className="text-xs opacity-90">Needs attention (&lt;75%)</div>
          <div className="mt-1 text-2xl kpi-number">{lowTotal}</div>
          <div className="text-[11px] font-mono opacity-80 tabular-nums">
            {summary.veryLowCount} critical · {summary.lowCount} low
          </div>
        </button>

        <button
          type="button"
          aria-pressed={activeBucket === "conflict" || activeBucket === "fire"}
          onClick={() => toggle("conflict")}
          className={`p-3 rounded-2xl border text-left min-w-0 transition-colors ${
            activeBucket === "conflict"
              ? "border-[var(--color-heat-conflict-border)] bg-[var(--color-heat-conflict-bg)] text-[var(--color-heat-conflict-ink)]"
              : "bg-[var(--color-surface-recessed)] border-[var(--color-border-subtle)] hover:border-[var(--color-border-strong)]"
          }`}
        >
          <div className="text-xs opacity-90">Conflicts &amp; P1 fires</div>
          <div className="mt-1 text-2xl kpi-number">
            {summary.conflictCount + summary.fireCount}
          </div>
          <div className="text-[11px] font-mono opacity-80 tabular-nums">
            {summary.conflictCount} conflict · {summary.fireCount} fire
          </div>
        </button>

        <button
          type="button"
          aria-pressed={activeBucket === "ai"}
          onClick={() => toggle("ai")}
          className={`p-3 rounded-2xl border text-left min-w-0 transition-colors ${
            activeBucket === "ai"
              ? "border-[var(--color-heat-2-border)] bg-[var(--color-heat-2-bg)] text-[var(--color-heat-2-ink)]"
              : "bg-[var(--color-surface-recessed)] border-[var(--color-border-subtle)] hover:border-[var(--color-border-strong)]"
          }`}
        >
          <div className="text-xs opacity-90">AI guesses &amp; stale</div>
          <div className="mt-1 text-2xl kpi-number">{aiTotal}</div>
          <div className="text-[11px] font-mono opacity-80 tabular-nums">
            {summary.staleCount} stale (&gt;90d)
          </div>
        </button>
      </div>

      {/* Interactive 5-Bucket Confidence Distribution Bar */}
      <div className="space-y-2">
        <div
          role="group"
          aria-label="Filter by confidence band"
          className="flex h-3 w-full rounded-full overflow-hidden border border-[var(--color-border-frosted)] bg-[var(--color-surface-recessed)]"
        >
          {segments.map((seg) => {
            if (seg.count === 0) return null;
            const meta = getBucketMeta(seg.metaBucket);
            const widthPct = Math.max(2, (seg.count / denom) * 100);
            const active = activeBucket === seg.id;
            return (
              <button
                key={seg.metaBucket}
                type="button"
                aria-label={`Filter ${seg.label}: ${seg.count} nodes`}
                aria-pressed={active}
                title={`${seg.label}: ${seg.count} nodes`}
                onClick={() => toggle(seg.id)}
                className="h-full border-r last:border-r-0 border-[var(--color-surface-raised)] focus-visible:outline-2 focus-visible:outline-[var(--color-action-primary)]"
                style={{
                  width: `${widthPct}%`,
                  backgroundColor: meta.bgVar,
                  boxShadow: active ? `inset 0 0 0 2px ${meta.borderVar}` : undefined,
                }}
              />
            );
          })}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
          <div className="flex flex-wrap items-center gap-1.5">
            {(
              [
                { id: "all", label: "All", count: totalNodes, icon: null },
                { id: "verified", label: "95–100%", count: summary.verifiedCount, icon: null },
                { id: "high", label: "85–94%", count: summary.highCount, icon: null },
                { id: "moderate", label: "75–84%", count: summary.moderateCount, icon: null },
                { id: "low", label: "<75%", count: lowTotal, icon: null },
                {
                  id: "conflict",
                  label: "Conflicts",
                  count: summary.conflictCount,
                  icon: <AlertTriangle className="w-3 h-3" strokeWidth={1.5} aria-hidden="true" />,
                },
                {
                  id: "fire",
                  label: "P1 fire",
                  count: summary.fireCount,
                  icon: <Flame className="w-3 h-3" strokeWidth={1.5} aria-hidden="true" />,
                },
                {
                  id: "stale",
                  label: "Stale >90d",
                  count: summary.staleCount,
                  icon: <Clock className="w-3 h-3" strokeWidth={1.5} aria-hidden="true" />,
                },
                {
                  id: "ai",
                  label: "AI guess",
                  count: aiTotal,
                  icon: <Sparkles className="w-3 h-3" strokeWidth={1.5} aria-hidden="true" />,
                },
              ] as const
            ).map((chip) => {
              const active = activeBucket === chip.id;
              return (
                <button
                  key={chip.id}
                  type="button"
                  aria-pressed={active}
                  onClick={() => onBucketChange(active && chip.id !== "all" ? "all" : chip.id)}
                  className={`min-h-[34px] px-2.5 rounded-full inline-flex items-center gap-1.5 text-[11px] font-medium border tabular-nums ${
                    active
                      ? "bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] border-[var(--color-action-primary)]"
                      : "glass-pill text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)]"
                  }`}
                >
                  {chip.icon}
                  <span>{chip.label}</span>
                  <span className="font-mono opacity-85">{chip.count}</span>
                </button>
              );
            })}
          </div>
          {activeBucket !== "all" && (
            <button
              type="button"
              onClick={() => onBucketChange("all")}
              className="text-[11px] font-medium underline text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)]"
            >
              Clear band filter
            </button>
          )}
        </div>
      </div>
    </section>
  );
}

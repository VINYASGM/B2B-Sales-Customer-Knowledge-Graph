"use client";

import React, { useMemo, useState } from "react";
import { FileSearch } from "lucide-react";
import type {
  BiTemporalDiffSummary,
  TimelineEvent,
  TimelineMilestone,
} from "@/types/domain";
import { EpistemicBadge } from "@/components/EpistemicBadge";
import { LiquidSegmentedControl } from "@/components/LiquidSegmentedControl";
import { BiTemporalControlBar } from "@/components/BiTemporalControlBar";

interface AccountTimelineProps {
  events: TimelineEvent[];
  asOf: string | null;
  systemAsOf: string | null;
  onAsOfChange: (next: string | null) => void;
  onSystemAsOfChange: (next: string | null) => void;
  milestones?: TimelineMilestone[];
  diffSummary?: BiTemporalDiffSummary | null;
  onInspectProvenance: (provenanceId: string, label: string) => void;
}

const CATEGORIES = ["All", "Commercial", "Support", "Statutory", "Stewardship"] as const;

const CATEGORY_LABELS: Record<(typeof CATEGORIES)[number], string> = {
  All: "All",
  Commercial: "Sales",
  Support: "Support",
  Statutory: "Legal / Tax",
  Stewardship: "Data fixes",
};

export function AccountTimeline({
  events,
  asOf,
  systemAsOf,
  onAsOfChange,
  onSystemAsOfChange,
  milestones = [],
  diffSummary = null,
  onInspectProvenance,
}: AccountTimelineProps) {
  const [category, setCategory] = useState<(typeof CATEGORIES)[number]>("All");

  const visibleEvents = useMemo(() => {
    return events.filter((ev) => (category === "All" ? true : ev.category === category));
  }, [events, category]);

  return (
    <div className="space-y-4">
      <BiTemporalControlBar
        asOf={asOf}
        systemAsOf={systemAsOf}
        onAsOfChange={onAsOfChange}
        onSystemAsOfChange={onSystemAsOfChange}
        milestones={milestones}
        diffSummary={diffSummary}
        compact
      />

      <div className="glass-card p-3.5 flex flex-wrap items-center justify-between gap-3">
        <LiquidSegmentedControl
          ariaLabel="Filter history"
          size="sm"
          value={category}
          onChange={setCategory}
          options={CATEGORIES.map((c) => ({ id: c, label: CATEGORY_LABELS[c] }))}
        />
        <span className="text-xs font-mono text-[var(--color-text-muted)] tabular-nums">
          {visibleEvents.length} events shown
        </span>
      </div>

      {visibleEvents.length === 0 ? (
        <div className="glass-card p-8 text-center text-sm text-[var(--color-text-secondary)]">
          No history records match the active time-travel date and category.
        </div>
      ) : (
        <ol className="space-y-3 border-l border-[var(--color-border-strong)] ml-3 pl-5">
          {visibleEvents.map((ev) => (
            <li key={ev.id} className="glass-card p-4 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-xs font-mono text-[var(--color-text-secondary)]">
                    {ev.validFrom ?? ev.date}
                    {ev.validUntil ? ` → ${ev.validUntil}` : ""}
                  </span>
                  <span className="glass-pill text-[11px] px-2.5 py-0.5 font-medium">
                    {CATEGORY_LABELS[ev.category] ?? ev.category}
                  </span>
                  {ev.diffState && ev.diffState !== "unchanged" && (
                    <span className="text-[11px] font-mono px-2 py-0.5 rounded-full bg-[var(--color-surface-elevated)] border border-[var(--color-border-subtle)]">
                      {ev.diffState}
                    </span>
                  )}
                  <EpistemicBadge kind={ev.epistemic} />
                </div>
                <button
                  type="button"
                  onClick={() => onInspectProvenance(ev.provenanceId, ev.title)}
                  className="min-h-[36px] px-3.5 glass-pill inline-flex items-center gap-1.5 text-xs font-medium"
                >
                  <FileSearch className="w-3.5 h-3.5" strokeWidth={1.5} />
                  <span>See proof</span>
                </button>
              </div>
              <h3 className="text-sm font-medium">{ev.title}</h3>
              <p className="text-sm text-[var(--color-text-secondary)]">{ev.summary}</p>
              {ev.ingestedAt && (
                <p className="text-[11px] font-mono text-[var(--color-text-muted)]">
                  Saved on: {ev.ingestedAt}
                </p>
              )}
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}

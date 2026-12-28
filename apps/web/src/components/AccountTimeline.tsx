"use client";

import React, { useMemo, useState } from "react";
import { Calendar, FileSearch } from "lucide-react";
import type { TimelineEvent } from "@/types/domain";
import { EpistemicBadge } from "@/components/EpistemicBadge";
import { LiquidSegmentedControl } from "@/components/LiquidSegmentedControl";

interface AccountTimelineProps {
  events: TimelineEvent[];
  onInspectProvenance: (provenanceId: string, label: string) => void;
}

const CATEGORIES = ["All", "Commercial", "Support", "Statutory", "Stewardship"] as const;

export function AccountTimeline({ events, onInspectProvenance }: AccountTimelineProps) {
  const [category, setCategory] = useState<(typeof CATEGORIES)[number]>("All");
  const maxDate = useMemo(() => {
    const today = new Date().toISOString().slice(0, 10);
    const latestEvent = events.reduce((acc, ev) => (ev.date > acc ? ev.date : acc), today);
    return latestEvent;
  }, [events]);
  const [asOfDate, setAsOfDate] = useState(maxDate);

  const visibleEvents = useMemo(() => {
    return events
      .filter((ev) => ev.date <= asOfDate)
      .filter((ev) => (category === "All" ? true : ev.category === category));
  }, [events, asOfDate, category]);

  return (
    <div className="space-y-4">
      <div className="glass-card p-4 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <LiquidSegmentedControl
          ariaLabel="Timeline category filter"
          size="sm"
          value={category}
          onChange={setCategory}
          options={CATEGORIES.map((c) => ({ id: c, label: c }))}
        />

        <div className="flex items-center gap-2">
          <Calendar className="w-4 h-4 text-[var(--color-text-secondary)]" strokeWidth={1.5} />
          <label htmlFor="as-of-date-input" className="text-xs font-medium">
            As-Of Date:
          </label>
          <input
            id="as-of-date-input"
            type="date"
            value={asOfDate}
            max={maxDate}
            onChange={(e) => setAsOfDate(e.target.value || maxDate)}
            className="min-h-[40px] px-3 glass-input text-xs font-mono"
          />
        </div>
      </div>

      {visibleEvents.length === 0 ? (
        <div className="glass-card p-8 text-center text-sm text-[var(--color-text-secondary)]">
          No recorded events on or before {asOfDate} for category {category}.
        </div>
      ) : (
        <ol className="space-y-3 border-l border-[var(--color-border-strong)] ml-3 pl-5">
          {visibleEvents.map((ev) => (
            <li key={ev.id} className="glass-card p-4 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-xs font-mono text-[var(--color-text-secondary)]">
                    {ev.date}
                  </span>
                  <span className="glass-pill text-[11px] px-2.5 py-0.5 font-medium">
                    {ev.category}
                  </span>
                  <EpistemicBadge kind={ev.epistemic} />
                </div>
                <button
                  type="button"
                  onClick={() => onInspectProvenance(ev.provenanceId, ev.title)}
                  className="min-h-[36px] px-3.5 glass-pill inline-flex items-center gap-1.5 text-xs font-medium hover:bg-[var(--color-surface-raised)]"
                >
                  <FileSearch className="w-3.5 h-3.5" strokeWidth={1.5} />
                  <span>Inspect Source</span>
                </button>
              </div>
              <h3 className="text-sm font-medium">{ev.title}</h3>
              <p className="text-sm text-[var(--color-text-secondary)]">{ev.summary}</p>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}

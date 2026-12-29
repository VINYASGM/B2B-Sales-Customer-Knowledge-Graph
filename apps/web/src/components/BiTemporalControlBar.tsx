"use client";

import React, { useMemo, useState } from "react";
import { Calendar, Clock, RotateCcw } from "lucide-react";
import type { BiTemporalDiffSummary, TimelineMilestone } from "@/types/domain";

interface BiTemporalControlBarProps {
  asOf: string | null;
  systemAsOf: string | null;
  onAsOfChange: (next: string | null) => void;
  onSystemAsOfChange: (next: string | null) => void;
  minDate?: string;
  maxDate?: string;
  milestones?: TimelineMilestone[];
  diffSummary?: BiTemporalDiffSummary | null;
  compact?: boolean;
}

interface GroupedTick {
  date: string;
  pct: number;
  count: number;
  labels: string[];
  kind: "valid" | "recorded";
}

function toMs(iso: string): number {
  return Date.parse(`${iso.slice(0, 10)}T00:00:00Z`);
}

function computeGroupedTicks(
  milestones: TimelineMilestone[],
  kind: "valid" | "recorded",
  minMs: number,
  spanMs: number
): GroupedTick[] {
  const byDate = new Map<string, { count: number; labels: string[] }>();
  for (const ms of milestones) {
    const rawDate = kind === "recorded" ? (ms.ingestedAt ?? (ms.kind === "recorded" ? ms.date : null)) : ms.date;
    if (!rawDate) continue;
    const isMatch =
      kind === "recorded"
        ? ms.kind === "recorded" || Boolean(ms.ingestedAt)
        : ms.kind !== "recorded";
    if (!isMatch) continue;
    const day = rawDate.slice(0, 10);
    const cur = byDate.get(day) ?? { count: 0, labels: [] };
    cur.count += ms.count ?? 1;
    if (cur.labels.length < 3 && !cur.labels.includes(ms.label)) {
      cur.labels.push(ms.label);
    }
    byDate.set(day, cur);
  }

  return Array.from(byDate.entries())
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([date, info]) => {
      const rawPct = spanMs > 0 ? ((toMs(date) - minMs) / spanMs) * 100 : 100;
      return {
        date,
        pct: Math.max(2, Math.min(98, rawPct)),
        count: info.count,
        labels: info.labels,
        kind,
      };
    });
}

function NumberLineTrack({
  id,
  label,
  icon,
  selectedDate,
  onSelectDate,
  ticks,
  axisTicks,
  minDate,
  maxDate,
  accentVar,
  emptyHint,
  onHover,
}: {
  id: string;
  label: string;
  icon: React.ReactNode;
  selectedDate: string;
  onSelectDate: (next: string | null) => void;
  ticks: GroupedTick[];
  axisTicks: Array<{ label: string; pct: number }>;
  minDate: string;
  maxDate: string;
  accentVar: string;
  emptyHint: string;
  onHover: (tick: GroupedTick | null) => void;
}) {
  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <label
          htmlFor={id}
          className="text-[14px] font-medium text-[var(--color-text-primary)] inline-flex items-center gap-1.5"
        >
          {icon}
          <span>{label}</span>
          <span className="text-xs font-mono text-[var(--color-text-muted)] tabular-nums">
            ({ticks.length} {ticks.length === 1 ? "date" : "dates"})
          </span>
        </label>
        <input
          id={id}
          type="date"
          min={minDate}
          max={maxDate}
          value={selectedDate}
          onChange={(e) => onSelectDate(e.target.value || null)}
          className="h-9 px-2.5 glass-input text-[13.5px] font-mono"
        />
      </div>

      {/* Interactive Number-Line Axis */}
      <div className="relative pt-3 pb-6 px-2" role="group" aria-label={`${label} timeline number line`}>
        {/* Main horizontal line */}
        <div
          aria-hidden="true"
          className="h-[2px] w-full rounded-full"
          style={{ backgroundColor: "var(--color-border-strong)" }}
        />

        {/* Year / anchor scale ticks */}
        {axisTicks.map((t) => (
          <div
            key={`${id}-axis-${t.label}`}
            aria-hidden="true"
            className="absolute top-[10px] -translate-x-1/2 flex flex-col items-center pointer-events-none"
            style={{ left: `${t.pct}%` }}
          >
            <span
              className="w-[1px] h-2"
              style={{ backgroundColor: "var(--color-border-strong)" }}
            />
            <span className="mt-1 text-xs font-mono text-[var(--color-text-muted)] tabular-nums whitespace-nowrap">
              {t.label}
            </span>
          </div>
        ))}

        {/* Interactive milestone / data-added markers */}
        {ticks.map((tick) => {
          const isActive = selectedDate === tick.date;
          const sizePx = tick.count >= 5 ? 16 : tick.count >= 2 ? 13 : 11;
          return (
            <button
              key={`${id}-${tick.date}`}
              type="button"
              aria-pressed={isActive}
              aria-label={`${tick.date}: ${tick.labels.join("; ")}`}
              title={`${tick.date} — ${tick.labels.join(" · ")}`}
              onClick={() => onSelectDate(tick.date)}
              onMouseEnter={() => onHover(tick)}
              onFocus={() => onHover(tick)}
              onMouseLeave={() => onHover(null)}
              onBlur={() => onHover(null)}
              className="absolute top-[13px] -translate-x-1/2 -translate-y-1/2 rounded-full transition-transform duration-120 hover:scale-125 focus-visible:scale-125 cursor-pointer"
              style={{
                left: `${tick.pct}%`,
                width: `${sizePx}px`,
                height: `${sizePx}px`,
                backgroundColor: isActive ? accentVar : "var(--color-surface-raised)",
                border: `2.5px solid ${accentVar}`,
                boxShadow: isActive ? `0 0 0 4px var(--color-node-focus-ring)` : "none",
                zIndex: isActive ? 20 : 10,
              }}
            />
          );
        })}

        {ticks.length === 0 && (
          <div className="mt-2 text-xs text-[var(--color-text-muted)]">{emptyHint}</div>
        )}
      </div>
    </div>
  );
}

export function BiTemporalControlBar({
  asOf,
  systemAsOf,
  onAsOfChange,
  onSystemAsOfChange,
  minDate = "2024-02-01",
  maxDate = "2026-12-31",
  milestones = [],
  diffSummary,
  compact = false,
}: BiTemporalControlBarProps) {
  const [hoveredTick, setHoveredTick] = useState<GroupedTick | null>(null);

  const effectiveAsOf = asOf ?? maxDate;
  const effectiveSys = systemAsOf ?? maxDate;
  const isTimeTraveling = Boolean(asOf || systemAsOf);

  // Derive number-line bounds to fit both baseline range and any newly added future/past dates cleanly
  const { rangeMin, rangeMax, minMs, spanMs } = useMemo(() => {
    const dates = [minDate, maxDate];
    for (const ms of milestones) {
      if (ms.date && ms.date.length >= 10) dates.push(ms.date.slice(0, 10));
      if (ms.ingestedAt && ms.ingestedAt.length >= 10) dates.push(ms.ingestedAt.slice(0, 10));
    }
    dates.sort();
    const lo = dates[0];
    const hi = dates[dates.length - 1];
    const loMs = toMs(lo);
    const hiMs = toMs(hi);
    return { rangeMin: lo, rangeMax: hi, minMs: loMs, spanMs: Math.max(86_400_000, hiMs - loMs) };
  }, [minDate, maxDate, milestones]);

  const validTicks = useMemo(
    () => computeGroupedTicks(milestones, "valid", minMs, spanMs),
    [milestones, minMs, spanMs]
  );

  const recordedTicks = useMemo(
    () => computeGroupedTicks(milestones, "recorded", minMs, spanMs),
    [milestones, minMs, spanMs]
  );

  const axisTicks = useMemo(() => {
    const startYear = Number(rangeMin.slice(0, 4));
    const endYear = Number(rangeMax.slice(0, 4));
    const items: Array<{ label: string; pct: number }> = [];
    for (let yr = startYear; yr <= endYear; yr++) {
      const yrIso = `${yr}-01-01`;
      const pct = ((toMs(yrIso) - minMs) / spanMs) * 100;
      if (pct >= 0 && pct <= 92) {
        items.push({ label: String(yr), pct: Math.max(3, pct) });
      }
    }
    items.push({ label: "Latest", pct: 97 });
    return items;
  }, [rangeMin, rangeMax, minMs, spanMs]);

  return (
    <section
      aria-label="Timeline number line controls"
      className={`glass-card ${compact ? "px-5 py-3.5" : "px-5 py-4"} space-y-3`}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
          <span className="text-[14.5px] font-semibold text-[var(--color-text-primary)] inline-flex items-center gap-1.5">
            <Clock className="w-4 h-4 text-[var(--color-accent-teal)]" strokeWidth={1.6} />
            <span>Timeline</span>
          </span>
          <span className="text-[13px] font-mono text-[var(--color-text-muted)] tabular-nums">
            True: {effectiveAsOf} · Saved: {effectiveSys}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {diffSummary && (
            <>
              {diffSummary.added > 0 && (
                <span className="text-[13px] px-2.5 py-0.5 rounded-md bg-[var(--color-status-observed-bg)] text-[var(--color-status-observed)] font-medium tabular-nums">
                  Added {diffSummary.added}
                </span>
              )}
              {diffSummary.modified > 0 && (
                <span className="text-[13px] px-2.5 py-0.5 rounded-md bg-[var(--color-status-inference-bg)] text-[var(--color-status-inference)] font-medium tabular-nums">
                  Modified {diffSummary.modified}
                </span>
              )}
              {diffSummary.superseded > 0 && (
                <span className="text-[13px] px-2.5 py-0.5 rounded-md bg-[var(--color-surface-elevated)] text-[var(--color-text-secondary)] font-medium tabular-nums">
                  Superseded {diffSummary.superseded}
                </span>
              )}
              {diffSummary.disputed > 0 && (
                <span className="text-[13px] px-2.5 py-0.5 rounded-md bg-[var(--color-status-warning-bg)] text-[var(--color-status-warning)] font-medium tabular-nums">
                  Disputed {diffSummary.disputed}
                </span>
              )}
            </>
          )}

          {isTimeTraveling && (
            <button
              type="button"
              onClick={() => {
                onAsOfChange(null);
                onSystemAsOfChange(null);
              }}
              className="min-h-[34px] px-3 btn-secondary inline-flex items-center gap-1.5 text-[13px]"
            >
              <RotateCcw className="w-3.5 h-3.5" strokeWidth={1.6} />
              <span>Jump to Present</span>
            </button>
          )}
        </div>
      </div>

      {/* Dual Number-Line Timelines (No Sliders) */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 pt-2 border-t border-[var(--color-border-subtle)]">
        <NumberLineTrack
          id="valid-time-date"
          label="True date (Events)"
          icon={<Calendar className="w-4 h-4 text-[var(--color-status-observed)]" strokeWidth={1.6} />}
          selectedDate={effectiveAsOf}
          onSelectDate={onAsOfChange}
          ticks={validTicks}
          axisTicks={axisTicks}
          minDate={rangeMin}
          maxDate={rangeMax}
          accentVar="var(--color-status-observed)"
          emptyHint="No dated events found."
          onHover={setHoveredTick}
        />

        <div className="lg:border-l lg:border-[var(--color-border-subtle)] lg:pl-6">
          <NumberLineTrack
            id="system-time-date"
            label="Saved date (Data added)"
            icon={<Clock className="w-4 h-4 text-[var(--color-status-inference)]" strokeWidth={1.6} />}
            selectedDate={effectiveSys}
            onSelectDate={onSystemAsOfChange}
            ticks={recordedTicks}
            axisTicks={axisTicks}
            minDate={rangeMin}
            maxDate={rangeMax}
            accentVar="var(--color-status-inference)"
            emptyHint="No ingestion dates recorded yet."
            onHover={setHoveredTick}
          />
        </div>
      </div>

      {/* Live Inline Readout for Hovered / Focused Marker */}
      <div
        aria-live="polite"
        className="px-3.5 py-2 rounded-lg bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)] text-[13.5px] flex flex-wrap items-center justify-between gap-2 min-h-[38px]"
      >
        {hoveredTick ? (
          <>
            <span className="font-mono font-semibold text-[var(--color-text-primary)] tabular-nums">
              {hoveredTick.date} · {hoveredTick.kind === "recorded" ? "Data added" : "Event"} ({hoveredTick.count})
            </span>
            <span className="text-[var(--color-text-secondary)]">
              {hoveredTick.labels.join(" · ")}
            </span>
          </>
        ) : (
          <span className="text-[var(--color-text-secondary)]">
            Click any dot on the number line to jump to that date. Larger dots mean more records were added on that day.
          </span>
        )}
      </div>
    </section>
  );
}

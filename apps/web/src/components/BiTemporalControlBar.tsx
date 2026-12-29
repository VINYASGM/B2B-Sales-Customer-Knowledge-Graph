"use client";

import React, { useMemo } from "react";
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

function toDayIndex(iso: string, minMs: number): number {
  const ms = Date.parse(`${iso.slice(0, 10)}T00:00:00Z`);
  return Math.max(0, Math.round((ms - minMs) / 86_400_000));
}

function fromDayIndex(idx: number, minMs: number): string {
  const dt = new Date(minMs + idx * 86_400_000);
  return dt.toISOString().slice(0, 10);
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
  const minMs = useMemo(() => Date.parse(`${minDate.slice(0, 10)}T00:00:00Z`), [minDate]);
  const maxDay = useMemo(() => Math.max(1, toDayIndex(maxDate, minMs)), [maxDate, minMs]);

  const effectiveAsOf = asOf ?? maxDate;
  const effectiveSys = systemAsOf ?? maxDate;
  const validDay = Math.min(maxDay, toDayIndex(effectiveAsOf, minMs));
  const sysDay = Math.min(maxDay, toDayIndex(effectiveSys, minMs));
  const isTimeTraveling = Boolean(asOf || systemAsOf);

  const visibleMilestones = useMemo(() => {
    const seen = new Set<string>();
    return milestones
      .filter((m) => {
        if (seen.has(m.date)) return false;
        seen.add(m.date);
        return true;
      })
      .slice(0, 10);
  }, [milestones]);

  return (
    <section
      aria-label="Dual time-travel controls"
      className={`glass-card ${compact ? "p-3.5" : "p-4"} space-y-3`}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-medium text-[var(--color-text-primary)] inline-flex items-center gap-1.5">
            <Clock className="w-3.5 h-3.5 text-[var(--color-action-primary)]" strokeWidth={1.5} />
            <span>Time travel</span>
          </span>
          <span className="text-[11px] font-mono text-[var(--color-text-muted)]">
            as_of={effectiveAsOf} · system_as_of={effectiveSys}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {diffSummary && (
            <>
              {diffSummary.added > 0 && (
                <span className="text-[11px] px-2 py-0.5 rounded-full bg-[var(--color-status-observed-bg)] text-[var(--color-status-observed)] font-medium tabular-nums">
                  Added {diffSummary.added}
                </span>
              )}
              {diffSummary.modified > 0 && (
                <span className="text-[11px] px-2 py-0.5 rounded-full bg-[var(--color-status-inference-bg)] text-[var(--color-status-inference)] font-medium tabular-nums">
                  Modified {diffSummary.modified}
                </span>
              )}
              {diffSummary.superseded > 0 && (
                <span className="text-[11px] px-2 py-0.5 rounded-full bg-[var(--color-surface-elevated)] text-[var(--color-text-secondary)] font-medium tabular-nums">
                  Superseded {diffSummary.superseded}
                </span>
              )}
              {diffSummary.disputed > 0 && (
                <span className="text-[11px] px-2 py-0.5 rounded-full bg-[var(--color-status-warning-bg)] text-[var(--color-status-warning)] font-medium tabular-nums">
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
              className="min-h-[32px] px-3 glass-pill inline-flex items-center gap-1 text-xs font-medium text-[var(--color-text-primary)] hover:bg-[var(--color-surface-interactive)]"
            >
              <RotateCcw className="w-3 h-3" strokeWidth={1.5} />
              <span>Jump to Present</span>
            </button>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {/* Valid Time */}
        <div className="p-3 rounded-2xl bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)] space-y-2">
          <div className="flex items-center justify-between gap-2 text-xs">
            <label htmlFor="valid-time-date" className="font-medium inline-flex items-center gap-1.5">
              <Calendar className="w-3.5 h-3.5 text-[var(--color-status-observed)]" strokeWidth={1.5} />
              <span>True date</span>
              <span className="font-mono text-[11px] text-[var(--color-text-muted)]">(Valid Time)</span>
            </label>
            <input
              id="valid-time-date"
              type="date"
              min={minDate}
              max={maxDate}
              value={effectiveAsOf}
              onChange={(e) => onAsOfChange(e.target.value || null)}
              className="min-h-[32px] px-2 glass-input text-xs font-mono"
            />
          </div>
          <input
            type="range"
            aria-label="True date slider (Valid Time)"
            min={0}
            max={maxDay}
            value={validDay}
            onChange={(e) => onAsOfChange(fromDayIndex(Number(e.target.value), minMs))}
            className="w-full accent-[var(--color-status-observed)] cursor-pointer"
          />
        </div>

        {/* Recorded / System Time */}
        <div className="p-3 rounded-2xl bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)] space-y-2">
          <div className="flex items-center justify-between gap-2 text-xs">
            <label htmlFor="system-time-date" className="font-medium inline-flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5 text-[var(--color-status-inference)]" strokeWidth={1.5} />
              <span>Saved date</span>
              <span className="font-mono text-[11px] text-[var(--color-text-muted)]">(Recorded Time)</span>
            </label>
            <input
              id="system-time-date"
              type="date"
              min={minDate}
              max={maxDate}
              value={effectiveSys}
              onChange={(e) => onSystemAsOfChange(e.target.value || null)}
              className="min-h-[32px] px-2 glass-input text-xs font-mono"
            />
          </div>
          <input
            type="range"
            aria-label="Saved date slider (Recorded Time)"
            min={0}
            max={maxDay}
            value={sysDay}
            onChange={(e) => onSystemAsOfChange(fromDayIndex(Number(e.target.value), minMs))}
            className="w-full accent-[var(--color-status-inference)] cursor-pointer"
          />
        </div>
      </div>

      {visibleMilestones.length > 0 && (
        <div className="flex flex-wrap items-center gap-1.5 pt-0.5">
          <span className="text-[11px] text-[var(--color-text-muted)] mr-1">Milestones:</span>
          {visibleMilestones.map((ms) => (
            <button
              key={ms.id}
              type="button"
              onClick={() => onAsOfChange(ms.date)}
              title={ms.label}
              className={`min-h-[28px] px-2.5 rounded-full text-[11px] font-mono border transition-colors ${
                effectiveAsOf === ms.date
                  ? "bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] border-[var(--color-action-primary)]"
                  : "bg-[var(--color-surface-elevated)] text-[var(--color-text-secondary)] border-[var(--color-border-subtle)] hover:border-[var(--color-border-strong)]"
              }`}
            >
              {ms.date} · {ms.label.slice(0, 22)}
            </button>
          ))}
        </div>
      )}
    </section>
  );
}

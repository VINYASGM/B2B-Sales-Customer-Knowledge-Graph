"use client";

import React, { useMemo, useState } from "react";
import { X } from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";

export function MonochromeTrendCard() {
  const { accounts, matches } = useAppStore();
  const [showCallout, setShowCallout] = useState(true);

  const { coveragePct, points, pendingCount } = useMemo(() => {
    if (accounts.length === 0) {
      return { coveragePct: 0, points: [], pendingCount: 0 };
    }
    const verified = accounts.filter(
      (a) =>
        a.hierarchy.pan &&
        a.hierarchy.pan !== "PENDING" &&
        !a.contestedCluster.isContested
    ).length;
    const pct = (verified / accounts.length) * 100;
    const pending = matches.filter((m) => m.status === "pending").length;

    const pts = accounts.slice(0, 6).map((acc, idx) => {
      const checks = acc.coverageChecks.filter((c) => c.state === "VERIFIED").length;
      const total = Math.max(1, acc.coverageChecks.length);
      const score = Math.round((checks / total) * 100);
      return {
        label: acc.territory ?? `A${idx + 1}`,
        value: Math.max(15, score),
      };
    });

    return { coveragePct: pct, points: pts, pendingCount: pending };
  }, [accounts, matches]);

  const width = 320;
  const height = 74;
  const padX = 18;
  const padY = 12;
  const maxVal = 100;

  const coords = points.map((pt, i) => {
    const denom = Math.max(1, points.length - 1);
    const x =
      points.length === 1
        ? width / 2
        : padX + (i / denom) * (width - padX * 2);
    const y = height - 18 - (pt.value / maxVal) * (height - padY - 18);
    return { ...pt, x, y };
  });

  const linePath = coords
    .map((c, idx) => `${idx === 0 ? "M" : "L"} ${c.x.toFixed(1)} ${c.y.toFixed(1)}`)
    .join(" ");

  const areaPath =
    coords.length > 1
      ? `${linePath} L ${coords[coords.length - 1].x.toFixed(1)} ${
          height - 18
        } L ${coords[0].x.toFixed(1)} ${height - 18} Z`
      : "";

  return (
    <div className="glass-card p-4 flex flex-col justify-between gap-2">
      <div className="flex items-start justify-between gap-2">
        <div>
          <div className="text-[14px] font-medium text-[var(--color-text-secondary)]">
            Checked accounts
          </div>
          <div className="text-[30px] leading-tight kpi-number mt-0.5">
            {accounts.length === 0 ? "—" : `${coveragePct.toFixed(1)}%`}
          </div>
        </div>
        <span className="text-[13px] px-2.5 py-0.5 rounded-md bg-[var(--color-surface-subtle)] border border-[var(--color-border-frosted)] font-medium text-[var(--color-text-secondary)]">
          {accounts.length} {accounts.length === 1 ? "account" : "accounts"}
        </span>
      </div>

      {coords.length === 0 ? (
        <div className="h-[68px] flex items-center justify-center text-xs text-[var(--color-text-secondary)]">
          No accounts added yet.
        </div>
      ) : (
        <svg
          viewBox={`0 0 ${width} ${height}`}
          className="w-full h-[68px] overflow-visible"
          role="img"
          aria-label={`Checked accounts at ${coveragePct.toFixed(1)}%`}
        >
          <defs>
            <pattern
              id="diagonalHatch"
              width="6"
              height="6"
              patternTransform="rotate(45 0 0)"
              patternUnits="userSpaceOnUse"
            >
              <line
                x1="0"
                y1="0"
                x2="0"
                y2="6"
                stroke="var(--color-accent-teal)"
                strokeOpacity="0.14"
                strokeWidth="1.5"
              />
            </pattern>
          </defs>

          {areaPath && <path d={areaPath} fill="url(#diagonalHatch)" />}
          {coords.length > 1 && (
            <path
              d={linePath}
              fill="none"
              stroke="var(--color-accent-mint)"
              strokeWidth="2"
            />
          )}

          {coords.map((c) => (
            <g key={c.label}>
              <circle
                cx={c.x}
                cy={c.y}
                r="3.2"
                fill="var(--color-surface-raised)"
                stroke="var(--color-accent-mint)"
                strokeWidth="2"
              />
              <text
                x={c.x}
                y={height - 2}
                textAnchor="middle"
                fontSize="12"
                fill="var(--color-text-muted)"
              >
                {c.label}
              </text>
            </g>
          ))}
        </svg>
      )}

      {showCallout && accounts.length > 0 && (
        <div className="pt-2 border-t border-[var(--color-border-subtle)] flex items-center justify-between gap-2 text-[13px]">
          <span className="text-[var(--color-text-secondary)]">
            {pendingCount > 0
              ? `${pendingCount} possible duplicate${pendingCount === 1 ? "" : "s"} waiting.`
              : "All accounts look clean."}
          </span>
          <button
            type="button"
            onClick={() => setShowCallout(false)}
            aria-label="Hide note"
            className="w-5 h-5 rounded inline-flex items-center justify-center hover:bg-[var(--color-surface-subtle)] shrink-0"
          >
            <X className="w-3.5 h-3.5" strokeWidth={1.5} />
          </button>
        </div>
      )}
    </div>
  );
}

export function MonochromeBarCard() {
  const { accounts } = useAppStore();

  const { totalUnits, stateBars } = useMemo(() => {
    const counts = new Map<string, number>();
    const seenGstins = new Set<string>();

    for (const acc of accounts) {
      if (acc.hierarchy.gstin && acc.hierarchy.gstin !== "PENDING") {
        seenGstins.add(acc.hierarchy.gstin);
        const st = acc.hierarchy.gstin.slice(0, 2);
        counts.set(`ST-${st}`, (counts.get(`ST-${st}`) ?? 0) + 1);
      }
      for (const node of acc.graphNodes) {
        if (node.tier === "TAX_UNIT" && node.statutoryId && !seenGstins.has(node.statutoryId)) {
          seenGstins.add(node.statutoryId);
          const st = node.stateCode ?? node.statutoryId.slice(0, 2);
          counts.set(`ST-${st}`, (counts.get(`ST-${st}`) ?? 0) + 1);
        }
      }
    }

    const entries = Array.from(counts.entries())
      .sort((a, b) => b[1] - a[1])
      .slice(0, 4);
    const maxCount = Math.max(1, ...entries.map((e) => e[1]));
    const bars = entries.map(([label, count]) => ({
      label,
      count,
      pct: Math.max(20, Math.round((count / maxCount) * 100)),
    }));

    return { totalUnits: seenGstins.size, stateBars: bars };
  }, [accounts]);

  return (
    <div className="glass-card p-4 flex flex-col justify-between gap-2">
      <div className="flex items-start justify-between gap-2">
        <div>
          <div className="text-[14px] font-medium text-[var(--color-text-secondary)]">
            GSTIN branches
          </div>
          <div className="text-[30px] leading-tight kpi-number mt-0.5">{totalUnits}</div>
        </div>
        <span className="text-[13px] px-2.5 py-0.5 rounded-md bg-[var(--color-surface-subtle)] border border-[var(--color-border-frosted)] font-medium text-[var(--color-text-secondary)]">
          {stateBars.length} {stateBars.length === 1 ? "state" : "states"}
        </span>
      </div>

      {stateBars.length === 0 ? (
        <div className="h-[68px] flex items-center justify-center text-xs text-[var(--color-text-secondary)]">
          No GSTIN branches added yet.
        </div>
      ) : (
        <div className="grid grid-cols-4 gap-3 items-end h-[68px]">
          {stateBars.map((item) => (
            <div key={item.label} className="flex flex-col items-center gap-1.5 h-full justify-end">
              <div className="w-3 h-11 rounded-sm bg-[var(--color-surface-subtle)] flex items-end overflow-hidden">
                <div
                  className="w-full rounded-sm bg-[var(--color-accent-teal)]"
                  style={{ height: `${item.pct}%` }}
                />
              </div>
              <span className="text-xs font-mono text-[var(--color-text-muted)] tabular-nums">
                {item.label} ({item.count})
              </span>
            </div>
          ))}
        </div>
      )}

      <div className="pt-2 border-t border-[var(--color-border-subtle)] text-[13px] text-[var(--color-text-secondary)]">
        Distinct state registrations
      </div>
    </div>
  );
}

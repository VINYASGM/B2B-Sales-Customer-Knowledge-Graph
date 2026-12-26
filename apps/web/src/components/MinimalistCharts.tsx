"use client";

import React, { useState } from "react";
import { X } from "lucide-react";

const TREND_POINTS = [
  { label: "W1", value: 64 },
  { label: "W2", value: 71 },
  { label: "W3", value: 68 },
  { label: "W4", value: 79 },
  { label: "W5", value: 84 },
  { label: "W6", value: 91 },
];

const BAR_ITEMS = [
  { label: "MH-27", value: 82 },
  { label: "TN-33", value: 64 },
  { label: "KA-29", value: 58 },
  { label: "GJ-24", value: 42 },
];

export function MonochromeTrendCard() {
  const [showCallout, setShowCallout] = useState(true);

  const width = 320;
  const height = 110;
  const padX = 16;
  const padY = 14;
  const maxVal = 100;

  const coords = TREND_POINTS.map((pt, i) => {
    const x = padX + (i / (TREND_POINTS.length - 1)) * (width - padX * 2);
    const y = height - padY - (pt.value / maxVal) * (height - padY * 2);
    return { ...pt, x, y };
  });

  const linePath = coords
    .map((c, idx) => `${idx === 0 ? "M" : "L"} ${c.x.toFixed(1)} ${c.y.toFixed(1)}`)
    .join(" ");

  const areaPath = `${linePath} L ${coords[coords.length - 1].x.toFixed(1)} ${
    height - padY
  } L ${coords[0].x.toFixed(1)} ${height - padY} Z`;

  return (
    <div className="glass-card p-5 relative space-y-3">
      <div className="flex items-start justify-between gap-2">
        <div>
          <div className="text-xs font-medium text-[var(--color-text-secondary)]">
            Verified Entity Resolution Coverage
          </div>
          <div className="text-3xl kpi-number mt-0.5">91.4%</div>
        </div>
        <span className="glass-pill px-2.5 py-1 text-[11px] font-medium text-[var(--color-text-secondary)]">
          Last 6 Weeks
        </span>
      </div>

      {showCallout && (
        <div className="glass-panel rounded-2xl px-3 py-2 flex items-center justify-between gap-2 text-xs">
          <span className="text-[var(--color-text-primary)]">
            +12.4% deterministic PAN/GSTIN match lift since Tally sync.
          </span>
          <button
            type="button"
            onClick={() => setShowCallout(false)}
            aria-label="Dismiss callout"
            className="w-6 h-6 rounded-full inline-flex items-center justify-center hover:bg-[var(--color-surface-recessed)] shrink-0"
          >
            <X className="w-3.5 h-3.5" strokeWidth={1.5} />
          </button>
        </div>
      )}

      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="w-full h-28 overflow-visible"
        role="img"
        aria-label="Line chart of verified entity resolution coverage rising from 64% to 91%"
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
              stroke="var(--color-action-primary)"
              strokeOpacity="0.18"
              strokeWidth="1.5"
            />
          </pattern>
        </defs>

        <path d={areaPath} fill="url(#diagonalHatch)" />
        <path
          d={linePath}
          fill="none"
          stroke="var(--color-action-primary)"
          strokeWidth="1.5"
        />

        {coords.map((c) => (
          <g key={c.label}>
            <circle
              cx={c.x}
              cy={c.y}
              r="3"
              fill="var(--color-surface-raised)"
              stroke="var(--color-action-primary)"
              strokeWidth="1.5"
            />
            <text
              x={c.x}
              y={height - 1}
              textAnchor="middle"
              fontSize="9"
              fill="var(--color-text-muted)"
            >
              {c.label}
            </text>
          </g>
        ))}
      </svg>
    </div>
  );
}

export function MonochromeBarCard() {
  return (
    <div className="glass-card p-5 space-y-3">
      <div className="flex items-start justify-between gap-2">
        <div>
          <div className="text-xs font-medium text-[var(--color-text-secondary)]">
            Active GSTIN State Units
          </div>
          <div className="text-3xl kpi-number mt-0.5">24</div>
        </div>
        <span className="glass-pill px-2.5 py-1 text-[11px] font-medium text-[var(--color-text-secondary)]">
          4 States
        </span>
      </div>

      <div className="pt-2 grid grid-cols-4 gap-4 items-end h-28">
        {BAR_ITEMS.map((item) => (
          <div key={item.label} className="flex flex-col items-center gap-2 h-full justify-end">
            <div className="w-2.5 h-20 rounded-full bg-[var(--color-surface-recessed)] flex items-end overflow-hidden">
              <div
                className="w-full rounded-full bg-[var(--color-action-primary)]"
                style={{ height: `${item.value}%` }}
              />
            </div>
            <span className="text-[10px] font-mono text-[var(--color-text-muted)]">
              {item.label}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  ChevronDown,
  ChevronRight,
  Clock,
  Flame,
  LayoutList,
  Sparkles,
  Table as TableIcon,
} from "lucide-react";
import type {
  HeatmapAxis,
  HeatmapCell,
  HeatmapModel,
  HeatmapRow,
} from "@/types/domain";
import { formatPct, getBucketMeta } from "@/lib/graph/confidence";
import { LiquidSegmentedControl } from "@/components/LiquidSegmentedControl";

type SortKey = "lowest" | "conflicts" | "name" | "arr";

interface ConfidenceHeatmapProps {
  model: HeatmapModel;
  axis?: HeatmapAxis;
  onAxisChange?: (next: HeatmapAxis) => void;
  selectedCellKey: string | null;
  onSelectCell: (cell: HeatmapCell) => void;
  compact?: boolean;
  hideToolbar?: boolean;
  showDeltas?: boolean;
}

function MeterPips({ bars, color }: { bars: number; color: string }) {
  return (
    <span aria-hidden="true" className="inline-flex items-center gap-0.5">
      {[1, 2, 3, 4, 5].map((idx) => (
        <span
          key={idx}
          className="w-1.5 h-1 rounded-full"
          style={{
            backgroundColor:
              idx <= bars ? color : "color-mix(in srgb, currentColor 22%, transparent)",
          }}
        />
      ))}
    </span>
  );
}

export function ConfidenceHeatmap({
  model,
  axis,
  onAxisChange,
  selectedCellKey,
  onSelectCell,
  compact = false,
  hideToolbar = false,
  showDeltas = true,
}: ConfidenceHeatmapProps) {
  const [sortBy, setSortBy] = useState<SortKey>("lowest");
  const [expandedRowIds, setExpandedRowIds] = useState<Set<string>>(() => new Set());
  const [hoveredCell, setHoveredCell] = useState<HeatmapCell | null>(null);
  const [mobileCards, setMobileCards] = useState(false);
  const [focusedPos, setFocusedPos] = useState<{ r: number; c: number }>({ r: 0, c: 0 });
  const cellRefs = useRef<Record<string, HTMLButtonElement | null>>({});

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setHoveredCell(null);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const sortedRows = useMemo(() => {
    // Hide completely empty / non-visible rows so only active records appear
    const visibleOnly = model.rows.filter((r) =>
      Object.values(r.cells).some((c) => c.itemCount > 0 || c.score !== null)
    );
    const base = visibleOnly.length > 0 ? [...visibleOnly] : [...model.rows];
    base.sort((a, b) => {
      if (sortBy === "name") return a.label.localeCompare(b.label);
      if (sortBy === "conflicts") {
        const diff = b.fireCount * 10 + b.conflictCount - (a.fireCount * 10 + a.conflictCount);
        if (diff !== 0) return diff;
      }
      if (sortBy === "arr") {
        return (b.arrInrLakhs ?? 0) - (a.arrInrLakhs ?? 0);
      }
      const sa = a.overallScore ?? -1;
      const sb = b.overallScore ?? -1;
      if (sa !== sb) return sa - sb;
      return a.label.localeCompare(b.label);
    });
    return base;
  }, [model.rows, sortBy]);

  const flattenedRows = useMemo(() => {
    const out: Array<{ row: HeatmapRow; depth: number }> = [];
    for (const row of sortedRows) {
      out.push({ row, depth: 0 });
      if (expandedRowIds.has(row.id) && row.children) {
        for (const child of row.children) {
          out.push({ row: child, depth: 1 });
        }
      }
    }
    return out;
  }, [sortedRows, expandedRowIds]);

  const toggleExpand = (rowId: string) => {
    setExpandedRowIds((prev) => {
      const next = new Set(prev);
      if (next.has(rowId)) next.delete(rowId);
      else next.add(rowId);
      return next;
    });
  };

  const moveFocus = (r: number, c: number) => {
    const maxR = Math.max(0, flattenedRows.length - 1);
    const maxC = Math.max(0, model.columns.length - 1);
    const nr = Math.max(0, Math.min(maxR, r));
    const nc = Math.max(0, Math.min(maxC, c));
    setFocusedPos({ r: nr, c: nc });
    const targetRow = flattenedRows[nr]?.row;
    const targetCol = model.columns[nc];
    if (targetRow && targetCol) {
      cellRefs.current[`${targetRow.id}::${targetCol.id}`]?.focus();
    }
  };

  if (model.rows.length === 0 || model.columns.length === 0) {
    return (
      <div className="glass-card p-8 text-center text-sm text-[var(--color-text-secondary)]">
        No confidence cells match the current filters. Clear a filter above to see all accounts.
      </div>
    );
  }

  return (
    <section
      aria-label="Confidence heatmap matrix"
      className="glass-card overflow-hidden"
    >
      {!hideToolbar && (
        <div className="p-3.5 border-b border-[var(--color-border-subtle)] flex flex-wrap items-center justify-between gap-2.5">
          <div className="flex flex-wrap items-center gap-2">
            {axis && onAxisChange && (
              <LiquidSegmentedControl
                ariaLabel="Heatmap pivot axis"
                size="sm"
                value={axis}
                onChange={(v) => onAxisChange(v as HeatmapAxis)}
                options={[
                  { id: "dimensions", label: "Trust Dimensions" },
                  { id: "connectors", label: "Connectors" },
                  { id: "tiers", label: "Tiers × Trust" },
                ]}
              />
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Sort heatmap rows"
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as SortKey)}
              className="min-h-[40px] px-3 glass-input text-[13.5px]"
            >
              <option value="lowest">Lowest confidence first</option>
              <option value="conflicts">Most conflicts &amp; fires</option>
              <option value="arr">Yearly sales (High → Low)</option>
              <option value="name">Name (A → Z)</option>
            </select>

            <button
              type="button"
              aria-pressed={mobileCards}
              onClick={() => setMobileCards((v) => !v)}
              className="sm:hidden min-h-[40px] px-3 glass-pill inline-flex items-center gap-1.5 text-[13.5px] font-medium"
            >
              {mobileCards ? (
                <>
                  <TableIcon className="w-3.5 h-3.5" strokeWidth={1.5} aria-hidden="true" />
                  <span>Matrix</span>
                </>
              ) : (
                <>
                  <LayoutList className="w-3.5 h-3.5" strokeWidth={1.5} aria-hidden="true" />
                  <span>Cards</span>
                </>
              )}
            </button>
          </div>
        </div>
      )}

      {/* Compact Legend Strip */}
      {!compact && (
        <div className="px-4 py-2 border-b border-[var(--color-border-subtle)] bg-[var(--color-surface-recessed)] flex flex-wrap items-center justify-between gap-2 text-[13px] text-[var(--color-text-secondary)]">
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
            {(
              [
                "very_low",
                "low",
                "moderate",
                "high",
                "verified",
                "conflict",
                "fire",
                "not_checked",
                "none_found",
              ] as const
            ).map((b) => {
              const m = getBucketMeta(b);
              return (
                <span key={b} className="inline-flex items-center gap-1">
                  <span
                    aria-hidden="true"
                    className={`w-3.5 h-3 rounded border inline-flex items-center justify-center text-xs font-mono ${m.patternClass ?? ""}`}
                    style={{
                      backgroundColor: m.bgVar,
                      borderColor: m.borderVar,
                      color: m.inkVar,
                      borderStyle:
                        b === "conflict"
                          ? "dashed"
                          : b === "not_checked"
                            ? "dotted"
                            : "solid",
                    }}
                  />
                  <span>{m.label.split(" (")[0]}</span>
                </span>
              );
            })}
          </div>
          <span className="font-mono tabular-nums">
            Use arrow keys · Enter inspects
          </span>
        </div>
      )}

      {/* Optional Mobile Card Stack Mode */}
      {mobileCards ? (
        <div className="p-3 space-y-3 sm:hidden">
          {sortedRows.map((row) => (
            <div
              key={row.id}
              className="rounded-2xl border border-[var(--color-border-frosted)] bg-[var(--color-surface-recessed)] p-3 space-y-2.5"
            >
              <div className="flex items-start justify-between gap-2 min-w-0">
                <div className="min-w-0">
                  <div className="text-[13.5px] font-medium truncate">{row.label}</div>
                  {row.subLabel && (
                    <div className="text-[13px] text-[var(--color-text-muted)] truncate">
                      {row.subLabel}
                    </div>
                  )}
                </div>
                <span className="font-mono text-[13.5px] font-semibold tabular-nums shrink-0">
                  {formatPct(row.overallScore)}
                </span>
              </div>
              <div className="grid grid-cols-2 gap-1.5">
                {model.columns.map((col) => {
                  const cell = row.cells[col.id];
                  if (!cell) return null;
                  const meta = getBucketMeta(cell.bucket);
                  return (
                    <button
                      key={cell.key}
                      type="button"
                      onClick={() => onSelectCell(cell)}
                      className={`min-h-[44px] px-2.5 py-1.5 rounded-xl border text-left flex flex-col justify-between gap-0.5 ${meta.patternClass ?? ""}`}
                      style={{
                        backgroundColor: meta.bgVar,
                        color: meta.inkVar,
                        borderColor:
                          selectedCellKey === cell.key ? "var(--color-action-primary)" : meta.borderVar,
                      }}
                    >
                      <span className="text-[13px] opacity-85 truncate">{col.shortLabel}</span>
                      <span className="text-[13.5px] font-mono font-semibold tabular-nums">
                        {meta.glyph} {cell.score !== null ? formatPct(cell.score) : meta.shortLabel}
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </div>
      ) : null}

      {/* Primary Semantic Table Heatmap Matrix */}
      <div className={`overflow-x-auto lg:overflow-x-visible ${mobileCards ? "hidden sm:block" : ""}`}>
        <table
          role="grid"
          aria-label="Account confidence matrix"
          className="w-full text-left border-collapse"
        >
          <thead>
            <tr className="border-b border-[var(--color-border-subtle)] bg-[var(--color-surface-elevated)] text-[13.5px]">
              <th
                scope="col"
                className="sticky left-0 z-20 bg-[var(--color-surface-elevated)] px-3.5 py-3 font-medium min-w-[200px] max-w-[260px] border-r border-[var(--color-border-subtle)]"
              >
                {model.axis === "tiers" ? "Hierarchy Tier" : "Account"}
              </th>
              <th
                scope="col"
                className="px-2.5 py-3 font-medium text-center min-w-[76px] border-r border-[var(--color-border-subtle)]"
              >
                Overall
              </th>
              {model.columns.map((col) => (
                <th
                  key={col.id}
                  scope="col"
                  title={col.description}
                  className="px-2 py-3 font-medium text-center min-w-[92px]"
                >
                  <span className="block truncate">{col.shortLabel}</span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--color-border-subtle)]">
            {flattenedRows.map(({ row, depth }, rIdx) => {
              const overallMeta = getBucketMeta(row.overallBucket);
              const hasChildren = Boolean(row.children && row.children.length > 0 && depth === 0);
              const isExpanded = expandedRowIds.has(row.id);

              return (
                <tr key={row.id} className={depth > 0 ? "bg-[var(--color-surface-recessed)]/55" : ""}>
                  <th
                    scope="row"
                    className={`sticky left-0 z-10 px-3.5 py-2 font-normal border-r border-[var(--color-border-subtle)] min-w-[200px] max-w-[260px] ${
                      depth > 0
                        ? "bg-[var(--color-surface-recessed)] pl-8"
                        : "bg-[var(--color-surface-raised)]"
                    }`}
                  >
                    <div className="flex items-start gap-1.5 min-w-0">
                      {hasChildren && (
                        <button
                          type="button"
                          aria-expanded={isExpanded}
                          aria-label={`${isExpanded ? "Collapse" : "Expand"} nodes for ${row.label}`}
                          onClick={() => toggleExpand(row.id)}
                          className="mt-0.5 w-6 h-6 rounded-md inline-flex items-center justify-center hover:bg-[var(--color-surface-interactive)] shrink-0"
                        >
                          {isExpanded ? (
                            <ChevronDown className="w-3.5 h-3.5" strokeWidth={1.5} aria-hidden="true" />
                          ) : (
                            <ChevronRight className="w-3.5 h-3.5" strokeWidth={1.5} aria-hidden="true" />
                          )}
                        </button>
                      )}
                      <div className="min-w-0 flex-1">
                        <div className={`truncate ${depth > 0 ? "text-[13.5px]" : "text-[13.5px] font-medium"} text-[var(--color-text-primary)]`}>
                          {row.label}
                        </div>
                        {row.subLabel && (
                          <div className="text-[13px] text-[var(--color-text-muted)] truncate">
                            {row.subLabel}
                            {typeof row.arrInrLakhs === "number" && depth === 0 && (
                              <span className="font-mono tabular-nums"> · INR {row.arrInrLakhs.toFixed(1)}L</span>
                            )}
                          </div>
                        )}
                      </div>
                    </div>
                  </th>

                  <td className="px-2 py-1.5 text-center border-r border-[var(--color-border-subtle)]">
                    <div
                      className="mx-auto w-[62px] py-1 px-1.5 rounded-lg border text-[13px] font-mono font-semibold tabular-nums"
                      style={{
                        color: overallMeta.inkVar,
                        backgroundColor: overallMeta.bgVar,
                        borderColor: overallMeta.borderVar,
                      }}
                    >
                      {formatPct(row.overallScore)}
                    </div>
                  </td>

                  {model.columns.map((col, cIdx) => {
                    const cell = row.cells[col.id];
                    if (!cell) return <td key={col.id} className="p-1" />;
                    const meta = getBucketMeta(cell.bucket);
                    const isSelected = selectedCellKey === cell.key;
                    const isRoving = focusedPos.r === rIdx && focusedPos.c === cIdx;
                    const borderStyle =
                      cell.bucket === "conflict"
                        ? "dashed"
                        : cell.bucket === "not_checked"
                          ? "dotted"
                          : "solid";

                    return (
                      <td key={col.id} className="p-1 align-middle">
                        <button
                          ref={(el) => {
                            cellRefs.current[`${row.id}::${col.id}`] = el;
                          }}
                          type="button"
                          tabIndex={isRoving ? 0 : -1}
                          aria-pressed={isSelected}
                          aria-label={`${cell.label}: ${
                            cell.score !== null ? formatPct(cell.score) : meta.label
                          }${cell.conflictCount > 0 ? `, ${cell.conflictCount} conflicts` : ""}${
                            cell.fireCount > 0 ? `, urgent P1 fire` : ""
                          }${cell.aiCount > 0 ? `, ${cell.aiCount} AI guesses` : ""}${
                            cell.staleCount > 0 ? `, ${cell.staleCount} stale` : ""
                          }`}
                          onFocus={() => {
                            setFocusedPos({ r: rIdx, c: cIdx });
                            setHoveredCell(cell);
                          }}
                          onMouseEnter={() => setHoveredCell(cell)}
                          onMouseLeave={() => setHoveredCell((cur) => (cur?.key === cell.key ? null : cur))}
                          onClick={() => onSelectCell(cell)}
                          onKeyDown={(e) => {
                            if (e.key === "ArrowRight") {
                              e.preventDefault();
                              moveFocus(rIdx, cIdx + 1);
                            } else if (e.key === "ArrowLeft") {
                              e.preventDefault();
                              moveFocus(rIdx, cIdx - 1);
                            } else if (e.key === "ArrowDown") {
                              e.preventDefault();
                              moveFocus(rIdx + 1, cIdx);
                            } else if (e.key === "ArrowUp") {
                              e.preventDefault();
                              moveFocus(rIdx - 1, cIdx);
                            } else if (e.key === "Home") {
                              e.preventDefault();
                              moveFocus(rIdx, 0);
                            } else if (e.key === "End") {
                              e.preventDefault();
                              moveFocus(rIdx, model.columns.length - 1);
                            }
                          }}
                          className={`relative w-full ${
                            compact ? "min-h-[44px]" : "min-h-[50px]"
                          } px-2 py-1.5 rounded-lg flex flex-col items-center justify-center gap-1 transition-colors duration-120 focus-visible:outline-2 focus-visible:outline-[var(--color-border-focus)] focus-visible:outline-offset-1 ${
                            meta.patternClass ?? ""
                          }`}
                          style={{
                            color: meta.inkVar,
                            backgroundColor: meta.bgVar,
                            border: `${cell.bucket === "fire" || isSelected ? 2 : 1.5}px ${borderStyle} ${
                              isSelected ? "var(--color-action-primary)" : meta.borderVar
                            }`,
                            boxShadow: isSelected
                              ? "0 0 0 2px var(--color-node-focus-ring)"
                              : undefined,
                          }}
                        >
                          <div className="flex items-center gap-1 text-[13.5px] font-mono font-semibold tabular-nums leading-none">
                            {cell.bucket === "fire" ? (
                              <Flame className="w-3 h-3 shrink-0" strokeWidth={1.75} aria-hidden="true" />
                            ) : cell.bucket === "conflict" ? (
                              <AlertTriangle className="w-3 h-3 shrink-0" strokeWidth={1.75} aria-hidden="true" />
                            ) : (
                              <span aria-hidden="true">{meta.glyph}</span>
                            )}
                            <span>
                              {cell.score !== null ? formatPct(cell.score) : meta.shortLabel}
                            </span>
                          </div>

                          {cell.score !== null ? (
                            <div className="flex items-center gap-1 leading-none">
                              <MeterPips bars={meta.bars} color={meta.inkVar} />
                              {cell.aiCount > 0 && (
                                <Sparkles className="w-2.5 h-2.5 opacity-90" strokeWidth={1.75} aria-hidden="true" />
                              )}
                              {cell.staleCount > 0 && (
                                <Clock className="w-2.5 h-2.5 opacity-90" strokeWidth={1.75} aria-hidden="true" />
                              )}
                            </div>
                          ) : (
                            <span className="text-[13px] leading-none opacity-85">
                              {cell.coverageState === "CHECKED_NONE_FOUND" ? "None found" : "Not checked"}
                            </span>
                          )}

                          {showDeltas && typeof cell.delta === "number" && cell.delta !== 0 && (
                            <span className="absolute top-0.5 right-1 text-[13px] font-mono tabular-nums font-semibold">
                              {cell.delta > 0 ? `+${cell.delta}` : cell.delta}
                            </span>
                          )}
                        </button>
                      </td>
                    );
                  })}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Inline Accessible Detail Readout (Replaces brittle floating hover-only tooltips) */}
      <div
        role="tooltip"
        aria-live="polite"
        className="px-4 py-2.5 border-t border-[var(--color-border-subtle)] bg-[var(--color-surface-recessed)] text-[13.5px] flex flex-wrap items-center justify-between gap-2 min-h-[40px]"
      >
        {hoveredCell ? (
          <>
            <span className="font-medium text-[var(--color-text-primary)] truncate">
              {hoveredCell.label}
            </span>
            <span className="font-mono text-[13px] text-[var(--color-text-secondary)] tabular-nums flex flex-wrap items-center gap-x-2.5 gap-y-0.5">
              <span>Score: {formatPct(hoveredCell.score)}</span>
              <span>Items: {hoveredCell.itemCount}</span>
              {hoveredCell.aiCount > 0 && <span>AI: {hoveredCell.aiCount}</span>}
              {hoveredCell.staleCount > 0 && <span>Stale: {hoveredCell.staleCount}</span>}
              {hoveredCell.conflictCount > 0 && <span>Conflicts: {hoveredCell.conflictCount}</span>}
              {hoveredCell.fireCount > 0 && <span>P1 fire active</span>}
              <span>Click or Enter to inspect</span>
            </span>
          </>
        ) : (
          <span className="text-[var(--color-text-muted)]">
            Hover or focus any cell for item counts, conflicts, and freshness. Click to highlight on graph or inspect proof.
          </span>
        )}
      </div>
    </section>
  );
}

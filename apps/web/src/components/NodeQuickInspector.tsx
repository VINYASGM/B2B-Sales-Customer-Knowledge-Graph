"use client";

import React, { useEffect } from "react";
import {
  AlertTriangle,
  Building2,
  Clock,
  Crosshair,
  Factory,
  FileSearch,
  Flame,
  Landmark,
  Receipt,
  User,
  X,
} from "lucide-react";
import type { GraphEdgeData, GraphNodeData } from "@/types/domain";
import {
  classifyConfidenceBucket,
  formatPct,
  getBucketMeta,
} from "@/lib/graph/confidence";
import { EpistemicBadge } from "@/components/EpistemicBadge";

interface NodeQuickInspectorProps {
  node: GraphNodeData | null;
  edges: GraphEdgeData[];
  allNodes: GraphNodeData[];
  onClose: () => void;
  onFocusNode: (nodeId: string) => void;
  onFocusEgo: (nodeId: string) => void;
  onOpenProof: (node: GraphNodeData) => void;
}

const TIER_LABEL: Record<GraphNodeData["tier"], string> = {
  COMMERCIAL_GROUP: "Group",
  LEGAL_ENTITY: "Company",
  TAX_UNIT: "GSTIN",
  SITE_OR_LAB: "Site / Lab",
  PERSON: "Person",
};

function TierIcon({ tier }: { tier: GraphNodeData["tier"] }) {
  switch (tier) {
    case "COMMERCIAL_GROUP":
      return <Landmark className="w-4 h-4 shrink-0" strokeWidth={1.5} aria-hidden="true" />;
    case "LEGAL_ENTITY":
      return <Building2 className="w-4 h-4 shrink-0" strokeWidth={1.5} aria-hidden="true" />;
    case "TAX_UNIT":
      return <Receipt className="w-4 h-4 shrink-0" strokeWidth={1.5} aria-hidden="true" />;
    case "SITE_OR_LAB":
      return <Factory className="w-4 h-4 shrink-0" strokeWidth={1.5} aria-hidden="true" />;
    case "PERSON":
      return <User className="w-4 h-4 shrink-0" strokeWidth={1.5} aria-hidden="true" />;
  }
}

export function NodeQuickInspector({
  node,
  edges,
  allNodes,
  onClose,
  onFocusNode,
  onFocusEgo,
  onOpenProof,
}: NodeQuickInspectorProps) {
  useEffect(() => {
    if (!node) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [node, onClose]);

  if (!node) return null;

  const hasConflict = Boolean(node.hasConflict || node.contested || node.diffState === "disputed");
  const bucket = classifyConfidenceBucket(node.confidence ?? null, {
    activeFire: Boolean(node.activeFire),
    hasConflict,
  });
  const meta = getBucketMeta(bucket);
  const nodeMap = new Map(allNodes.map((n) => [n.id, n]));
  const neighbors = edges
    .filter((e) => e.source === node.id || e.target === node.id)
    .map((e) => {
      const otherId = e.source === node.id ? e.target : e.source;
      const other = nodeMap.get(otherId);
      if (!other) return null;
      return { edge: e, other };
    })
    .filter((x): x is { edge: GraphEdgeData; other: GraphNodeData } => x !== null)
    .slice(0, 8);

  const scorePct =
    typeof node.confidence === "number"
      ? Math.max(0, Math.min(100, Math.round(node.confidence * 100)))
      : 0;

  return (
    <aside
      aria-label={`Quick inspector for ${node.label}`}
      className="glass-card p-4 space-y-4 min-w-0"
    >
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0 flex items-start gap-2.5">
          <span className="mt-0.5 p-2 rounded-xl bg-[var(--color-surface-elevated)] text-[var(--color-text-primary)]">
            <TierIcon tier={node.tier} />
          </span>
          <div className="min-w-0">
            <div className="text-[11px] text-[var(--color-text-muted)] flex flex-wrap items-center gap-1.5">
              <span>{TIER_LABEL[node.tier]}</span>
              {node.commercialGroup && (
                <>
                  <span aria-hidden="true">·</span>
                  <span className="truncate max-w-[160px]">{node.commercialGroup}</span>
                </>
              )}
            </div>
            <h3 className="text-sm font-medium text-[var(--color-text-primary)] truncate">
              {node.label}
            </h3>
            {(node.statutoryId || node.role) && (
              <div className="text-xs font-mono text-[var(--color-text-secondary)] truncate">
                {node.tier === "PERSON" ? node.role : node.statutoryId}
              </div>
            )}
          </div>
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close quick inspector"
          className="w-9 h-9 rounded-full glass-pill inline-flex items-center justify-center shrink-0"
        >
          <X className="w-4 h-4" strokeWidth={1.5} aria-hidden="true" />
        </button>
      </div>

      {/* Confidence Meter */}
      <div
        className={`rounded-2xl p-3 border space-y-2 ${meta.patternClass ?? ""}`}
        style={{
          backgroundColor: meta.bgVar,
          color: meta.inkVar,
          borderColor: meta.borderVar,
          borderStyle: bucket === "conflict" ? "dashed" : bucket === "not_checked" ? "dotted" : "solid",
        }}
      >
        <div className="flex items-center justify-between gap-2 text-xs">
          <span className="font-medium inline-flex items-center gap-1.5">
            <span aria-hidden="true" className="font-mono font-semibold">{meta.glyph}</span>
            <span>{meta.label}</span>
          </span>
          <span className="font-mono font-semibold tabular-nums">
            {formatPct(node.confidence)}
          </span>
        </div>
        <div
          aria-hidden="true"
          className="h-1.5 w-full rounded-full overflow-hidden"
          style={{ backgroundColor: "color-mix(in srgb, currentColor 20%, transparent)" }}
        >
          <div
            className="h-full rounded-full"
            style={{ width: `${scorePct}%`, backgroundColor: meta.inkVar }}
          />
        </div>
      </div>

      {/* Status & Epistemic Badges */}
      <div className="flex flex-wrap items-center gap-1.5 text-xs">
        <EpistemicBadge kind={node.epistemic ?? "OBSERVED_FACT"} />
        {node.activeFire && (
          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-[var(--color-status-danger-bg)] text-[var(--color-status-danger)] font-medium">
            <Flame className="w-3 h-3" strokeWidth={1.5} aria-hidden="true" />
            <span>Active P1 fire</span>
          </span>
        )}
        {hasConflict && (
          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-[var(--color-status-warning-bg)] text-[var(--color-status-warning)] font-medium">
            <AlertTriangle className="w-3 h-3" strokeWidth={1.5} aria-hidden="true" />
            <span>Conflict</span>
          </span>
        )}
        {node.staleOver90d && (
          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-[var(--color-surface-elevated)] text-[var(--color-text-secondary)]">
            <Clock className="w-3 h-3" strokeWidth={1.5} aria-hidden="true" />
            <span>Stale &gt;90d</span>
          </span>
        )}
        {node.suppressed && (
          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-[var(--color-status-danger-bg)] text-[var(--color-status-danger)]">
            <span>Suppressed</span>
          </span>
        )}
      </div>

      {/* Source Metadata */}
      <dl className="divide-y divide-[var(--color-border-subtle)] border border-[var(--color-border-subtle)] rounded-2xl bg-[var(--color-surface-recessed)] text-xs overflow-hidden">
        <div className="px-3 py-2 flex items-center justify-between gap-2">
          <dt className="text-[var(--color-text-secondary)]">Source</dt>
          <dd className="font-medium truncate max-w-[190px]">
            {node.connector ?? "Graph record"}
          </dd>
        </div>
        {node.sourceLabel && (
          <div className="px-3 py-2 flex items-center justify-between gap-2">
            <dt className="text-[var(--color-text-secondary)]">Record</dt>
            <dd className="font-mono text-[11px] truncate max-w-[190px]">
              {node.sourceLabel}
            </dd>
          </div>
        )}
        <div className="px-3 py-2 flex items-center justify-between gap-2">
          <dt className="text-[var(--color-text-secondary)]">True date</dt>
          <dd className="font-mono text-[11px] tabular-nums">
            {node.validFrom ?? "—"} → {node.validUntil ?? "Now"}
          </dd>
        </div>
        {node.territory && (
          <div className="px-3 py-2 flex items-center justify-between gap-2">
            <dt className="text-[var(--color-text-secondary)]">Territory</dt>
            <dd className="font-mono text-[11px]">{node.territory}</dd>
          </div>
        )}
      </dl>

      {/* 1-Hop Neighbors */}
      {neighbors.length > 0 && (
        <div className="space-y-1.5">
          <div className="text-xs font-medium text-[var(--color-text-secondary)]">
            Connected links ({neighbors.length})
          </div>
          <ul className="flex flex-wrap gap-1.5">
            {neighbors.map(({ edge, other }) => (
              <li key={edge.id}>
                <button
                  type="button"
                  onClick={() => onFocusNode(other.id)}
                  className="min-h-[30px] px-2.5 py-1 rounded-full border border-[var(--color-border-frosted)] bg-[var(--color-surface-elevated)] text-[11px] text-[var(--color-text-primary)] inline-flex items-center gap-1.5 hover:border-[var(--color-border-active)]"
                  title={`${edge.label.replaceAll("_", " ")} (${formatPct(edge.confidence)})`}
                >
                  <span className="truncate max-w-[130px]">{other.label}</span>
                  <span className="font-mono text-[10px] text-[var(--color-text-muted)] tabular-nums">
                    {formatPct(edge.confidence)}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Primary Actions */}
      <div className="flex flex-wrap gap-2 pt-1">
        <button
          type="button"
          onClick={() => onOpenProof(node)}
          className="flex-1 min-h-[42px] px-4 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-xs font-medium inline-flex items-center justify-center gap-1.5"
        >
          <FileSearch className="w-3.5 h-3.5" strokeWidth={1.5} aria-hidden="true" />
          <span>Open proof</span>
        </button>
        <button
          type="button"
          onClick={() => onFocusEgo(node.id)}
          className="min-h-[42px] px-3.5 glass-pill text-xs font-medium inline-flex items-center gap-1.5"
        >
          <Crosshair className="w-3.5 h-3.5" strokeWidth={1.5} aria-hidden="true" />
          <span>Focus 1-hop</span>
        </button>
      </div>
    </aside>
  );
}

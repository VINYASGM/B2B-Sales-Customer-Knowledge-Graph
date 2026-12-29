"use client";

import React, { useMemo } from "react";
import Link from "next/link";
import { AlertTriangle, Flame, RotateCcw } from "lucide-react";
import type { AccountRecord, GraphNodeData } from "@/types/domain";
import {
  classifyConfidenceBucket,
  formatPct,
  getBucketMeta,
} from "@/lib/graph/confidence";

interface HierarchyMatrixHeatmapProps {
  accounts: AccountRecord[];
  totalAccountCount?: number;
  nodes: GraphNodeData[];
  selectedNodeId: string | null;
  onSelectNode: (node: GraphNodeData) => void;
  onJumpLatest?: () => void;
}

function TierHeatCell({
  title,
  subtitle,
  node,
  selected,
  onSelect,
}: {
  title: string;
  subtitle: string;
  node: GraphNodeData | null;
  selected: boolean;
  onSelect: () => void;
}) {
  if (!node) {
    return (
      <td className="p-2 align-middle text-center">
        <span className="text-[13px] text-[var(--color-text-muted)] select-none">—</span>
      </td>
    );
  }

  const hasConflict = Boolean(node.hasConflict || node.contested || node.diffState === "disputed");
  const bucket = classifyConfidenceBucket(node.confidence ?? null, {
    activeFire: Boolean(node.activeFire),
    hasConflict,
  });
  const meta = getBucketMeta(bucket);

  return (
    <td className="p-2 align-top">
      <button
        type="button"
        aria-pressed={selected}
        onClick={onSelect}
        className={`w-full min-h-[76px] px-3 py-2.5 rounded-lg text-left flex flex-col justify-between gap-1.5 transition-colors cursor-pointer ${
          meta.patternClass ?? ""
        }`}
        style={{
          backgroundColor: meta.bgVar,
          color: meta.inkVar,
          border: `${selected || bucket === "fire" ? 2 : 1.5}px ${
            bucket === "conflict" ? "dashed" : bucket === "not_checked" ? "dotted" : "solid"
          } ${selected ? "var(--color-action-primary)" : meta.borderVar}`,
          boxShadow: selected ? "0 0 0 2px var(--color-node-focus-ring)" : undefined,
        }}
      >
        <div className="min-w-0 space-y-0.5">
          <div className="text-[14px] font-semibold leading-snug break-words">
            {title || node.label}
          </div>
          {subtitle && (
            <div className="text-[13px] font-mono opacity-90 break-words">
              {subtitle}
            </div>
          )}
        </div>
        <div className="flex items-center justify-between gap-2 text-xs font-mono font-semibold tabular-nums">
          <span className="inline-flex items-center gap-1">
            {bucket === "fire" ? (
              <Flame className="w-3.5 h-3.5 shrink-0" strokeWidth={1.7} aria-hidden="true" />
            ) : bucket === "conflict" ? (
              <AlertTriangle className="w-3.5 h-3.5 shrink-0" strokeWidth={1.7} aria-hidden="true" />
            ) : (
              <span aria-hidden="true">{meta.glyph}</span>
            )}
            <span>{formatPct(node.confidence)}</span>
          </span>
          <span className="opacity-85">{meta.shortLabel}</span>
        </div>
      </button>
    </td>
  );
}

export function HierarchyMatrixHeatmap({
  accounts,
  totalAccountCount,
  nodes,
  selectedNodeId,
  onSelectNode,
  onJumpLatest,
}: HierarchyMatrixHeatmapProps) {
  // Show ONLY accounts that have at least one visible node for the active timeline / filters.
  const visibleRows = useMemo(() => {
    const nodesByAccount = new Map<string, GraphNodeData[]>();
    const groupNodeByName = new Map<string, GraphNodeData>();
    for (const n of nodes) {
      if (n.accountId) {
        const list = nodesByAccount.get(n.accountId) ?? [];
        list.push(n);
        nodesByAccount.set(n.accountId, list);
      }
      if (n.tier === "COMMERCIAL_GROUP") {
        if (n.commercialGroup && !groupNodeByName.has(n.commercialGroup)) {
          groupNodeByName.set(n.commercialGroup, n);
        }
        if (!groupNodeByName.has(n.label)) {
          groupNodeByName.set(n.label, n);
        }
      }
    }

    return accounts
      .map((acc) => {
        const accNodes = nodesByAccount.get(acc.id) ?? [];
        if (accNodes.length === 0) return null;

        const ownerNode =
          accNodes.find((n) => n.tier === "COMMERCIAL_GROUP") ??
          groupNodeByName.get(acc.hierarchy.commercialGroup) ??
          null;
        const legalNode = accNodes.find((n) => n.tier === "LEGAL_ENTITY") ?? null;
        const taxNodes = accNodes.filter((n) => n.tier === "TAX_UNIT");
        const siteNodes = accNodes.filter((n) => n.tier === "SITE_OR_LAB");

        return {
          account: acc,
          ownerNode,
          legalNode,
          taxNodes,
          siteNodes,
        };
      })
      .filter((r): r is NonNullable<typeof r> => r !== null);
  }, [accounts, nodes]);

  const totalPool = totalAccountCount ?? accounts.length;
  const hiddenCount = Math.max(0, totalPool - visibleRows.length);

  if (visibleRows.length === 0) {
    return (
      <div className="glass-card p-8 text-center space-y-3">
        <p className="text-[15px] font-semibold text-[var(--color-text-primary)]">
          No hierarchy records are visible for this timeline date or filter.
        </p>
        <p className="text-[14px] text-[var(--color-text-secondary)]">
          Jump to the latest date to see all {totalPool} accounts with full 4-tier hierarchy details.
        </p>
        {onJumpLatest && (
          <button
            type="button"
            onClick={onJumpLatest}
            className="min-h-[40px] px-4 btn-primary inline-flex items-center gap-1.5 text-[14px]"
          >
            <RotateCcw className="w-4 h-4" strokeWidth={1.6} />
            <span>Show all dates</span>
          </button>
        )}
      </div>
    );
  }

  return (
    <section
      aria-label="4-tier hierarchy confidence heatmap"
      className="glass-card overflow-hidden"
    >
      <div className="px-5 py-3.5 border-b border-[var(--color-border-subtle)] flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-[17px] font-semibold text-[var(--color-text-primary)]">
            4-Tier Hierarchy Heatmap
          </h2>
          <p className="text-[13.5px] text-[var(--color-text-secondary)] mt-0.5">
            Showing only active accounts for the selected timeline &amp; filters. Click any cell to inspect proof.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <span className="text-[13px] font-mono text-[var(--color-text-secondary)] tabular-nums">
            {visibleRows.length} of {totalPool} visible
          </span>
          {hiddenCount > 0 && onJumpLatest && (
            <button
              type="button"
              onClick={onJumpLatest}
              className="min-h-[32px] px-3 btn-secondary inline-flex items-center gap-1.5 text-[13px]"
            >
              <RotateCcw className="w-3.5 h-3.5" strokeWidth={1.6} />
              <span>Show all</span>
            </button>
          )}
        </div>
      </div>

      <div className="overflow-x-auto lg:overflow-x-visible">
        <table className="w-full text-left border-collapse table-fixed">
          <thead className="bg-[var(--color-surface-subtle)] border-b border-[var(--color-border-subtle)] text-[13px] text-[var(--color-text-secondary)]">
            <tr>
              <th scope="col" className="px-4 py-3 font-semibold w-[22%]">
                1. Owner Group
              </th>
              <th scope="col" className="px-4 py-3 font-semibold w-[28%]">
                2. Legal Name &amp; PAN
              </th>
              <th scope="col" className="px-4 py-3 font-semibold w-[25%]">
                3. Tax Unit (GSTIN)
              </th>
              <th scope="col" className="px-4 py-3 font-semibold w-[25%]">
                4. Location (Site / Lab)
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--color-border-subtle)]">
            {visibleRows.map(({ account: acc, ownerNode, legalNode, taxNodes, siteNodes }) => {
              const primaryTax = taxNodes[0] ?? null;
              const primarySite = siteNodes[0] ?? null;

              const taxSubtitle = [
                primaryTax?.statutoryId ?? acc.hierarchy.gstin,
                taxNodes.length > 1 ? `+${taxNodes.length - 1} more` : null,
              ]
                .filter(Boolean)
                .join(" · ");

              const siteSubtitle = [
                acc.region,
                siteNodes.length > 1 ? `+${siteNodes.length - 1} more` : null,
              ]
                .filter(Boolean)
                .join(" · ");

              return (
                <tr key={acc.id} className="hover:bg-[var(--color-surface-recessed)]/40">
                  <TierHeatCell
                    title={ownerNode?.label ?? acc.hierarchy.commercialGroup}
                    subtitle={`Owner: ${acc.owner}`}
                    node={ownerNode}
                    selected={Boolean(ownerNode && selectedNodeId === ownerNode.id)}
                    onSelect={() => ownerNode && onSelectNode(ownerNode)}
                  />
                  <TierHeatCell
                    title={legalNode?.label ?? acc.hierarchy.legalEntity}
                    subtitle={`PAN ${acc.hierarchy.pan}${acc.hierarchy.cin ? ` · CIN ${acc.hierarchy.cin}` : ""}`}
                    node={legalNode}
                    selected={Boolean(legalNode && selectedNodeId === legalNode.id)}
                    onSelect={() => legalNode && onSelectNode(legalNode)}
                  />
                  <TierHeatCell
                    title={primaryTax?.label ?? ""}
                    subtitle={taxSubtitle}
                    node={primaryTax}
                    selected={Boolean(primaryTax && selectedNodeId === primaryTax.id)}
                    onSelect={() => primaryTax && onSelectNode(primaryTax)}
                  />
                  <TierHeatCell
                    title={primarySite?.label ?? ""}
                    subtitle={siteSubtitle}
                    node={primarySite}
                    selected={Boolean(primarySite && selectedNodeId === primarySite.id)}
                    onSelect={() => primarySite && onSelectNode(primarySite)}
                  />
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <div className="px-5 py-2.5 border-t border-[var(--color-border-subtle)] bg-[var(--color-surface-recessed)] flex flex-wrap items-center justify-between gap-2 text-[13px] text-[var(--color-text-secondary)]">
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
          {(["very_low", "low", "moderate", "high", "verified", "conflict", "fire"] as const).map(
            (b) => {
              const m = getBucketMeta(b);
              return (
                <span key={b} className="inline-flex items-center gap-1.5">
                  <span
                    aria-hidden="true"
                    className={`w-3.5 h-3 rounded-[3px] border ${m.patternClass ?? ""}`}
                    style={{
                      backgroundColor: m.bgVar,
                      borderColor: m.borderVar,
                      borderStyle: b === "conflict" ? "dashed" : "solid",
                    }}
                  />
                  <span>{m.shortLabel}</span>
                </span>
              );
            }
          )}
        </div>
        <Link href="/" className="font-medium text-[var(--color-accent-teal)] hover:underline">
          View Accounts table →
        </Link>
      </div>
    </section>
  );
}

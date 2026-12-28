"use client";

import React, { useMemo, useState } from "react";
import {
  Background,
  Controls,
  MarkerType,
  ReactFlow,
  type Edge,
  type Node,
} from "@xyflow/react";
import dagre from "@dagrejs/dagre";
import {
  createColumnHelper,
  flexRender,
  getCoreRowModel,
  useReactTable,
} from "@tanstack/react-table";
import type { GraphEdgeData, GraphNodeData } from "@/types/domain";
import { LiquidSegmentedControl } from "@/components/LiquidSegmentedControl";

interface ScopedGraphExplorerProps {
  nodesData: GraphNodeData[];
  edgesData: GraphEdgeData[];
  onInspectProvenance: (provenanceId: string, label: string) => void;
}

const TIER_LABEL: Record<GraphNodeData["tier"], string> = {
  COMMERCIAL_GROUP: "Tier 1 · Commercial Group",
  LEGAL_ENTITY: "Tier 2 · Legal Entity (PAN/CIN)",
  TAX_UNIT: "Tier 3 · Tax Unit (GSTIN)",
  SITE_OR_LAB: "Tier 4 · Site / Lab",
};

const TIER_DESCRIPTION: Record<GraphNodeData["tier"], string> = {
  COMMERCIAL_GROUP: "Parent corporate group or holding umbrella.",
  LEGAL_ENTITY: "Statutory registered company identified by PAN / CIN.",
  TAX_UNIT: "State-level GSTIN registration linked to the legal entity.",
  SITE_OR_LAB: "Physical manufacturing plant, office, or R&D lab.",
};

const EDGE_LABELS: Record<string, string> = {
  OWNS_LEGAL_ENTITY: "Owns Legal Entity",
  REGISTERED_GSTIN: "Registered GSTIN",
  OPERATES_SITE: "Operates Site",
};

function formatEdgeLabel(raw: string): string {
  return EDGE_LABELS[raw] ?? raw.replaceAll("_", " ");
}

function layoutWithDagre(
  rawNodes: GraphNodeData[],
  rawEdges: GraphEdgeData[],
  selectedId: string | null
): { nodes: Node[]; edges: Edge[] } {
  const g = new dagre.graphlib.Graph();
  g.setDefaultEdgeLabel(() => ({}));
  g.setGraph({ rankdir: "TB", nodesep: 44, ranksep: 68 });

  rawNodes.forEach((n) => {
    g.setNode(n.id, { width: 250, height: 82 });
  });
  rawEdges.forEach((e) => {
    g.setEdge(e.source, e.target);
  });
  dagre.layout(g);

  const nodes: Node[] = rawNodes.map((n) => {
    const pos = g.node(n.id);
    const isSelected = n.id === selectedId;
    return {
      id: n.id,
      position: { x: pos.x - 125, y: pos.y - 41 },
      data: {
        label: (
          <div className="text-left leading-snug space-y-0.5">
            <div className="text-[11px] font-mono uppercase tracking-wide text-[var(--color-text-secondary)]">
              {TIER_LABEL[n.tier]}
            </div>
            <div className="text-xs font-semibold truncate text-[var(--color-text-primary)]">
              {n.label}
            </div>
            {n.statutoryId && (
              <div className="text-[11px] font-mono text-[var(--color-text-secondary)] truncate">
                {n.statutoryId}
              </div>
            )}
          </div>
        ),
      },
      style: {
        width: 250,
        padding: "10px 14px",
        borderRadius: 16,
        background: isSelected
          ? "var(--color-surface-elevated)"
          : "var(--color-surface-raised)",
        color: "var(--color-text-primary)",
        backdropFilter: "blur(12px)",
        boxShadow: isSelected
          ? "0 0 0 1px rgba(100, 221, 242, 0.35), 0 8px 24px rgba(139, 112, 255, 0.25)"
          : "var(--shadow-ambient)",
        border: isSelected
          ? "2px solid var(--color-action-primary)"
          : n.activeFire
          ? "2px solid var(--color-status-danger)"
          : n.contested
          ? "2px dashed var(--color-status-warning)"
          : "1px solid var(--color-border-frosted)",
      },
    };
  });

  const edges: Edge[] = rawEdges.map((e) => ({
    id: e.id,
    source: e.source,
    target: e.target,
    label: formatEdgeLabel(e.label),
    animated: e.epistemic === "AI_INFERENCE",
    markerEnd: {
      type: MarkerType.ArrowClosed,
      color:
        e.epistemic === "AI_INFERENCE"
          ? "#64ddf2"
          : "#8b70ff",
    },
    style: {
      strokeWidth: 1.75,
      stroke:
        e.epistemic === "AI_INFERENCE"
          ? "var(--color-accent-cyan)"
          : "var(--color-action-primary)",
    },
    labelStyle: {
      fontSize: 11,
      fontWeight: 500,
      fill: "var(--color-text-primary)",
    },
    labelBgStyle: {
      fill: "#100f1d",
      fillOpacity: 0.9,
    },
    labelBgPadding: [6, 3],
    labelBgBorderRadius: 6,
  }));

  return { nodes, edges };
}

const columnHelper = createColumnHelper<GraphNodeData>();

export function ScopedGraphExplorer({
  nodesData,
  edgesData,
  onInspectProvenance,
}: ScopedGraphExplorerProps) {
  const [maxHop, setMaxHop] = useState<1 | 2>(2);
  const [selectedId, setSelectedId] = useState<string | null>(
    nodesData.find((n) => n.hop === 0)?.id ?? null
  );

  const scopedNodes = useMemo(
    () => nodesData.filter((n) => n.hop <= maxHop).slice(0, 25),
    [nodesData, maxHop]
  );
  const scopedNodeIds = useMemo(() => new Set(scopedNodes.map((n) => n.id)), [scopedNodes]);
  const scopedEdges = useMemo(
    () => edgesData.filter((e) => scopedNodeIds.has(e.source) && scopedNodeIds.has(e.target)),
    [edgesData, scopedNodeIds]
  );

  const { nodes, edges } = useMemo(
    () => layoutWithDagre(scopedNodes, scopedEdges, selectedId),
    [scopedNodes, scopedEdges, selectedId]
  );

  const columns = useMemo(
    () => [
      columnHelper.accessor("label", {
        header: "Entity / Site",
        cell: (info) => <span className="font-medium">{info.getValue()}</span>,
      }),
      columnHelper.accessor("tier", {
        header: "Hierarchy Tier",
        cell: (info) => (
          <span className="text-xs text-[var(--color-text-secondary)]">
            {TIER_LABEL[info.getValue()]}
          </span>
        ),
      }),
      columnHelper.accessor("statutoryId", {
        header: "PAN / GSTIN",
        cell: (info) => (
          <span className="font-mono text-xs">{info.getValue() ?? "—"}</span>
        ),
      }),
      columnHelper.accessor("relationship", {
        header: "Relationship",
        cell: (info) => <span className="text-xs">{info.getValue()}</span>,
      }),
    ],
    []
  );

  const table = useReactTable({
    data: scopedNodes,
    columns,
    getCoreRowModel: getCoreRowModel(),
  });

  const selectedNode = useMemo(
    () => scopedNodes.find((n) => n.id === selectedId) ?? scopedNodes[0] ?? null,
    [scopedNodes, selectedId]
  );

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-medium">
            4-Tier Customer Hierarchy Graph ({scopedNodes.length} / 25 max nodes)
          </h2>
          <p className="text-xs text-[var(--color-text-secondary)]">
            Commercial Group → Legal Entity (PAN/CIN) → Tax Unit (GSTIN) → Site / Lab. Click any node to inspect its statutory ID and evidence.
          </p>
        </div>

        <LiquidSegmentedControl
          ariaLabel="Hop depth"
          size="sm"
          value={String(maxHop) as "1" | "2"}
          onChange={(v) => setMaxHop(Number(v) as 1 | 2)}
          options={[
            { id: "1", label: "1-Hop Scope" },
            { id: "2", label: "2-Hop Scope" },
          ]}
        />
      </div>

      {/* Clear Legend */}
      <div className="glass-panel rounded-2xl px-4 py-2.5 flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-[var(--color-text-secondary)]">
        <span className="inline-flex items-center gap-1.5">
          <span className="w-3 h-0.5 bg-[var(--color-action-primary)] inline-block" />
          <span>Verified Statutory Link</span>
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-3 h-0.5 border-b border-dashed border-[var(--color-status-inference)] inline-block" />
          <span>AI-Inferred Link</span>
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full border-2 border-[var(--color-status-danger)] inline-block" />
          <span>Active Operational Fire</span>
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full border-2 border-dashed border-[var(--color-status-warning)] inline-block" />
          <span>Contested / Under Review</span>
        </span>
      </div>

      {scopedNodes.length === 0 ? (
        <div className="glass-card p-8 text-center text-sm text-[var(--color-text-secondary)]">
          No verified hierarchy relationships are stored for this account yet.
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
            <div
              className="h-[380px] glass-card bg-[var(--color-canvas-bg)] overflow-hidden"
              aria-label="Scoped entity hierarchy visual graph"
            >
              <ReactFlow
                nodes={nodes}
                edges={edges}
                fitView
                nodesDraggable={false}
                onNodeClick={(_, node) => {
                  setSelectedId(node.id);
                }}
              >
                <Background color="rgba(139, 112, 255, 0.2)" gap={22} size={1.2} />
                <Controls showInteractive={false} />
              </ReactFlow>
            </div>

            <div className="glass-card overflow-x-auto">
              <table className="w-full text-left border-collapse text-sm">
                <thead className="bg-[var(--color-surface-subtle)] border-b border-[var(--color-border-subtle)]">
                  {table.getHeaderGroups().map((hg) => (
                    <tr key={hg.id}>
                      {hg.headers.map((header) => (
                        <th key={header.id} scope="col" className="px-4 py-3 text-xs font-medium">
                          {flexRender(header.column.columnDef.header, header.getContext())}
                        </th>
                      ))}
                      <th scope="col" className="px-4 py-3 text-xs font-medium text-right">
                        Evidence
                      </th>
                    </tr>
                  ))}
                </thead>
                <tbody className="divide-y divide-[var(--color-border-subtle)]">
                  {table.getRowModel().rows.map((row) => {
                    const item = row.original;
                    const isSelected = item.id === selectedId;
                    return (
                      <tr
                        key={row.id}
                        onClick={() => setSelectedId(item.id)}
                        className={
                          isSelected
                            ? "bg-[var(--color-surface-subtle)] cursor-pointer"
                            : "hover:bg-[var(--color-surface-recessed)] cursor-pointer"
                        }
                      >
                        {row.getVisibleCells().map((cell) => (
                          <td key={cell.id} className="px-4 py-3 align-top">
                            {flexRender(cell.column.columnDef.cell, cell.getContext())}
                          </td>
                        ))}
                        <td className="px-4 py-3 text-right">
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              setSelectedId(item.id);
                              onInspectProvenance(item.provenanceId, item.label);
                            }}
                            className="min-h-[34px] px-3 glass-pill text-xs font-medium hover:bg-[var(--color-surface-raised)]"
                          >
                            Inspect
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

          {selectedNode && (
            <div className="glass-card p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div className="space-y-1 min-w-0">
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <span className="glass-pill px-2.5 py-0.5 font-mono">
                    {TIER_LABEL[selectedNode.tier]}
                  </span>
                  <span className="text-[var(--color-text-secondary)]">
                    {TIER_DESCRIPTION[selectedNode.tier]}
                  </span>
                </div>
                <div className="text-sm font-semibold">{selectedNode.label}</div>
                <div className="text-xs text-[var(--color-text-secondary)] flex flex-wrap gap-x-3 gap-y-1">
                  <span>Relationship: {selectedNode.relationship}</span>
                  {selectedNode.statutoryId && (
                    <span className="font-mono">ID: {selectedNode.statutoryId}</span>
                  )}
                  {selectedNode.stateCode && (
                    <span className="font-mono">State: {selectedNode.stateCode}</span>
                  )}
                  <span>Hop {selectedNode.hop}</span>
                </div>
              </div>
              <button
                type="button"
                onClick={() => onInspectProvenance(selectedNode.provenanceId, selectedNode.label)}
                className="min-h-[40px] px-4 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-xs font-medium shrink-0 hover:opacity-90"
              >
                Inspect Supporting Evidence
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}

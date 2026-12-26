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
  COMMERCIAL_GROUP: "Commercial Group",
  LEGAL_ENTITY: "Legal Entity (PAN/CIN)",
  TAX_UNIT: "Tax Unit (GSTIN)",
  SITE_OR_LAB: "Site / Academic Lab",
};

function layoutWithDagre(
  rawNodes: GraphNodeData[],
  rawEdges: GraphEdgeData[],
  selectedId: string | null
): { nodes: Node[]; edges: Edge[] } {
  const g = new dagre.graphlib.Graph();
  g.setDefaultEdgeLabel(() => ({}));
  g.setGraph({ rankdir: "TB", nodesep: 40, ranksep: 64 });

  rawNodes.forEach((n) => {
    g.setNode(n.id, { width: 220, height: 68 });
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
      position: { x: pos.x - 110, y: pos.y - 34 },
      data: {
        label: (
          <div className="text-left leading-tight">
            <div className="text-[10px] font-mono uppercase opacity-75">
              {TIER_LABEL[n.tier]}
            </div>
            <div className="text-xs font-medium truncate">{n.label}</div>
            {n.statutoryId && (
              <div className="text-[10px] font-mono opacity-80">{n.statutoryId}</div>
            )}
          </div>
        ),
      },
      style: {
        width: 220,
        padding: "10px 12px",
        borderRadius: 16,
        background: "var(--color-surface-raised)",
        color: "var(--color-text-primary)",
        backdropFilter: "blur(12px)",
        boxShadow: "var(--shadow-ambient)",
        border: isSelected
          ? "2px solid var(--color-action-primary)"
          : n.activeFire
          ? "2px solid var(--color-status-danger)"
          : n.contested
          ? "2px dashed var(--color-status-warning)"
          : "1px solid var(--color-border-strong)",
      },
    };
  });

  const edges: Edge[] = rawEdges.map((e) => ({
    id: e.id,
    source: e.source,
    target: e.target,
    label: e.label,
    animated: e.epistemic === "AI_INFERENCE",
    markerEnd: { type: MarkerType.ArrowClosed },
    style: {
      stroke:
        e.epistemic === "AI_INFERENCE"
          ? "var(--color-status-inference)"
          : "var(--color-border-strong)",
    },
    labelStyle: { fontSize: 10, fill: "var(--color-text-secondary)" },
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

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-medium">
            Scoped 4-Tier Hierarchy Explorer ({scopedNodes.length} / 25 max nodes)
          </h2>
          <p className="text-xs text-[var(--color-text-secondary)]">
            Synchronized visual graph and WCAG 2.2 AA data table. Select any node or row to inspect provenance.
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

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <div
          className="h-[360px] glass-card overflow-hidden"
          aria-label="Scoped entity hierarchy visual graph"
        >
          <ReactFlow
            nodes={nodes}
            edges={edges}
            fitView
            nodesDraggable={false}
            onNodeClick={(_, node) => {
              setSelectedId(node.id);
              const found = scopedNodes.find((n) => n.id === node.id);
              if (found) onInspectProvenance(found.provenanceId, found.label);
            }}
          >
            <Background />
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
                    className={
                      isSelected
                        ? "bg-[var(--color-surface-subtle)]"
                        : "hover:bg-[var(--color-surface-recessed)]"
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
                        onClick={() => {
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
    </div>
  );
}

"use client";

import React, { useMemo, useState } from "react";
import {
  Background,
  Controls,
  MarkerType,
  ReactFlow,
  ReactFlowProvider,
  useReactFlow,
  type Edge,
  type Node,
} from "@xyflow/react";
import {
  createColumnHelper,
  flexRender,
  getCoreRowModel,
  useReactTable,
} from "@tanstack/react-table";
import type { GraphEdgeData, GraphNodeData } from "@/types/domain";
import {
  computeEgoLayout,
  computeForceLayout,
  computeHierarchyLayout,
  getConfidenceEdgeStyle,
  getConfidenceNodeStyle,
  getEdgeStrokeStyle,
  getNodeBorderColor,
} from "@/lib/graph/layouts";
import {
  classifyConfidenceBucket,
  formatPct,
  getBucketMeta,
} from "@/lib/graph/confidence";
import { LiquidSegmentedControl } from "@/components/LiquidSegmentedControl";
import { useAppStore } from "@/components/AppStoreProvider";

interface ScopedGraphExplorerProps {
  nodesData: GraphNodeData[];
  edgesData: GraphEdgeData[];
  onInspectProvenance: (provenanceId: string, label: string, nodeId?: string) => void;
  onInspectEdge?: (edge: GraphEdgeData) => void;
  highlightedNodeIds?: Set<string> | null;
}

const TIER_LABEL: Record<GraphNodeData["tier"], string> = {
  COMMERCIAL_GROUP: "Group",
  LEGAL_ENTITY: "Company (PAN / CIN)",
  TAX_UNIT: "GSTIN branch",
  SITE_OR_LAB: "Office, plant, or lab",
  PERSON: "Person",
};

const TIER_DESCRIPTION: Record<GraphNodeData["tier"], string> = {
  COMMERCIAL_GROUP: "Main parent group.",
  LEGAL_ENTITY: "Registered company with PAN or CIN.",
  TAX_UNIT: "State GSTIN linked to this company.",
  SITE_OR_LAB: "Physical plant, office, or lab.",
  PERSON: "Buying-committee contact.",
};

const EDGE_LABELS: Record<string, string> = {
  OWNS_ENTITY: "Owns",
  REGISTERED_GSTIN: "GSTIN",
  OPERATES_SITE: "Runs site",
};

function formatEdgeLabel(raw: string): string {
  return EDGE_LABELS[raw] ?? raw.replaceAll("_", " ");
}

const columnHelper = createColumnHelper<GraphNodeData>();

function ScopedGraphInner({
  nodesData,
  edgesData,
  onInspectProvenance,
  onInspectEdge,
  highlightedNodeIds = null,
}: ScopedGraphExplorerProps) {
  const { setCenter } = useReactFlow();
  const { theme } = useAppStore();
  const [maxHop, setMaxHop] = useState<1 | 2>(2);
  const [layoutMode, setLayoutMode] = useState<"hierarchy" | "force" | "ego">("hierarchy");
  const [colorBy, setColorBy] = useState<"confidence" | "role">("confidence");
  const [selectedId, setSelectedId] = useState<string | null>(
    nodesData.find((n) => n.hop === 0)?.id ?? nodesData[0]?.id ?? null
  );

  // Strictly enforce <= 25 nodes per Account Brief mini-graph (ADR-0008 / ADR-0015)
  const scopedNodes = useMemo(
    () => nodesData.filter((n) => n.hop <= maxHop).slice(0, 25),
    [nodesData, maxHop]
  );
  const scopedNodeIds = useMemo(() => new Set(scopedNodes.map((n) => n.id)), [scopedNodes]);
  const scopedEdges = useMemo(
    () => edgesData.filter((e) => scopedNodeIds.has(e.source) && scopedNodeIds.has(e.target)),
    [edgesData, scopedNodeIds]
  );

  const layout = useMemo(() => {
    if (layoutMode === "force") {
      return computeForceLayout(scopedNodes, scopedEdges, { width: 720, height: 420, ticks: 140 });
    }
    if (layoutMode === "ego") {
      const focal = selectedId ?? scopedNodes[0]?.id ?? "";
      return computeEgoLayout(scopedNodes, scopedEdges, focal, maxHop);
    }
    return computeHierarchyLayout(scopedNodes, scopedEdges, "TB");
  }, [scopedNodes, scopedEdges, layoutMode, selectedId, maxHop]);

  const nodes: Node[] = useMemo(
    () =>
      scopedNodes
        .filter((n) => layout.visibleNodeIds.has(n.id))
        .map((n) => {
          const pos = layout.positions[n.id] ?? { x: 0, y: 0 };
          const isSelected = n.id === selectedId;
          const dimmed =
            Boolean(highlightedNodeIds && highlightedNodeIds.size > 0) &&
            !highlightedNodeIds!.has(n.id) &&
            !isSelected;
          const confStyle = colorBy === "confidence" ? getConfidenceNodeStyle(n) : null;
          const bucket = classifyConfidenceBucket(n.confidence ?? null, {
            activeFire: Boolean(n.activeFire),
            hasConflict: Boolean(n.hasConflict || n.contested),
          });
          const meta = getBucketMeta(bucket);
          const scorePct =
            typeof n.confidence === "number"
              ? Math.max(0, Math.min(100, Math.round(n.confidence * 100)))
              : null;
          const borderColor = confStyle
            ? isSelected
              ? "var(--color-action-primary)"
              : confStyle.borderColor
            : getNodeBorderColor(n, isSelected);
          return {
            id: n.id,
            position: { x: pos.x - 118, y: pos.y - 36 },
            width: 236,
            height: 82,
            initialWidth: 236,
            initialHeight: 82,
            className: dimmed ? "graph-node-dimmed" : undefined,
            data: {
              raw: n,
              label: (
                <div className="text-left leading-snug space-y-1">
                  <div
                    className="text-[11px] flex items-center justify-between gap-1.5"
                    style={{ color: confStyle ? confStyle.color : "var(--color-text-muted)" }}
                  >
                    <span className="truncate">{TIER_LABEL[n.tier]}</span>
                    {scorePct !== null && (
                      <span className="font-mono font-semibold tabular-nums shrink-0">
                        {meta.glyph} {scorePct}%
                      </span>
                    )}
                  </div>
                  <div
                    className="text-xs font-semibold truncate"
                    style={{ color: confStyle ? confStyle.color : "var(--color-text-primary)" }}
                  >
                    {n.label}
                  </div>
                  {n.statutoryId && (
                    <div
                      className="text-[11px] font-mono truncate opacity-85"
                      style={{ color: confStyle ? confStyle.color : "var(--color-text-secondary)" }}
                    >
                      {n.statutoryId}
                    </div>
                  )}
                  <div
                    aria-hidden="true"
                    className="h-1 w-full rounded-full overflow-hidden"
                    style={{
                      backgroundColor: confStyle
                        ? "color-mix(in srgb, currentColor 22%, transparent)"
                        : "var(--color-surface-recessed)",
                    }}
                  >
                    <div
                      className="h-full rounded-full"
                      style={{
                        width: `${scorePct ?? 0}%`,
                        backgroundColor: confStyle ? confStyle.color : meta.borderVar,
                      }}
                    />
                  </div>
                </div>
              ),
            },
            style: {
              width: 236,
              padding: "10px 12px",
              borderRadius: 16,
              background: confStyle
                ? confStyle.background
                : isSelected
                  ? "var(--color-surface-elevated)"
                  : "var(--color-surface-raised)",
              color: confStyle ? confStyle.color : "var(--color-text-primary)",
              boxShadow: isSelected
                ? "0 0 0 2px var(--color-node-focus-ring), var(--shadow-ambient)"
                : "var(--shadow-ambient)",
              border: `${isSelected || n.activeFire ? 2 : confStyle ? confStyle.borderWidth : 1.5}px ${
                confStyle
                  ? confStyle.borderStyle
                  : n.contested || n.diffState === "superseded"
                    ? "dashed"
                    : "solid"
              } ${borderColor}`,
            },
          };
        }),
    [scopedNodes, layout, selectedId, colorBy, highlightedNodeIds]
  );

  const edges: Edge[] = useMemo(
    () =>
      scopedEdges
        .filter((e) => layout.visibleNodeIds.has(e.source) && layout.visibleNodeIds.has(e.target))
        .map((e) => {
          const st = colorBy === "confidence" ? getConfidenceEdgeStyle(e) : getEdgeStrokeStyle(e);
          return {
            id: e.id,
            source: e.source,
            target: e.target,
            label: formatEdgeLabel(e.label),
            data: { raw: e },
            animated: false,
            markerEnd: {
              type: MarkerType.ArrowClosed,
              color: st.stroke,
            },
            style: st,
            labelStyle: {
              fontSize: 11,
              fontWeight: 500,
              fill: "var(--color-text-primary)",
            },
            labelBgStyle: {
              fill: "var(--color-edge-label-bg)",
              fillOpacity: 0.94,
            },
            labelBgPadding: [6, 3],
            labelBgBorderRadius: 6,
          };
        }),
    [scopedEdges, layout.visibleNodeIds, colorBy]
  );

  const focusNode = (id: string) => {
    setSelectedId(id);
    const pos = layout.positions[id];
    if (pos) {
      void setCenter(pos.x, pos.y, { zoom: 1.0, duration: 260 });
    }
  };

  const columns = useMemo(
    () => [
      columnHelper.accessor("label", {
        header: "Name",
        cell: (info) => <span className="font-medium">{info.getValue()}</span>,
      }),
      columnHelper.accessor("tier", {
        header: "Level",
        cell: (info) => (
          <span className="text-xs text-[var(--color-text-secondary)]">
            {TIER_LABEL[info.getValue()]}
          </span>
        ),
      }),
      columnHelper.accessor("confidence", {
        header: "Confidence",
        cell: (info) => {
          const n = info.row.original;
          const b = classifyConfidenceBucket(info.getValue() ?? null, {
            activeFire: Boolean(n.activeFire),
            hasConflict: Boolean(n.hasConflict || n.contested),
          });
          const m = getBucketMeta(b);
          return (
            <span
              className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-mono tabular-nums border"
              style={{
                color: m.inkVar,
                backgroundColor: m.bgVar,
                borderColor: m.borderVar,
              }}
            >
              <span aria-hidden="true">{m.glyph}</span>
              <span>{formatPct(info.getValue())}</span>
            </span>
          );
        },
      }),
      columnHelper.accessor("statutoryId", {
        header: "PAN / GSTIN",
        cell: (info) => <span className="font-mono text-xs">{info.getValue() ?? "—"}</span>,
      }),
      columnHelper.accessor("relationship", {
        header: "Link",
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
            Company tree ({scopedNodes.length} of 25 max)
          </h2>
          <p className="text-xs text-[var(--color-text-secondary)]">
            Click any box or link to see its exact source proof. Clicking a table row centers the diagram.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <LiquidSegmentedControl
            ariaLabel="Node coloring"
            size="sm"
            value={colorBy}
            onChange={(v) => setColorBy(v as "confidence" | "role")}
            options={[
              { id: "confidence", label: "Confidence" },
              { id: "role", label: "Role" },
            ]}
          />
          <LiquidSegmentedControl
            ariaLabel="Tree layout"
            size="sm"
            value={layoutMode}
            onChange={(v) => setLayoutMode(v as "hierarchy" | "force" | "ego")}
            options={[
              { id: "hierarchy", label: "Tree" },
              { id: "force", label: "Force" },
              { id: "ego", label: "Focus" },
            ]}
          />
          <LiquidSegmentedControl
            ariaLabel="Link depth"
            size="sm"
            value={String(maxHop) as "1" | "2"}
            onChange={(v) => setMaxHop(Number(v) as 1 | 2)}
            options={[
              { id: "1", label: "Direct links" },
              { id: "2", label: "Include nearby" },
            ]}
          />
        </div>
      </div>

      {/* Clear Legend */}
      <div className="glass-panel rounded-2xl px-4 py-2.5 flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-[var(--color-text-secondary)]">
        <span className="inline-flex items-center gap-1.5">
          <span className="w-3 h-0.5 bg-[var(--color-status-observed)] inline-block" />
          <span>Source link</span>
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-3 h-0.5 border-b border-dashed border-[var(--color-status-inference)] inline-block" />
          <span>AI guess link</span>
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full border-2 border-[var(--color-status-danger)] inline-block" />
          <span>Urgent issue</span>
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full border-2 border-dashed border-[var(--color-status-warning)] inline-block" />
          <span>Needs review</span>
        </span>
      </div>

      {scopedNodes.length === 0 ? (
        <div className="glass-card p-8 text-center text-sm text-[var(--color-text-secondary)]">
          No company links active at the selected date.
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
            <div
              className="h-[380px] glass-card bg-[var(--color-canvas-bg)] overflow-hidden"
              aria-label="Company tree diagram"
            >
              <ReactFlow
                colorMode={theme}
                nodes={nodes}
                edges={edges}
                fitView
                nodesDraggable={false}
                onNodeClick={(_, node) => {
                  const raw = node.data?.raw as GraphNodeData | undefined;
                  if (raw) {
                    setSelectedId(raw.id);
                    onInspectProvenance(raw.provenanceId, raw.label, raw.id);
                  }
                }}
                onEdgeClick={(_, edge) => {
                  const raw = edge.data?.raw as GraphEdgeData | undefined;
                  if (raw && onInspectEdge) {
                    onInspectEdge(raw);
                  }
                }}
              >
                <Background color="var(--canvas-dot-a)" gap={22} size={1.2} />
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
                        Proof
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
                        tabIndex={0}
                        onClick={() => focusNode(item.id)}
                        onKeyDown={(e) => {
                          if (e.key === "Enter" || e.key === " ") {
                            e.preventDefault();
                            focusNode(item.id);
                            onInspectProvenance(item.provenanceId, item.label, item.id);
                          }
                        }}
                        className={
                          isSelected
                            ? "bg-[var(--color-surface-elevated)] cursor-pointer"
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
                              focusNode(item.id);
                              onInspectProvenance(item.provenanceId, item.label, item.id);
                            }}
                            className="min-h-[34px] px-3 glass-pill text-xs font-medium"
                          >
                            See proof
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
                  <span>Link: {selectedNode.relationship}</span>
                  {selectedNode.statutoryId && (
                    <span className="font-mono">ID: {selectedNode.statutoryId}</span>
                  )}
                  {selectedNode.stateCode && (
                    <span className="font-mono">State: {selectedNode.stateCode}</span>
                  )}
                  <span>Step {selectedNode.hop}</span>
                </div>
              </div>
              <button
                type="button"
                onClick={() =>
                  onInspectProvenance(selectedNode.provenanceId, selectedNode.label, selectedNode.id)
                }
                className="min-h-[40px] px-4 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-xs font-medium shrink-0 hover:opacity-90"
              >
                See proof
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}

export function ScopedGraphExplorer(props: ScopedGraphExplorerProps) {
  return (
    <ReactFlowProvider>
      <ScopedGraphInner {...props} />
    </ReactFlowProvider>
  );
}

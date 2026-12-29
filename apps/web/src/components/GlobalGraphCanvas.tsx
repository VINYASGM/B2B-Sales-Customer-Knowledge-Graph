"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  Background,
  Controls,
  MarkerType,
  MiniMap,
  ReactFlow,
  ReactFlowProvider,
  useReactFlow,
  type Edge,
  type Node,
} from "@xyflow/react";
import { useAppStore } from "@/components/AppStoreProvider";
import {
  createColumnHelper,
  flexRender,
  getCoreRowModel,
  getFilteredRowModel,
  useReactTable,
} from "@tanstack/react-table";
import {
  Building2,
  Factory,
  Landmark,
  Maximize2,
  Network,
  Receipt,
  Search,
  Table as TableIcon,
  Tag,
  User,
} from "lucide-react";
import type { GlobalGraphResponse, GraphEdgeData, GraphNodeData } from "@/types/domain";
import {
  computeClusterBounds,
  computeEgoLayout,
  computeForceLayout,
  computeHierarchyLayout,
  computeLayoutFingerprint,
  getConfidenceEdgeStyle,
  getConfidenceNodeStyle,
  getEdgeStrokeStyle,
  getMiniMapNodeColor,
  getNodeBorderColor,
  type LayoutResult,
} from "@/lib/graph/layouts";
import {
  classifyConfidenceBucket,
  formatPct,
  getBucketMeta,
} from "@/lib/graph/confidence";
import { LiquidSegmentedControl } from "@/components/LiquidSegmentedControl";
import { NodeQuickInspector } from "@/components/NodeQuickInspector";

export type GraphLayoutMode = "force" | "hierarchy" | "ego";
export type GraphColorMode = "role" | "confidence";

interface GlobalGraphCanvasProps {
  graph: GlobalGraphResponse;
  colorBy: GraphColorMode;
  onColorByChange: (next: GraphColorMode) => void;
  layoutMode: GraphLayoutMode;
  onLayoutModeChange: (next: GraphLayoutMode) => void;
  selectedNodeId: string | null;
  onSelectNode: (nodeId: string | null) => void;
  highlightedNodeIds?: Set<string> | null;
  onInspectNode: (node: GraphNodeData) => void;
  onInspectEdge: (edge: GraphEdgeData) => void;
  compactHeight?: boolean;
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
      return <Landmark className="w-3.5 h-3.5 shrink-0" strokeWidth={1.5} aria-hidden="true" />;
    case "LEGAL_ENTITY":
      return <Building2 className="w-3.5 h-3.5 shrink-0" strokeWidth={1.5} aria-hidden="true" />;
    case "TAX_UNIT":
      return <Receipt className="w-3.5 h-3.5 shrink-0" strokeWidth={1.5} aria-hidden="true" />;
    case "SITE_OR_LAB":
      return <Factory className="w-3.5 h-3.5 shrink-0" strokeWidth={1.5} aria-hidden="true" />;
    case "PERSON":
      return <User className="w-3.5 h-3.5 shrink-0" strokeWidth={1.5} aria-hidden="true" />;
  }
}

const columnHelper = createColumnHelper<GraphNodeData>();

function GlobalGraphInner({
  graph,
  colorBy,
  onColorByChange,
  layoutMode,
  onLayoutModeChange,
  selectedNodeId,
  onSelectNode,
  highlightedNodeIds = null,
  onInspectNode,
  onInspectEdge,
  compactHeight = false,
}: GlobalGraphCanvasProps) {
  const { fitView, setCenter } = useReactFlow();
  const { theme } = useAppStore();
  const [egoHops, setEgoHops] = useState<1 | 2>(1);
  const [showTable, setShowTable] = useState(false);
  const [showMiniMap, setShowMiniMap] = useState(true);
  const [showAllEdgeLabels, setShowAllEdgeLabels] = useState(false);
  const [hoveredNodeId, setHoveredNodeId] = useState<string | null>(null);
  const [hoveredEdgeId, setHoveredEdgeId] = useState<string | null>(null);
  const [searchText, setSearchText] = useState("");
  const [tierFilter, setTierFilter] = useState<string>("all");

  useEffect(() => {
    if (typeof window !== "undefined" && window.innerWidth < 640) {
      setShowMiniMap(false);
    }
  }, []);

  // Cache force & hierarchy layouts strictly by full graph fingerprint so search/filter never re-ticks d3-force (INP < 50ms)
  const layoutCacheRef = useRef<{ key: string; result: LayoutResult } | null>(null);
  const graphFingerprint = useMemo(
    () => `${layoutMode}:${computeLayoutFingerprint(graph.nodes, graph.edges)}`,
    [layoutMode, graph.nodes, graph.edges]
  );

  const baseLayout = useMemo(() => {
    if (layoutMode === "ego") {
      const focal = selectedNodeId ?? graph.nodes[0]?.id ?? "";
      return computeEgoLayout(graph.nodes, graph.edges, focal, egoHops);
    }
    if (layoutCacheRef.current?.key === graphFingerprint) {
      return layoutCacheRef.current.result;
    }
    const result =
      layoutMode === "hierarchy"
        ? computeHierarchyLayout(graph.nodes, graph.edges, "TB")
        : computeForceLayout(graph.nodes, graph.edges, {
            width: 1560,
            height: 980,
            ticks: 160,
          });
    layoutCacheRef.current = { key: graphFingerprint, result };
    return result;
  }, [graphFingerprint, graph.nodes, graph.edges, layoutMode, selectedNodeId, egoHops]);

  const filteredNodeIds = useMemo(() => {
    const q = searchText.trim().toLowerCase();
    const keep = new Set<string>();
    for (const n of graph.nodes) {
      if (!baseLayout.visibleNodeIds.has(n.id)) continue;
      if (tierFilter !== "all" && n.tier !== tierFilter) continue;
      if (
        q &&
        !(
          n.label.toLowerCase().includes(q) ||
          (n.statutoryId ?? "").toLowerCase().includes(q) ||
          (n.territory ?? "").toLowerCase().includes(q) ||
          (n.role ?? "").toLowerCase().includes(q) ||
          (n.commercialGroup ?? "").toLowerCase().includes(q)
        )
      ) {
        continue;
      }
      keep.add(n.id);
    }
    return keep;
  }, [graph.nodes, baseLayout.visibleNodeIds, searchText, tierFilter]);

  const visibleNodesData = useMemo(
    () => graph.nodes.filter((n) => filteredNodeIds.has(n.id)),
    [graph.nodes, filteredNodeIds]
  );

  const visibleEdgesData = useMemo(
    () => graph.edges.filter((e) => filteredNodeIds.has(e.source) && filteredNodeIds.has(e.target)),
    [graph.edges, filteredNodeIds]
  );

  // Build 1-hop spotlight adjacency set for hover/selection dimming
  const spotlightNodeId = hoveredNodeId ?? selectedNodeId;
  const activeNeighborIds = useMemo(() => {
    if (!spotlightNodeId || !filteredNodeIds.has(spotlightNodeId)) return null;
    const set = new Set<string>([spotlightNodeId]);
    for (const e of visibleEdgesData) {
      if (e.source === spotlightNodeId) set.add(e.target);
      if (e.target === spotlightNodeId) set.add(e.source);
    }
    return set;
  }, [spotlightNodeId, filteredNodeIds, visibleEdgesData]);

  // Subtle conglomerate cluster hulls rendered as non-interactive background nodes in force mode
  const hullNodes: Node[] = useMemo(() => {
    if (layoutMode !== "force" || visibleNodesData.length < 4) return [];
    const bounds = computeClusterBounds(visibleNodesData, baseLayout.positions, 42);
    return bounds.map((b) => ({
      id: b.id,
      position: { x: b.x, y: b.y },
      width: b.width,
      height: b.height,
      initialWidth: b.width,
      initialHeight: b.height,
      selectable: false,
      draggable: false,
      focusable: false,
      connectable: false,
      zIndex: -1,
      data: {
        isHull: true,
        label: (
          <div className="px-3 py-1.5 text-xs font-medium text-[var(--color-text-secondary)] flex items-center justify-between gap-2">
            <span className="truncate">{b.label}</span>
            <span className="font-mono text-xs text-[var(--color-text-muted)] tabular-nums shrink-0">
              {b.count}
            </span>
          </div>
        ),
      },
      style: {
        width: b.width,
        height: b.height,
        borderRadius: 14,
        background: "var(--color-cluster-hull-bg)",
        border: "1px dashed var(--color-cluster-hull-border)",
        pointerEvents: "none",
        padding: 0,
        boxShadow: "none",
      },
    }));
  }, [layoutMode, visibleNodesData, baseLayout.positions]);

  const flowNodes: Node[] = useMemo(() => {
    const hasHeatmapHighlight = Boolean(highlightedNodeIds && highlightedNodeIds.size > 0);
    const entityNodes: Node[] = visibleNodesData.map((n) => {
      const pos = baseLayout.positions[n.id] ?? { x: 0, y: 0 };
      const isPerson = n.tier === "PERSON" || n.entityKind === "person";
      const isSelected = n.id === selectedNodeId;
      const inSpotlight =
        hasHeatmapHighlight
          ? highlightedNodeIds!.has(n.id) || isSelected
          : !activeNeighborIds || activeNeighborIds.has(n.id);
      const hasConflict = Boolean(n.hasConflict || n.contested || n.diffState === "disputed");
      const bucket = classifyConfidenceBucket(n.confidence ?? null, {
        activeFire: Boolean(n.activeFire),
        hasConflict,
      });
      const meta = getBucketMeta(bucket);
      const confStyle = colorBy === "confidence" ? getConfidenceNodeStyle(n) : null;
      const borderColor = confStyle
        ? isSelected
          ? "var(--color-action-primary)"
          : confStyle.borderColor
        : getNodeBorderColor(n, isSelected);
      const nodeWidth = isPerson ? 182 : 212;
      const nodeHeight = isPerson ? 64 : 78;
      const scorePct =
        typeof n.confidence === "number"
          ? Math.max(0, Math.min(100, Math.round(n.confidence * 100)))
          : null;

      return {
        id: n.id,
        position: pos,
        width: nodeWidth,
        height: nodeHeight,
        initialWidth: nodeWidth,
        initialHeight: nodeHeight,
        className: inSpotlight ? undefined : "graph-node-dimmed",
        data: {
          raw: n,
          label: (
            <div className="flex flex-col gap-1.5 text-left leading-tight w-full min-w-0">
              <div className="flex items-start gap-2 min-w-0">
                <span
                  className="mt-0.5 shrink-0"
                  style={{
                    color: confStyle ? confStyle.color : "var(--color-text-secondary)",
                  }}
                >
                  <TierIcon tier={n.tier} />
                </span>
                <div className="min-w-0 flex-1">
                  <div
                    className="text-xs flex items-center justify-between gap-1.5"
                    style={{
                      color: confStyle ? confStyle.color : "var(--color-text-muted)",
                    }}
                  >
                    <span className="truncate">{TIER_LABEL[n.tier]}</span>
                    {scorePct !== null && (
                      <span className="font-mono font-semibold tabular-nums shrink-0">
                        {meta.glyph} {scorePct}%
                      </span>
                    )}
                  </div>
                  <div
                    className="text-xs font-medium truncate"
                    style={{
                      color: confStyle ? confStyle.color : "var(--color-text-primary)",
                    }}
                  >
                    {n.label}
                  </div>
                  {(n.statutoryId || n.role) && (
                    <div
                      className="text-xs font-mono truncate opacity-85"
                      style={{
                        color: confStyle ? confStyle.color : "var(--color-text-secondary)",
                      }}
                    >
                      {isPerson ? n.role : n.statutoryId}
                    </div>
                  )}
                </div>
              </div>
              {/* Inline Confidence Micro-Meter */}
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
          width: nodeWidth,
          minHeight: nodeHeight,
          padding: "8px 10px",
          borderRadius: isPerson ? 12 : n.tier === "COMMERCIAL_GROUP" ? 12 : 10,
          background: confStyle
            ? confStyle.background
            : isSelected
              ? "var(--color-surface-elevated)"
              : "var(--color-surface-raised)",
          color: confStyle ? confStyle.color : "var(--color-text-primary)",
          border: `${isSelected || n.activeFire ? 2.2 : confStyle ? confStyle.borderWidth : 1.5}px ${
            confStyle
              ? confStyle.borderStyle
              : hasConflict || n.diffState === "superseded"
                ? "dashed"
                : "solid"
          } ${borderColor}`,
          boxShadow: isSelected
            ? "0 0 0 3px var(--color-node-focus-ring)"
            : "var(--shadow-ambient)",
        },
      };
    });
    return [...hullNodes, ...entityNodes];
  }, [
    hullNodes,
    visibleNodesData,
    baseLayout.positions,
    selectedNodeId,
    highlightedNodeIds,
    activeNeighborIds,
    colorBy,
  ]);

  // Progressive edge-label disclosure + calm AI animation (only on active/hovered connections)
  const flowEdges: Edge[] = useMemo(() => {
    const autoShowLabels = showAllEdgeLabels || layoutMode === "ego" || visibleEdgesData.length <= 28;
    return visibleEdgesData.map((e) => {
      const st = colorBy === "confidence" ? getConfidenceEdgeStyle(e) : getEdgeStrokeStyle(e);
      const isConnectedToSpotlight =
        Boolean(spotlightNodeId) && (e.source === spotlightNodeId || e.target === spotlightNodeId);
      const isHovered = hoveredEdgeId === e.id;
      const inHeatmapHighlight =
        !highlightedNodeIds ||
        highlightedNodeIds.size === 0 ||
        (highlightedNodeIds.has(e.source) && highlightedNodeIds.has(e.target));
      const dimmed =
        (Boolean(activeNeighborIds) && !isConnectedToSpotlight) ||
        (!activeNeighborIds && highlightedNodeIds && highlightedNodeIds.size > 0 && !inHeatmapHighlight);
      const showLabel = autoShowLabels || isConnectedToSpotlight || isHovered;
      const labelText =
        colorBy === "confidence" && typeof e.confidence === "number"
          ? `${e.label.replaceAll("_", " ")} · ${formatPct(e.confidence)}`
          : e.label.replaceAll("_", " ");

      return {
        id: e.id,
        source: e.source,
        target: e.target,
        label: showLabel ? labelText : undefined,
        data: { raw: e },
        className: dimmed ? "graph-edge-dimmed" : undefined,
        animated:
          e.epistemic === "AI_INFERENCE" &&
          e.diffState !== "superseded" &&
          (isConnectedToSpotlight || isHovered),
        markerEnd: {
          type: MarkerType.ArrowClosed,
          color: st.stroke,
        },
        style: st,
        labelStyle: {
          fontSize: 11,
          fill: "var(--color-text-primary)",
          fontWeight: 500,
        },
        labelBgStyle: {
          fill: "var(--color-edge-label-bg)",
          fillOpacity: 0.94,
        },
        labelBgPadding: [5, 2],
        labelBgBorderRadius: 6,
      };
    });
  }, [
    visibleEdgesData,
    colorBy,
    showAllEdgeLabels,
    layoutMode,
    spotlightNodeId,
    hoveredEdgeId,
    activeNeighborIds,
    highlightedNodeIds,
  ]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void fitView({ padding: 0.08, maxZoom: 1.0, duration: 220 });
    }, 60);
    return () => window.clearTimeout(timer);
  }, [layoutMode, egoHops, graphFingerprint, fitView]);

  const zoomToNode = (nodeId: string) => {
    onSelectNode(nodeId);
    const pos = baseLayout.positions[nodeId];
    if (pos) {
      void setCenter(pos.x + 100, pos.y + 36, { zoom: 1.05, duration: 240 });
    }
  };

  const selectedNode = useMemo(
    () => graph.nodes.find((n) => n.id === selectedNodeId) ?? null,
    [graph.nodes, selectedNodeId]
  );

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
              className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-mono tabular-nums border"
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
      columnHelper.accessor("territory", {
        header: "Territory",
        cell: (info) => <span className="font-mono text-xs">{info.getValue() ?? "—"}</span>,
      }),
      columnHelper.accessor("relationship", {
        header: "Role / Link",
        cell: (info) => <span className="text-xs">{info.getValue()}</span>,
      }),
    ],
    []
  );

  const table = useReactTable({
    data: visibleNodesData,
    columns,
    getCoreRowModel: getCoreRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
  });

  return (
    <div className="glass-card overflow-hidden flex flex-col">
      {/* Integrated Graph Toolbar */}
      <div className="px-3.5 py-2.5 border-b border-[var(--color-border-subtle)] bg-[var(--color-surface-raised)] flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <LiquidSegmentedControl
            ariaLabel="Graph layout mode"
            size="sm"
            value={layoutMode}
            onChange={(v) => onLayoutModeChange(v as GraphLayoutMode)}
            options={[
              { id: "force", label: "Force" },
              { id: "hierarchy", label: "Company Tree" },
              { id: "ego", label: "Focus" },
            ]}
          />

          <LiquidSegmentedControl
            ariaLabel="Node coloring mode"
            size="sm"
            value={colorBy}
            onChange={(v) => onColorByChange(v as GraphColorMode)}
            options={[
              { id: "confidence", label: "Confidence" },
              { id: "role", label: "Role" },
            ]}
          />

          {layoutMode === "ego" && (
            <LiquidSegmentedControl
              ariaLabel="Focus hops"
              size="sm"
              value={String(egoHops) as "1" | "2"}
              onChange={(v) => setEgoHops(Number(v) as 1 | 2)}
              options={[
                { id: "1", label: "1 hop" },
                { id: "2", label: "2 hops" },
              ]}
            />
          )}

          <select
            aria-label="Filter node level"
            value={tierFilter}
            onChange={(e) => setTierFilter(e.target.value)}
            className="h-[34px] px-2.5 glass-input text-[13px]"
          >
            <option value="all">All levels</option>
            <option value="COMMERCIAL_GROUP">Groups</option>
            <option value="LEGAL_ENTITY">Companies</option>
            <option value="TAX_UNIT">GSTIN branches</option>
            <option value="SITE_OR_LAB">Sites / Labs</option>
            <option value="PERSON">People</option>
          </select>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <div className="relative">
            <Search
              className="w-3.5 h-3.5 absolute left-2.5 top-1/2 -translate-y-1/2 text-[var(--color-text-muted)]"
              aria-hidden="true"
            />
            <input
              type="search"
              aria-label="Search nodes in graph"
              value={searchText}
              onChange={(e) => setSearchText(e.target.value)}
              placeholder="Search node, PAN, role…"
              className="h-[34px] pl-8 pr-2.5 w-40 sm:w-48 glass-input text-[13px]"
            />
          </div>

          <button
            type="button"
            aria-pressed={showAllEdgeLabels}
            onClick={() => setShowAllEdgeLabels((v) => !v)}
            className={`h-[34px] px-2.5 rounded-lg inline-flex items-center gap-1.5 text-[13px] font-medium border ${
              showAllEdgeLabels
                ? "bg-[var(--color-surface-interactive)] border-[var(--color-border-active)] text-[var(--color-text-primary)]"
                : "btn-secondary"
            }`}
          >
            <Tag className="w-3.5 h-3.5" strokeWidth={1.5} aria-hidden="true" />
            <span>Labels</span>
          </button>

          <button
            type="button"
            onClick={() => void fitView({ padding: 0.14, duration: 220 })}
            className="h-[34px] px-2.5 btn-secondary inline-flex items-center gap-1.5 text-[13px]"
          >
            <Maximize2 className="w-3.5 h-3.5" strokeWidth={1.5} aria-hidden="true" />
            <span>Fit</span>
          </button>

          <button
            type="button"
            aria-pressed={showMiniMap}
            onClick={() => setShowMiniMap((prev) => !prev)}
            className="h-[34px] px-2.5 btn-secondary inline-flex items-center gap-1.5 text-[13px]"
          >
            <span>{showMiniMap ? "Hide map" : "Show map"}</span>
          </button>

          <button
            type="button"
            aria-pressed={showTable}
            onClick={() => setShowTable((prev) => !prev)}
            className={`h-[34px] px-2.5 rounded-lg inline-flex items-center gap-1.5 text-[13px] font-medium border ${
              showTable
                ? "bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] border-[var(--color-action-primary)]"
                : "btn-secondary"
            }`}
          >
            <TableIcon className="w-3.5 h-3.5" strokeWidth={1.5} aria-hidden="true" />
            <span>{showTable ? "Hide table" : "Table"}</span>
          </button>
        </div>
      </div>

      {/* Canvas + Non-Blocking Docked Quick Inspector */}
      <div
        className={`grid grid-cols-1 ${
          selectedNode ? "xl:grid-cols-[minmax(0,1fr)_320px]" : ""
        }`}
      >
        <div
          className={`${
            compactHeight ? "h-[58svh] min-h-[420px]" : "h-[calc(100svh-310px)] min-h-[460px]"
          } overflow-hidden relative bg-[var(--color-canvas-bg)]`}
          aria-label="Full knowledge graph canvas"
        >
          {visibleNodesData.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center gap-2 text-sm text-[var(--color-text-secondary)] p-6 text-center">
              <Network className="w-8 h-8 opacity-50" strokeWidth={1.5} aria-hidden="true" />
              <p>No nodes match the current filters or time-travel date.</p>
            </div>
          ) : (
            <ReactFlow
              colorMode={theme}
              nodes={flowNodes}
              edges={flowEdges}
              minZoom={0.08}
              maxZoom={2.2}
              fitView
              fitViewOptions={{ padding: 0.08, maxZoom: 1.0 }}
              onNodeMouseEnter={(_, node) => {
                if (!(node.data as { isHull?: boolean })?.isHull) setHoveredNodeId(node.id);
              }}
              onNodeMouseLeave={() => setHoveredNodeId(null)}
              onEdgeMouseEnter={(_, edge) => setHoveredEdgeId(edge.id)}
              onEdgeMouseLeave={() => setHoveredEdgeId(null)}
              onPaneClick={() => onSelectNode(null)}
              onNodeClick={(_, node) => {
                const raw = node.data.raw as GraphNodeData | undefined;
                if (raw) onSelectNode(raw.id);
              }}
              onEdgeClick={(_, edge) => {
                const raw = edge.data?.raw as GraphEdgeData | undefined;
                if (raw) onInspectEdge(raw);
              }}
            >
              <Background color="var(--canvas-dot-a)" gap={24} size={1.2} />
              <Controls showInteractive={false} />
              {showMiniMap && (
                <MiniMap
                  pannable
                  zoomable
                  ariaLabel="Graph overview map"
                  bgColor={theme === "dark" ? "#121c2c" : "#ffffff"}
                  maskColor={theme === "dark" ? "rgba(13, 20, 32, 0.68)" : "rgba(23, 35, 56, 0.08)"}
                  maskStrokeColor={theme === "dark" ? "#3cb4ac" : "#147d78"}
                  maskStrokeWidth={2}
                  nodeBorderRadius={3}
                  nodeStrokeColor="transparent"
                  style={{ width: 184, height: 122, marginBottom: 18, borderRadius: 8 }}
                  nodeColor={(n) => {
                    if ((n.data as { isHull?: boolean })?.isHull) return "transparent";
                    const raw = n.data?.raw as GraphNodeData | undefined;
                    return getMiniMapNodeColor(raw, colorBy, theme);
                  }}
                />
              )}
            </ReactFlow>
          )}
        </div>

        {selectedNode && (
          <div className="border-t xl:border-t-0 xl:border-l border-[var(--color-border-subtle)] bg-[var(--color-surface-raised)]">
            <NodeQuickInspector
              node={selectedNode}
              edges={graph.edges}
              allNodes={graph.nodes}
              onClose={() => onSelectNode(null)}
              onFocusNode={zoomToNode}
              onFocusEgo={(id) => {
                onSelectNode(id);
                onLayoutModeChange("ego");
                setEgoHops(1);
              }}
              onOpenProof={onInspectNode}
            />
          </div>
        )}
      </div>

      {/* Integrated Legend & Live Status Footer */}
      <div className="px-4 py-2 border-t border-[var(--color-border-subtle)] bg-[var(--color-surface-recessed)] flex flex-wrap items-center justify-between gap-2 text-xs text-[var(--color-text-secondary)]">
        {colorBy === "confidence" ? (
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
            {(["very_low", "low", "moderate", "high", "verified", "conflict", "fire"] as const).map(
              (b) => {
                const m = getBucketMeta(b);
                return (
                  <span key={b} className="inline-flex items-center gap-1.5">
                    <span
                      aria-hidden="true"
                      className={`w-3 h-2.5 rounded-[3px] border ${m.patternClass ?? ""}`}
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
        ) : (
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
            <span className="inline-flex items-center gap-1.5">
              <span className="w-3.5 h-0.5 bg-[var(--color-status-observed)]" aria-hidden="true" />
              <span>Observed link</span>
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-3.5 h-0.5 border-b border-dashed border-[var(--color-status-inference)]" aria-hidden="true" />
              <span>AI guess</span>
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full border-2 border-[var(--color-status-danger)]" aria-hidden="true" />
              <span>Urgent fire</span>
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full border-2 border-dashed border-[var(--color-status-warning)]" aria-hidden="true" />
              <span>Conflict</span>
            </span>
          </div>
        )}
        <span aria-live="polite" className="font-mono text-xs tabular-nums">
          {visibleNodesData.length} nodes · {visibleEdgesData.length} links
        </span>
      </div>

      {/* Keyboard-Navigable Synchronized Table */}
      {showTable && (
        <section
          aria-label="Accessible graph nodes table"
          className="border-t border-[var(--color-border-subtle)] overflow-x-auto lg:overflow-x-visible"
        >
          <table className="w-full text-left border-collapse text-sm">
            <thead className="sticky top-0 bg-[var(--color-surface-elevated)] border-b border-[var(--color-border-subtle)] text-xs z-10">
              {table.getHeaderGroups().map((hg) => (
                <tr key={hg.id}>
                  {hg.headers.map((header) => (
                    <th key={header.id} scope="col" className="px-4 py-2.5 font-medium">
                      {flexRender(header.column.columnDef.header, header.getContext())}
                    </th>
                  ))}
                  <th scope="col" className="px-4 py-2.5 font-medium text-right">
                    Inspect
                  </th>
                </tr>
              ))}
            </thead>
            <tbody className="divide-y divide-[var(--color-border-subtle)]">
              {table.getRowModel().rows.map((row) => {
                const item = row.original;
                const active = item.id === selectedNodeId;
                return (
                  <tr
                    key={row.id}
                    tabIndex={0}
                    onClick={() => zoomToNode(item.id)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        zoomToNode(item.id);
                        onInspectNode(item);
                      }
                    }}
                    className={`cursor-pointer focus-visible:outline-2 focus-visible:outline-[var(--color-action-primary)] focus-visible:outline-offset-[-2px] ${
                      active
                        ? "bg-[var(--color-surface-elevated)]"
                        : "hover:bg-[var(--color-surface-recessed)]"
                    }`}
                  >
                    {row.getVisibleCells().map((cell) => (
                      <td key={cell.id} className="px-4 py-2.5 align-top">
                        {flexRender(cell.column.columnDef.cell, cell.getContext())}
                      </td>
                    ))}
                    <td className="px-4 py-2.5 text-right">
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          zoomToNode(item.id);
                          onInspectNode(item);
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
        </section>
      )}
    </div>
  );
}

export function GlobalGraphCanvas(props: GlobalGraphCanvasProps) {
  return (
    <ReactFlowProvider>
      <GlobalGraphInner {...props} />
    </ReactFlowProvider>
  );
}

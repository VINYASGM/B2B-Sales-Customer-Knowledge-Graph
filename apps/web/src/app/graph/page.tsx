"use client";

import React, { Suspense, useCallback, useMemo, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, Flame, RefreshCw, RotateCcw } from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import { BiTemporalControlBar } from "@/components/BiTemporalControlBar";
import {
  GlobalGraphCanvas,
  type GraphColorMode,
  type GraphLayoutMode,
} from "@/components/GlobalGraphCanvas";
import { ConfidenceSummaryStrip } from "@/components/ConfidenceSummaryStrip";
import { ConfidenceHeatmap } from "@/components/ConfidenceHeatmap";
import { HierarchyMatrixHeatmap } from "@/components/HierarchyMatrixHeatmap";
import { EvidenceDrawer } from "@/components/EvidenceDrawer";
import { LiquidSegmentedControl } from "@/components/LiquidSegmentedControl";
import {
  buildConfidenceHeatmap,
  matchesConfidenceFilter,
  summarizeGraphConfidence,
} from "@/lib/graph/confidence";
import type {
  ConfidenceFilterBucket,
  EvidenceInspectorBundle,
  GraphEdgeData,
  GraphNodeData,
  HeatmapAxis,
  HeatmapCell,
} from "@/types/domain";

type WorkspaceView = "graph" | "heatmap" | "split";

function KnowledgeGraphSkeleton() {
  return (
    <div aria-busy="true" aria-label="Loading knowledge graph" className="space-y-4">
      <div className="glass-card p-4 space-y-3 animate-pulse">
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-20 rounded-2xl bg-[var(--color-surface-elevated)]" />
          ))}
        </div>
        <div className="h-3 w-full rounded-full bg-[var(--color-surface-elevated)]" />
      </div>
      <div className="glass-card h-[58svh] min-h-[400px] bg-[var(--color-surface-elevated)]/60 animate-pulse" />
    </div>
  );
}

function KnowledgeGraphContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { api, accounts, principal, isDemoMode } = useAppStore();
  const tenantUserKey = principal ? `${principal.tenantId}:${principal.userId}` : isDemoMode ? "demo" : "anon";

  // Hydrate shareable view & filter state from URL query params
  // Default cleanly to the 4-tier hierarchy (Owner -> Legal Name -> Tax Unit -> Location) without raw people clutter
  const view = (searchParams.get("view") as WorkspaceView) || "split";
  const colorBy = (searchParams.get("colorBy") as GraphColorMode) || "confidence";
  const layoutMode = (searchParams.get("layout") as GraphLayoutMode) || "hierarchy";
  const axis = (searchParams.get("axis") as HeatmapAxis) || "tiers";
  const bucket = (searchParams.get("bucket") as ConfidenceFilterBucket) || "all";
  const asOf = searchParams.get("asOf") || null;
  const systemAsOf = searchParams.get("systemAsOf") || null;
  const conglomerate = searchParams.get("group") || "all";
  const territory = searchParams.get("territory") || "all";
  const entityKind = (searchParams.get("kind") as "all" | "company" | "person") || "company";
  const epistemic = (searchParams.get("epistemic") as "all" | "OBSERVED_FACT" | "AI_INFERENCE") || "all";
  const onlyConflicts = searchParams.get("conflicts") === "1";
  const onlyFires = searchParams.get("fires") === "1";
  const selectedNodeId = searchParams.get("focus") || null;

  const updateParams = useCallback(
    (patch: Record<string, string | null>) => {
      const next = new URLSearchParams(searchParams.toString());
      for (const [k, v] of Object.entries(patch)) {
        if (v === null || v === "" || v === "all" || v === "0") {
          next.delete(k);
        } else {
          next.set(k, v);
        }
      }
      const qs = next.toString();
      router.replace(qs ? `/graph?${qs}` : "/graph", { scroll: false });
    },
    [router, searchParams]
  );

  const [selectedCellKey, setSelectedCellKey] = useState<string | null>(null);
  const [highlightedNodeIds, setHighlightedNodeIds] = useState<Set<string> | null>(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [bundle, setBundle] = useState<EvidenceInspectorBundle | null>(null);
  const [bundleLoading, setBundleLoading] = useState(false);
  const [activeAccountId, setActiveAccountId] = useState<string>("");
  const [activeAccountName, setActiveAccountName] = useState<string>("");

  const conglomerates = useMemo(
    () => Array.from(new Set(accounts.map((a) => a.hierarchy.commercialGroup))).sort(),
    [accounts]
  );
  const territories = useMemo(
    () => Array.from(new Set(accounts.map((a) => a.territory).filter(Boolean) as string[])).sort(),
    [accounts]
  );

  const compareAsOf = asOf && asOf < "2026-12-01" ? "2024-04-01" : "2025-06-01";
  const graphQuery = useQuery({
    queryKey: [
      "global-graph",
      tenantUserKey,
      asOf,
      systemAsOf,
      conglomerate,
      territory,
      entityKind,
      epistemic,
      onlyConflicts,
      onlyFires,
    ],
    queryFn: ({ signal }) =>
      api.getGlobalGraph(
        {
          asOf,
          systemAsOf,
          compareAsOf,
          conglomerate: conglomerate === "all" ? null : conglomerate,
          territory: territory === "all" ? null : territory,
          entityKind,
          epistemic: epistemic === "all" ? undefined : epistemic,
          onlyConflicts,
          onlyFires,
        },
        signal
      ),
  });

  const graph = graphQuery.data;
  const accountById = useMemo(() => new Map(accounts.map((a) => [a.id, a])), [accounts]);

  const confidenceSummary = useMemo(
    () => summarizeGraphConfidence(graph?.nodes ?? [], graph?.edges ?? [], accounts),
    [graph?.nodes, graph?.edges, accounts]
  );

  const filteredGraph = useMemo(() => {
    if (!graph) return null;
    if (bucket === "all") return graph;
    const nodes = graph.nodes.filter((n) => matchesConfidenceFilter(n, bucket, accountById));
    const kept = new Set(nodes.map((n) => n.id));
    const edges = graph.edges.filter((e) => kept.has(e.source) && kept.has(e.target));
    return {
      ...graph,
      nodes,
      edges,
    };
  }, [graph, bucket, accountById]);

  const heatmapModel = useMemo(
    () =>
      buildConfidenceHeatmap({
        accounts,
        nodes: filteredGraph?.nodes ?? [],
        edges: filteredGraph?.edges ?? [],
        axis,
      }),
    [accounts, filteredGraph?.nodes, filteredGraph?.edges, axis]
  );

  const handleInspectNode = async (node: GraphNodeData) => {
    const accId = node.accountId ?? accounts[0]?.id ?? "";
    const acc = accounts.find((a) => a.id === accId);
    setActiveAccountId(accId);
    setActiveAccountName(acc?.name ?? node.label);
    setDrawerOpen(true);
    setBundleLoading(true);
    try {
      const next = await api.getEvidenceBundle(accId, { nodeId: node.id });
      setBundle(next);
    } finally {
      setBundleLoading(false);
    }
  };

  const handleInspectEdge = async (edge: GraphEdgeData) => {
    const srcNode = graph?.nodes.find((n) => n.id === edge.source);
    const accId = srcNode?.accountId ?? accounts[0]?.id ?? "";
    const acc = accounts.find((a) => a.id === accId);
    setActiveAccountId(accId);
    setActiveAccountName(acc?.name ?? edge.label);
    setDrawerOpen(true);
    setBundleLoading(true);
    try {
      const next = await api.getEvidenceBundle(accId, {
        edgeId: edge.id,
        provenanceId: edge.provenanceId ?? undefined,
      });
      setBundle(next);
    } finally {
      setBundleLoading(false);
    }
  };

  const handleSelectHeatmapCell = async (cell: HeatmapCell) => {
    const isSame = selectedCellKey === cell.key;
    setSelectedCellKey(isSame ? null : cell.key);
    if (isSame) {
      setHighlightedNodeIds(null);
      return;
    }

    const highlight = new Set(cell.targetNodeIds);
    setHighlightedNodeIds(highlight.size > 0 ? highlight : null);

    if (cell.targetNodeIds[0]) {
      updateParams({ focus: cell.targetNodeIds[0] });
    }

    // In standalone Heatmap mode, open the full EvidenceDrawer directly on click/Enter
    if (view === "heatmap" && cell.accountId) {
      const acc = accounts.find((a) => a.id === cell.accountId);
      setActiveAccountId(cell.accountId);
      setActiveAccountName(acc?.name ?? cell.label);
      setDrawerOpen(true);
      setBundleLoading(true);
      try {
        const next = await api.getEvidenceBundle(cell.accountId, {
          nodeId: cell.targetNodeIds.length === 1 ? cell.targetNodeIds[0] : undefined,
          provenanceId: cell.primaryProvenanceId,
        });
        setBundle(next);
      } finally {
        setBundleLoading(false);
      }
    }
  };

  const hasActiveFilters =
    conglomerate !== "all" ||
    territory !== "all" ||
    entityKind !== "company" ||
    epistemic !== "all" ||
    bucket !== "all" ||
    onlyConflicts ||
    onlyFires ||
    Boolean(asOf || systemAsOf);

  const resetAllFilters = () => {
    setSelectedCellKey(null);
    setHighlightedNodeIds(null);
    updateParams({
      group: null,
      territory: null,
      kind: null,
      epistemic: null,
      bucket: null,
      conflicts: null,
      fires: null,
      asOf: null,
      systemAsOf: null,
      focus: null,
    });
  };

  return (
    <div className="space-y-3.5">
      <header className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div className="min-w-0">
          <h1 className="text-[var(--color-text-primary)]">4-Tier Hierarchy &amp; Knowledge Graph</h1>
          <p className="mt-0.5 text-[14.5px] text-[var(--color-text-secondary)]">
            Owner group → Legal name (PAN / CIN) → Tax unit (GSTIN) → Location (Site / Lab). People are optional via the filter below.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3 shrink-0">
          {graph && (
            <div className="flex items-center gap-3 text-[13px] font-mono tabular-nums text-[var(--color-text-secondary)]">
              <span>{graph.totalConglomerates} groups</span>
              <span aria-hidden="true">·</span>
              <span>{graph.totalCompanyNodes} hierarchy nodes</span>
              {graph.totalPersonNodes > 0 && (
                <>
                  <span aria-hidden="true">·</span>
                  <span>{graph.totalPersonNodes} people</span>
                </>
              )}
            </div>
          )}

          <LiquidSegmentedControl
            ariaLabel="Workspace view"
            size="sm"
            value={view}
            onChange={(v) => updateParams({ view: v === "split" ? null : v })}
            options={[
              { id: "split", label: "4-Tier + Graph" },
              { id: "heatmap", label: "Heatmap" },
              { id: "graph", label: "Graph only" },
            ]}
          />
        </div>
      </header>

      {/* Compact Single-Row Filter Toolbar */}
      <div className="glass-card px-3.5 py-2.5 flex flex-wrap items-center gap-2">
        <LiquidSegmentedControl
          ariaLabel="Entity kind"
          size="sm"
          value={entityKind}
          onChange={(v) => updateParams({ kind: v === "company" ? null : v })}
          options={[
            { id: "company", label: "4-Tier Hierarchy" },
            { id: "all", label: "+ People" },
            { id: "person", label: "People only" },
          ]}
        />

        <select
          aria-label="Filter conglomerate"
          value={conglomerate}
          onChange={(e) => updateParams({ group: e.target.value })}
          className="h-[38px] px-3 glass-input text-[14px]"
        >
          <option value="all">All conglomerates</option>
          {conglomerates.map((g) => (
            <option key={g} value={g}>
              {g}
            </option>
          ))}
        </select>

        <select
          aria-label="Filter territory"
          value={territory}
          onChange={(e) => updateParams({ territory: e.target.value })}
          className="h-[38px] px-3 glass-input text-[14px]"
        >
          <option value="all">All territories</option>
          {territories.map((t) => (
            <option key={t} value={t}>
              {t}
            </option>
          ))}
        </select>

        <select
          aria-label="Filter observed or AI guess"
          value={epistemic}
          onChange={(e) => updateParams({ epistemic: e.target.value })}
          className="h-[38px] px-3 glass-input text-[14px]"
        >
          <option value="all">Observed + AI guess</option>
          <option value="OBSERVED_FACT">Observed facts only</option>
          <option value="AI_INFERENCE">AI guesses only</option>
        </select>

        <button
          type="button"
          aria-pressed={onlyConflicts}
          onClick={() => updateParams({ conflicts: onlyConflicts ? null : "1" })}
          className={`h-[38px] px-3.5 rounded-lg inline-flex items-center gap-1.5 text-[14px] font-medium border ${
            onlyConflicts
              ? "bg-[var(--color-status-warning-bg)] text-[var(--color-status-warning)] border-[var(--color-status-warning)]"
              : "btn-secondary"
          }`}
        >
          <AlertTriangle className="w-3.5 h-3.5" strokeWidth={1.6} aria-hidden="true" />
          <span>Conflicts only</span>
        </button>

        <button
          type="button"
          aria-pressed={onlyFires}
          onClick={() => updateParams({ fires: onlyFires ? null : "1" })}
          className={`h-[38px] px-3.5 rounded-lg inline-flex items-center gap-1.5 text-[14px] font-medium border ${
            onlyFires
              ? "bg-[var(--color-status-danger-bg)] text-[var(--color-status-danger)] border-[var(--color-status-danger)]"
              : "btn-secondary"
          }`}
        >
          <Flame className="w-3.5 h-3.5" strokeWidth={1.6} aria-hidden="true" />
          <span>Active fires</span>
        </button>

        {hasActiveFilters && (
          <button
            type="button"
            onClick={resetAllFilters}
            className="h-[38px] px-3.5 btn-secondary inline-flex items-center gap-1.5 text-[14px] ml-auto"
          >
            <RotateCcw className="w-3.5 h-3.5" strokeWidth={1.6} aria-hidden="true" />
            <span>Reset</span>
          </button>
        )}
      </div>

      {/* Slim Horizontal Dual Bi-Temporal Bar */}
      <BiTemporalControlBar
        asOf={asOf}
        systemAsOf={systemAsOf}
        onAsOfChange={(next) => updateParams({ asOf: next })}
        onSystemAsOfChange={(next) => updateParams({ systemAsOf: next })}
        milestones={graph?.milestones ?? []}
        diffSummary={graph?.diffSummary ?? null}
        compact
      />

      {graphQuery.isLoading ? (
        <KnowledgeGraphSkeleton />
      ) : graphQuery.isError ? (
        <div
          role="alert"
          className="glass-card p-6 flex flex-wrap items-center justify-between gap-3 border border-[var(--color-status-danger)] text-[var(--color-status-danger)] text-sm"
        >
          <span>Could not load knowledge graph data.</span>
          <button
            type="button"
            onClick={() => void graphQuery.refetch()}
            className="min-h-[40px] px-4 btn-secondary inline-flex items-center gap-1.5 text-[13px]"
          >
            <RefreshCw className="w-3.5 h-3.5" strokeWidth={1.5} aria-hidden="true" />
            <span>Retry</span>
          </button>
        </div>
      ) : filteredGraph && graph ? (
        <div className="space-y-3.5">
          <ConfidenceSummaryStrip
            summary={confidenceSummary}
            activeBucket={bucket}
            onBucketChange={(next) => {
              setSelectedCellKey(null);
              setHighlightedNodeIds(null);
              updateParams({ bucket: next === "all" ? null : next });
            }}
            totalNodes={graph.nodes.length}
            visibleNodes={filteredGraph.nodes.length}
          />

          {filteredGraph.nodes.length === 0 ? (
            <div className="glass-card p-10 text-center space-y-3">
              <p className="text-[15px] font-semibold text-[var(--color-text-primary)]">
                No nodes match these filters.
              </p>
              <p className="text-sm text-[var(--color-text-secondary)]">
                Clear the confidence band, conflict filter, or time-travel date to view the graph again.
              </p>
              <button
                type="button"
                onClick={resetAllFilters}
                className="min-h-[40px] px-5 btn-primary text-sm"
              >
                Reset filters
              </button>
            </div>
          ) : view === "split" ? (
            <div className="space-y-4">
              <HierarchyMatrixHeatmap
                accounts={accounts.filter((a) =>
                  (conglomerate === "all" || a.hierarchy.commercialGroup === conglomerate) &&
                  (territory === "all" || a.territory === territory)
                )}
                totalAccountCount={accounts.length}
                nodes={filteredGraph.nodes}
                selectedNodeId={selectedNodeId}
                onSelectNode={(n) => {
                  updateParams({ focus: n.id });
                  void handleInspectNode(n);
                }}
                onJumpLatest={resetAllFilters}
              />
              <GlobalGraphCanvas
                graph={filteredGraph}
                colorBy={colorBy}
                onColorByChange={(next) =>
                  updateParams({ colorBy: next === "confidence" ? null : next })
                }
                layoutMode={layoutMode}
                onLayoutModeChange={(next) =>
                  updateParams({ layout: next === "hierarchy" ? null : next })
                }
                selectedNodeId={selectedNodeId}
                onSelectNode={(id) => updateParams({ focus: id })}
                highlightedNodeIds={highlightedNodeIds}
                onInspectNode={(n) => void handleInspectNode(n)}
                onInspectEdge={(e) => void handleInspectEdge(e)}
                compactHeight
              />
            </div>
          ) : (
            <>
              {view === "heatmap" && (
                <div className="space-y-4">
                  <HierarchyMatrixHeatmap
                    accounts={accounts.filter((a) =>
                      (conglomerate === "all" || a.hierarchy.commercialGroup === conglomerate) &&
                      (territory === "all" || a.territory === territory)
                    )}
                    totalAccountCount={accounts.length}
                    nodes={filteredGraph.nodes}
                    selectedNodeId={selectedNodeId}
                    onSelectNode={(n) => {
                      updateParams({ focus: n.id });
                      void handleInspectNode(n);
                    }}
                    onJumpLatest={resetAllFilters}
                  />
                  <ConfidenceHeatmap
                    model={heatmapModel}
                    axis={axis}
                    onAxisChange={(next) => {
                      setSelectedCellKey(null);
                      setHighlightedNodeIds(null);
                      updateParams({ axis: next === "tiers" ? null : next });
                    }}
                    selectedCellKey={selectedCellKey}
                    onSelectCell={(cell) => void handleSelectHeatmapCell(cell)}
                  />
                </div>
              )}

              {view === "graph" && (
                <GlobalGraphCanvas
                  graph={filteredGraph}
                  colorBy={colorBy}
                  onColorByChange={(next) =>
                    updateParams({ colorBy: next === "confidence" ? null : next })
                  }
                  layoutMode={layoutMode}
                  onLayoutModeChange={(next) =>
                    updateParams({ layout: next === "hierarchy" ? null : next })
                  }
                  selectedNodeId={selectedNodeId}
                  onSelectNode={(id) => updateParams({ focus: id })}
                  highlightedNodeIds={highlightedNodeIds}
                  onInspectNode={(n) => void handleInspectNode(n)}
                  onInspectEdge={(e) => void handleInspectEdge(e)}
                />
              )}
            </>
          )}
        </div>
      ) : null}

      <EvidenceDrawer
        open={drawerOpen}
        onOpenChange={setDrawerOpen}
        bundle={bundle}
        bundleLoading={bundleLoading}
        provenance={bundle?.sources[0] ?? null}
        claimLabel={bundle?.subjectLabel}
        accountId={activeAccountId}
        accountName={activeAccountName}
        onBundleRefresh={() => {
          if (bundle?.subjectKind === "node") {
            void api.getEvidenceBundle(activeAccountId, { nodeId: bundle.subjectId }).then(setBundle);
          } else if (bundle?.subjectKind === "edge") {
            void api.getEvidenceBundle(activeAccountId, { edgeId: bundle.subjectId }).then(setBundle);
          }
        }}
      />
    </div>
  );
}

export default function KnowledgeGraphPage() {
  return (
    <Suspense fallback={<KnowledgeGraphSkeleton />}>
      <KnowledgeGraphContent />
    </Suspense>
  );
}

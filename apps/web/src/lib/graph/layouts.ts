import dagre from "@dagrejs/dagre";
import {
  forceCenter,
  forceCollide,
  forceLink,
  forceManyBody,
  forceSimulation,
  forceX,
  forceY,
  type SimulationLinkDatum,
  type SimulationNodeDatum,
} from "d3-force";
import type { DiffState, GraphEdgeData, GraphNodeData } from "../../types/domain";
import { classifyConfidenceBucket, getBucketMeta } from "./confidence";

export interface NodePosition {
  x: number;
  y: number;
}

export interface LayoutResult {
  positions: Record<string, NodePosition>;
  visibleNodeIds: Set<string>;
}

export interface ClusterBound {
  id: string;
  label: string;
  x: number;
  y: number;
  width: number;
  height: number;
  count: number;
}

interface ForceNodeDatum extends SimulationNodeDatum {
  id: string;
  tier: GraphNodeData["tier"];
  radius: number;
  groupKey: string;
}

interface ForceLinkDatum extends SimulationLinkDatum<ForceNodeDatum> {
  source: string | ForceNodeDatum;
  target: string | ForceNodeDatum;
}

export function computeLayoutFingerprint(
  nodes: GraphNodeData[],
  edges: GraphEdgeData[]
): string {
  const nIds = nodes.map((n) => n.id).sort().join(",");
  const eIds = edges.map((e) => `${e.source}->${e.target}`).sort().join(",");
  return `${nodes.length}:${edges.length}:${hashSeed(`${nIds}|${eIds}`)}`;
}

export function computeClusterBounds(
  nodes: GraphNodeData[],
  positions: Record<string, NodePosition>,
  padding = 46
): ClusterBound[] {
  const byGroup = new Map<string, GraphNodeData[]>();
  for (const n of nodes) {
    const key = n.commercialGroup ?? n.accountId ?? "ungrouped";
    if (!positions[n.id]) continue;
    const list = byGroup.get(key) ?? [];
    list.push(n);
    byGroup.set(key, list);
  }
  const bounds: ClusterBound[] = [];
  for (const [label, groupNodes] of byGroup.entries()) {
    if (groupNodes.length < 2) continue;
    let minX = Infinity;
    let minY = Infinity;
    let maxX = -Infinity;
    let maxY = -Infinity;
    for (const n of groupNodes) {
      const p = positions[n.id];
      const isPerson = n.tier === "PERSON" || n.entityKind === "person";
      const w = isPerson ? 176 : 210;
      const h = isPerson ? 62 : 78;
      minX = Math.min(minX, p.x);
      minY = Math.min(minY, p.y);
      maxX = Math.max(maxX, p.x + w);
      maxY = Math.max(maxY, p.y + h);
    }
    if (Number.isFinite(minX)) {
      bounds.push({
        id: `cluster:${label}`,
        label,
        x: Math.round(minX - padding),
        y: Math.round(minY - padding - 18),
        width: Math.round(maxX - minX + padding * 2),
        height: Math.round(maxY - minY + padding * 2 + 18),
        count: groupNodes.length,
      });
    }
  }
  return bounds.sort((a, b) => a.label.localeCompare(b.label));
}

function hashSeed(input: string): number {
  let h = 2166136261;
  for (let i = 0; i < input.length; i++) {
    h ^= input.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return Math.abs(h >>> 0);
}

function tierRadius(tier: GraphNodeData["tier"]): number {
  switch (tier) {
    case "COMMERCIAL_GROUP":
      return 64;
    case "LEGAL_ENTITY":
      return 56;
    case "TAX_UNIT":
      return 48;
    case "SITE_OR_LAB":
      return 44;
    case "PERSON":
      return 34;
    default:
      return 44;
  }
}

export function computeForceLayout(
  nodes: GraphNodeData[],
  edges: GraphEdgeData[],
  options: { width?: number; height?: number; ticks?: number } = {}
): LayoutResult {
  const visibleNodeIds = new Set(nodes.map((n) => n.id));
  if (nodes.length === 0) {
    return { positions: {}, visibleNodeIds };
  }

  const width = options.width ?? 1280;
  const height = options.height ?? 820;
  const ticks = Math.min(options.ticks ?? 160, 220);

  // Compute deterministic cluster anchor centers per commercialGroup / accountId
  const groupKeys = Array.from(
    new Set(nodes.map((n) => n.commercialGroup ?? n.accountId ?? "default"))
  ).sort();
  const groupCenters = new Map<string, NodePosition>();
  const clusterRadius = groupKeys.length <= 1 ? 0 : Math.min(width, height) * 0.34;
  groupKeys.forEach((key, idx) => {
    const angle = (2 * Math.PI * idx) / Math.max(1, groupKeys.length) - Math.PI / 2;
    groupCenters.set(key, {
      x: width / 2 + Math.cos(angle) * clusterRadius,
      y: height / 2 + Math.sin(angle) * clusterRadius,
    });
  });

  // Deterministic initial placement around conglomerate cluster anchor (zero Math.random)
  const simNodes: ForceNodeDatum[] = nodes.map((n, idx) => {
    const h = hashSeed(`${n.id}:${idx}`);
    const angle = (h % 3600) * (Math.PI / 1800);
    const groupKey = n.commercialGroup ?? n.accountId ?? "default";
    const anchor = groupCenters.get(groupKey) ?? { x: width / 2, y: height / 2 };
    const ring = n.tier === "COMMERCIAL_GROUP" ? 24 : n.tier === "LEGAL_ENTITY" ? 80 : n.tier === "PERSON" ? 165 : 125;
    const jitter = ((h % 100) / 100) * 36;
    return {
      id: n.id,
      tier: n.tier,
      radius: tierRadius(n.tier),
      groupKey,
      x: anchor.x + Math.cos(angle) * (ring + jitter),
      y: anchor.y + Math.sin(angle) * (ring + jitter),
    };
  });

  const simLinks: ForceLinkDatum[] = edges
    .filter((e) => visibleNodeIds.has(e.source) && visibleNodeIds.has(e.target))
    .map((e) => ({ source: e.source, target: e.target }));

  const sim = forceSimulation<ForceNodeDatum>(simNodes)
    .force(
      "link",
      forceLink<ForceNodeDatum, ForceLinkDatum>(simLinks)
        .id((d) => d.id)
        .distance((l) => {
          const s = typeof l.source === "object" ? l.source : undefined;
          const t = typeof l.target === "object" ? l.target : undefined;
          if (s && t && s.groupKey !== t.groupKey) return 260;
          if (s?.tier === "PERSON" || t?.tier === "PERSON") return 110;
          return 150;
        })
        .strength((l) => {
          const s = typeof l.source === "object" ? l.source : undefined;
          const t = typeof l.target === "object" ? l.target : undefined;
          return s && t && s.groupKey !== t.groupKey ? 0.1 : 0.38;
        })
    )
    .force("charge", forceManyBody<ForceNodeDatum>().strength(-340).distanceMax(600))
    .force(
      "clusterX",
      forceX<ForceNodeDatum>((d) => groupCenters.get(d.groupKey)?.x ?? width / 2).strength(
        groupKeys.length > 1 ? 0.14 : 0.04
      )
    )
    .force(
      "clusterY",
      forceY<ForceNodeDatum>((d) => groupCenters.get(d.groupKey)?.y ?? height / 2).strength(
        groupKeys.length > 1 ? 0.14 : 0.04
      )
    )
    .force("center", forceCenter(width / 2, height / 2))
    .force(
      "collide",
      forceCollide<ForceNodeDatum>().radius((d) => d.radius + 14).iterations(2)
    )
    .stop();

  for (let i = 0; i < ticks; i++) {
    sim.tick();
  }

  const positions: Record<string, NodePosition> = {};
  for (const n of simNodes) {
    positions[n.id] = {
      x: Math.round((Number.isFinite(n.x) ? (n.x as number) : width / 2) * 10) / 10,
      y: Math.round((Number.isFinite(n.y) ? (n.y as number) : height / 2) * 10) / 10,
    };
  }
  return { positions, visibleNodeIds };
}

export function computeHierarchyLayout(
  nodes: GraphNodeData[],
  edges: GraphEdgeData[],
  direction: "TB" | "LR" = "TB"
): LayoutResult {
  const visibleNodeIds = new Set(nodes.map((n) => n.id));
  if (nodes.length === 0) {
    return { positions: {}, visibleNodeIds };
  }

  const g = new dagre.graphlib.Graph();
  g.setDefaultEdgeLabel(() => ({}));
  g.setGraph({ rankdir: direction, nodesep: 42, ranksep: 72 });

  for (const n of nodes) {
    const isPerson = n.tier === "PERSON" || n.entityKind === "person";
    g.setNode(n.id, { width: isPerson ? 156 : 196, height: isPerson ? 56 : 74 });
  }
  for (const e of edges) {
    if (visibleNodeIds.has(e.source) && visibleNodeIds.has(e.target)) {
      g.setEdge(e.source, e.target);
    }
  }
  dagre.layout(g);

  const positions: Record<string, NodePosition> = {};
  for (const n of nodes) {
    const placed = g.node(n.id) as { x: number; y: number } | undefined;
    positions[n.id] = placed
      ? { x: Math.round(placed.x * 10) / 10, y: Math.round(placed.y * 10) / 10 }
      : { x: 0, y: 0 };
  }
  return { positions, visibleNodeIds };
}

export function computeEgoLayout(
  nodes: GraphNodeData[],
  edges: GraphEdgeData[],
  focalNodeId: string,
  maxHops = 2
): LayoutResult {
  const nodeMap = new Map(nodes.map((n) => [n.id, n]));
  const adj = new Map<string, Set<string>>();
  for (const n of nodes) adj.set(n.id, new Set());
  for (const e of edges) {
    if (nodeMap.has(e.source) && nodeMap.has(e.target)) {
      adj.get(e.source)?.add(e.target);
      adj.get(e.target)?.add(e.source);
    }
  }

  const focal = nodeMap.has(focalNodeId) ? focalNodeId : nodes[0]?.id;
  if (!focal) {
    return { positions: {}, visibleNodeIds: new Set() };
  }

  const dist = new Map<string, number>([[focal, 0]]);
  const queue: string[] = [focal];
  while (queue.length > 0) {
    const cur = queue.shift() as string;
    const d = dist.get(cur) ?? 0;
    if (d >= maxHops) continue;
    for (const next of adj.get(cur) ?? []) {
      if (!dist.has(next)) {
        dist.set(next, d + 1);
        queue.push(next);
      }
    }
  }

  const visibleNodeIds = new Set(dist.keys());
  const byRing = new Map<number, string[]>();
  for (const [id, d] of dist.entries()) {
    const list = byRing.get(d) ?? [];
    list.push(id);
    byRing.set(d, list);
  }

  const positions: Record<string, NodePosition> = { [focal]: { x: 600, y: 400 } };
  for (const [ring, ids] of byRing.entries()) {
    if (ring === 0) continue;
    ids.sort();
    const radius = ring * 240;
    ids.forEach((id, i) => {
      const angle = (2 * Math.PI * i) / Math.max(1, ids.length) - Math.PI / 2;
      positions[id] = {
        x: Math.round((600 + Math.cos(angle) * radius) * 10) / 10,
        y: Math.round((400 + Math.sin(angle) * radius) * 10) / 10,
      };
    });
  }
  return { positions, visibleNodeIds };
}

export function getDiffRingColor(diffState?: DiffState): string | null {
  switch (diffState) {
    case "added":
      return "var(--color-status-observed)";
    case "modified":
      return "var(--color-status-inference)";
    case "disputed":
      return "var(--color-status-warning)";
    case "superseded":
      return "var(--color-text-muted)";
    default:
      return null;
  }
}

export function getNodeBorderColor(node: GraphNodeData, selected: boolean): string {
  if (selected) return "var(--color-action-primary)";
  if (node.activeFire) return "var(--color-status-danger)";
  if (node.contested || node.diffState === "disputed") return "var(--color-status-warning)";
  const diffColor = getDiffRingColor(node.diffState);
  if (diffColor) return diffColor;
  if (node.tier === "PERSON" || node.entityKind === "person") {
    return node.isChampion
      ? "var(--color-status-observed)"
      : node.isBlocker
        ? "var(--color-status-warning)"
        : "var(--color-accent-cyan)";
  }
  return "var(--color-border-frosted)";
}

export function getEdgeStrokeStyle(edge: GraphEdgeData): {
  stroke: string;
  strokeDasharray?: string;
  strokeWidth: number;
} {
  if (edge.diffState === "disputed") {
    return { stroke: "var(--color-status-warning)", strokeDasharray: "4 3", strokeWidth: 2 };
  }
  if (edge.diffState === "superseded") {
    return { stroke: "var(--color-text-muted)", strokeDasharray: "2 4", strokeWidth: 1.5 };
  }
  if (edge.epistemic === "AI_INFERENCE") {
    return { stroke: "var(--color-status-inference)", strokeDasharray: "5 4", strokeWidth: 1.6 };
  }
  return { stroke: "var(--color-status-observed)", strokeWidth: 1.8 };
}

export function getConfidenceNodeStyle(node: GraphNodeData): {
  background: string;
  color: string;
  borderColor: string;
  borderStyle: "solid" | "dashed" | "dotted";
  borderWidth: number;
  patternClass?: string;
} {
  const bucket = classifyConfidenceBucket(node.confidence ?? null, {
    activeFire: Boolean(node.activeFire),
    hasConflict: Boolean(node.hasConflict || node.contested || node.diffState === "disputed"),
  });
  const meta = getBucketMeta(bucket);
  return {
    background: meta.bgVar,
    color: meta.inkVar,
    borderColor: meta.borderVar,
    borderStyle:
      bucket === "conflict" || node.diffState === "superseded"
        ? "dashed"
        : bucket === "not_checked"
          ? "dotted"
          : "solid",
    borderWidth: bucket === "fire" ? 2.5 : 1.75,
    patternClass: meta.patternClass,
  };
}

export function getConfidenceEdgeStyle(edge: GraphEdgeData): {
  stroke: string;
  strokeDasharray?: string;
  strokeWidth: number;
} {
  const bucket = classifyConfidenceBucket(edge.confidence ?? 0.95, {
    hasConflict: edge.diffState === "disputed",
  });
  const meta = getBucketMeta(bucket);
  if (edge.diffState === "superseded") {
    return { stroke: "var(--color-text-muted)", strokeDasharray: "2 4", strokeWidth: 1.4 };
  }
  if (edge.diffState === "disputed") {
    return { stroke: "var(--color-heat-conflict-border)", strokeDasharray: "4 3", strokeWidth: 2.2 };
  }
  return {
    stroke: meta.borderVar,
    strokeDasharray: edge.epistemic === "AI_INFERENCE" ? "5 4" : undefined,
    strokeWidth: edge.confidence !== undefined && edge.confidence >= 0.95 ? 2.1 : 1.7,
  };
}

export function getMiniMapNodeColor(
  node: GraphNodeData | undefined,
  colorBy: "role" | "confidence",
  theme: "light" | "dark"
): string {
  if (!node) return theme === "dark" ? "#8b70ff" : "#5b3fe8";
  if (colorBy === "confidence") {
    const b = classifyConfidenceBucket(node.confidence ?? null, {
      activeFire: Boolean(node.activeFire),
      hasConflict: Boolean(node.hasConflict || node.contested || node.diffState === "disputed"),
    });
    if (theme === "dark") {
      if (b === "fire") return "#ff708c";
      if (b === "conflict") return "#d9ad5b";
      if (b === "verified") return "#3ee6cd";
      if (b === "high") return "#3ac7bf";
      if (b === "moderate") return "#5aaee6";
      if (b === "low") return "#8b70ff";
      if (b === "very_low") return "#c26188";
      return "#676285";
    }
    if (b === "fire") return "#b42318";
    if (b === "conflict") return "#9a5e00";
    if (b === "verified") return "#096e61";
    if (b === "high") return "#0b7a6c";
    if (b === "moderate") return "#0e6ca3";
    if (b === "low") return "#5b3fe8";
    if (b === "very_low") return "#a62c58";
    return "#717a96";
  }
  if (node.activeFire) return theme === "dark" ? "#ff839b" : "#b42318";
  if (node.contested || node.hasConflict) return theme === "dark" ? "#f2cf8d" : "#9a5e00";
  if (node.tier === "PERSON") return theme === "dark" ? "#64ddf2" : "#036b82";
  return theme === "dark" ? "#8b70ff" : "#5b3fe8";
}

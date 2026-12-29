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

function nodeCardSize(n: GraphNodeData): { w: number; h: number } {
  const isPerson = n.tier === "PERSON" || n.entityKind === "person";
  return isPerson ? { w: 184, h: 66 } : { w: 214, h: 80 };
}

export function computeClusterBounds(
  nodes: GraphNodeData[],
  positions: Record<string, NodePosition>,
  padding = 42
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
      const { w, h } = nodeCardSize(n);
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
        y: Math.round(minY - padding - 20),
        width: Math.round(maxX - minX + padding * 2),
        height: Math.round(maxY - minY + padding * 2 + 20),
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

function tierRank(tier: GraphNodeData["tier"]): number {
  switch (tier) {
    case "COMMERCIAL_GROUP":
      return 0;
    case "LEGAL_ENTITY":
      return 1;
    case "TAX_UNIT":
      return 2;
    case "SITE_OR_LAB":
      return 3;
    case "PERSON":
      return 4;
    default:
      return 2;
  }
}

function resolveRectOverlaps(
  items: Array<{ id: string; x: number; y: number; w: number; h: number }>,
  gapX = 28,
  gapY = 26,
  iterations = 48
): void {
  for (let iter = 0; iter < iterations; iter++) {
    let moved = false;
    for (let i = 0; i < items.length; i++) {
      for (let j = i + 1; j < items.length; j++) {
        const a = items[i];
        const b = items[j];
        const acx = a.x + a.w / 2;
        const acy = a.y + a.h / 2;
        const bcx = b.x + b.w / 2;
        const bcy = b.y + b.h / 2;
        const dx = bcx - acx;
        const dy = bcy - acy;
        const overlapX = (a.w + b.w) / 2 + gapX - Math.abs(dx);
        const overlapY = (a.h + b.h) / 2 + gapY - Math.abs(dy);
        if (overlapX > 0 && overlapY > 0) {
          moved = true;
          if (overlapX < overlapY) {
            const sign = dx === 0 ? (i < j ? -1 : 1) : Math.sign(dx);
            const push = overlapX / 2 + 0.5;
            a.x -= sign * push;
            b.x += sign * push;
          } else {
            const sign = dy === 0 ? (i < j ? -1 : 1) : Math.sign(dy);
            const push = overlapY / 2 + 0.5;
            a.y -= sign * push;
            b.y += sign * push;
          }
        }
      }
    }
    if (!moved) break;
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

  const ticks = Math.min(options.ticks ?? 140, 200);
  const hullPadding = 42;
  const hullTopHeader = 20;
  const clusterGap = 96;

  // Group nodes deterministically by commercialGroup / accountId
  const byGroup = new Map<string, GraphNodeData[]>();
  for (const n of nodes) {
    const key = n.commercialGroup ?? n.accountId ?? "default";
    const list = byGroup.get(key) ?? [];
    list.push(n);
    byGroup.set(key, list);
  }
  const groupKeys = Array.from(byGroup.keys()).sort();

  interface PackedCluster {
    key: string;
    rects: Array<{ id: string; x: number; y: number; w: number; h: number }>;
    boxW: number;
    boxH: number;
  }

  const clusters: PackedCluster[] = groupKeys.map((key) => {
    const gNodes = (byGroup.get(key) ?? []).slice().sort((a, b) => {
      const rDiff = tierRank(a.tier) - tierRank(b.tier);
      return rDiff !== 0 ? rDiff : a.id.localeCompare(b.id);
    });
    const gIds = new Set(gNodes.map((n) => n.id));

    // Local force layout per cluster so internal relationships stay tight & readable
    const simNodes: ForceNodeDatum[] = gNodes.map((n, idx) => {
      const h = hashSeed(`${n.id}:${idx}`);
      const angle = (h % 3600) * (Math.PI / 1800);
      const { w, h: nh } = nodeCardSize(n);
      const rank = tierRank(n.tier);
      const rad = Math.hypot(w / 2, nh / 2) + 18;
      return {
        id: n.id,
        tier: n.tier,
        radius: Math.max(tierRadius(n.tier), rad),
        groupKey: key,
        x: Math.cos(angle) * (40 + rank * 65),
        y: rank * 115 + Math.sin(angle) * 28,
      };
    });

    const simLinks: ForceLinkDatum[] = edges
      .filter((e) => gIds.has(e.source) && gIds.has(e.target))
      .map((e) => ({ source: e.source, target: e.target }));

    const sim = forceSimulation<ForceNodeDatum>(simNodes)
      .force(
        "link",
        forceLink<ForceNodeDatum, ForceLinkDatum>(simLinks)
          .id((d) => d.id)
          .distance(190)
          .strength(0.35)
      )
      .force("charge", forceManyBody<ForceNodeDatum>().strength(-420).distanceMax(650))
      .force("yBias", forceY<ForceNodeDatum>((d) => tierRank(d.tier) * 110).strength(0.22))
      .force("xCenter", forceX<ForceNodeDatum>(0).strength(0.08))
      .force("center", forceCenter(0, 0))
      .force(
        "collide",
        forceCollide<ForceNodeDatum>().radius((d) => d.radius + 12).iterations(3)
      )
      .stop();

    for (let i = 0; i < ticks; i++) {
      sim.tick();
    }

    const rects = gNodes.map((n, i) => {
      const sn = simNodes[i];
      const { w, h } = nodeCardSize(n);
      return {
        id: n.id,
        x: (Number.isFinite(sn.x) ? (sn.x as number) : 0) - w / 2,
        y: (Number.isFinite(sn.y) ? (sn.y as number) : 0) - h / 2,
        w,
        h,
      };
    });

    // Guarantee zero card-to-card overlap inside the cluster box
    resolveRectOverlaps(rects, 28, 24, 56);

    let minX = Infinity;
    let minY = Infinity;
    let maxX = -Infinity;
    let maxY = -Infinity;
    for (const r of rects) {
      minX = Math.min(minX, r.x);
      minY = Math.min(minY, r.y);
      maxX = Math.max(maxX, r.x + r.w);
      maxY = Math.max(maxY, r.y + r.h);
    }

    // Shift node coordinates so the outer hull top-left is exactly (0, 0)
    const shiftX = hullPadding - minX;
    const shiftY = hullPadding + hullTopHeader - minY;
    for (const r of rects) {
      r.x += shiftX;
      r.y += shiftY;
    }

    return {
      key,
      rects,
      boxW: Math.ceil(maxX - minX + hullPadding * 2),
      boxH: Math.ceil(maxY - minY + hullPadding * 2 + hullTopHeader),
    };
  });

  // Sort largest clusters first for balanced shelf packing (zero inter-cluster hull collision!)
  clusters.sort((a, b) => b.boxW * b.boxH - a.boxW * a.boxH || a.key.localeCompare(b.key));
  const totalArea = clusters.reduce((sum, c) => sum + (c.boxW + clusterGap) * (c.boxH + clusterGap), 0);
  const widest = Math.max(...clusters.map((c) => c.boxW), 600);
  const targetRowWidth = Math.max(widest, Math.sqrt(totalArea) * 1.45);

  const rows: Array<{ items: PackedCluster[]; width: number; height: number }> = [];
  let curItems: PackedCluster[] = [];
  let curW = 0;
  let curH = 0;

  for (const c of clusters) {
    const nextW = curItems.length === 0 ? c.boxW : curW + clusterGap + c.boxW;
    if (curItems.length > 0 && nextW > targetRowWidth) {
      rows.push({ items: curItems, width: curW, height: curH });
      curItems = [c];
      curW = c.boxW;
      curH = c.boxH;
    } else {
      curItems.push(c);
      curW = nextW;
      curH = Math.max(curH, c.boxH);
    }
  }
  if (curItems.length > 0) {
    rows.push({ items: curItems, width: curW, height: curH });
  }

  const maxRowW = Math.max(...rows.map((r) => r.width), 0);
  const positions: Record<string, NodePosition> = {};
  let cursorY = 0;

  for (const row of rows) {
    let cursorX = (maxRowW - row.width) / 2;
    for (const c of row.items) {
      const offsetY = (row.height - c.boxH) / 2;
      for (const r of c.rects) {
        positions[r.id] = {
          x: Math.round((cursorX + r.x) * 10) / 10,
          y: Math.round((cursorY + offsetY + r.y) * 10) / 10,
        };
      }
      cursorX += c.boxW + clusterGap;
    }
    cursorY += row.height + clusterGap;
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
  if (!node) return theme === "dark" ? "#3cb4ac" : "#172338";
  if (colorBy === "confidence") {
    const b = classifyConfidenceBucket(node.confidence ?? null, {
      activeFire: Boolean(node.activeFire),
      hasConflict: Boolean(node.hasConflict || node.contested || node.diffState === "disputed"),
    });
    if (theme === "dark") {
      if (b === "fire") return "#e06d7a";
      if (b === "conflict") return "#d9ad5b";
      if (b === "verified") return "#3cb4ac";
      if (b === "high") return "#2c8a86";
      if (b === "moderate") return "#5a9ed1";
      if (b === "low") return "#c9973e";
      if (b === "very_low") return "#c45c72";
      return "#4f627f";
    }
    if (b === "fire") return "#b42318";
    if (b === "conflict") return "#a66300";
    if (b === "verified") return "#147d78";
    if (b === "high") return "#2a968f";
    if (b === "moderate") return "#2c6a98";
    if (b === "low") return "#b7821b";
    if (b === "very_low") return "#b44353";
    return "#98a2b3";
  }
  if (node.activeFire) return theme === "dark" ? "#e06d7a" : "#b42318";
  if (node.contested || node.hasConflict) return theme === "dark" ? "#d9ad5b" : "#a66300";
  if (node.tier === "PERSON") return theme === "dark" ? "#72b3e3" : "#1e4e79";
  return theme === "dark" ? "#3cb4ac" : "#172338";
}

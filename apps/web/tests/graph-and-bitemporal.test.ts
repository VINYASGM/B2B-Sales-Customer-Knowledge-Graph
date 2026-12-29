import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { CkgApiClient } from "../src/lib/api/client";
import type { GraphEdgeData, GraphNodeData } from "../src/types/domain";
import {
  computeEgoLayout,
  computeForceLayout,
  computeHierarchyLayout,
} from "../src/lib/graph/layouts";

function makeSyntheticGraph(count: number): {
  nodes: GraphNodeData[];
  edges: GraphEdgeData[];
} {
  const nodes: GraphNodeData[] = [];
  const edges: GraphEdgeData[] = [];
  for (let i = 0; i < count; i++) {
    const isPerson = i % 2 === 1;
    nodes.push({
      id: `n-${i}`,
      label: `Node ${i}`,
      tier: isPerson ? "PERSON" : i % 4 === 0 ? "COMMERCIAL_GROUP" : "LEGAL_ENTITY",
      entityKind: isPerson ? "person" : "company",
      hop: i === 0 ? 0 : i < 10 ? 1 : 2,
      relationship: isPerson ? "champion" : "owns",
      provenanceId: `prov-${i}`,
    });
    if (i > 0) {
      edges.push({
        id: `e-${i}`,
        source: `n-${Math.floor((i - 1) / 2)}`,
        target: `n-${i}`,
        label: isPerson ? "works_at" : "owns",
        epistemic: i % 3 === 0 ? "AI_INFERENCE" : "OBSERVED_FACT",
        provenanceId: `prov-${i}`,
      });
    }
  }
  return { nodes, edges };
}

test("computeForceLayout, computeHierarchyLayout, and computeEgoLayout return deterministic finite positions", () => {
  const empty = computeForceLayout([], []);
  assert.deepEqual(empty.positions, {});

  const { nodes, edges } = makeSyntheticGraph(150);
  const f1 = computeForceLayout(nodes, edges, { width: 1200, height: 800, ticks: 120 });
  const f2 = computeForceLayout(nodes, edges, { width: 1200, height: 800, ticks: 120 });
  assert.equal(Object.keys(f1.positions).length, 150);
  for (const n of nodes) {
    const p1 = f1.positions[n.id];
    const p2 = f2.positions[n.id];
    assert.ok(p1 && Number.isFinite(p1.x) && Number.isFinite(p1.y));
    assert.equal(p1.x, p2.x);
    assert.equal(p1.y, p2.y);
  }

  const h = computeHierarchyLayout(nodes.slice(0, 20), edges.slice(0, 19), "TB");
  assert.equal(Object.keys(h.positions).length, 20);
  for (const pos of Object.values(h.positions)) {
    assert.ok(Number.isFinite(pos.x) && Number.isFinite(pos.y));
  }

  const ego = computeEgoLayout(nodes.slice(0, 30), edges.slice(0, 29), "n-0", 1);
  assert.ok(ego.visibleNodeIds.has("n-0"));
  assert.ok(ego.visibleNodeIds.size < 30);
  for (const id of ego.visibleNodeIds) {
    const pos = ego.positions[id];
    assert.ok(pos && Number.isFinite(pos.x) && Number.isFinite(pos.y));
  }
});

test("CkgApiClient emits exact query strings for global graph, dual bi-temporal account, evidence, and samples", async () => {
  const calls: Array<{ url: string; method: string; body?: string }> = [];
  const origFetch = globalThis.fetch;
  globalThis.fetch = async (input, init) => {
    const url = String(input);
    calls.push({ url, method: init?.method ?? "GET", body: init?.body ? String(init.body) : undefined });
    if (url.includes("/samples/flat-csv")) {
      return new Response("name,pan\nTest,AABCT1234K\n", { status: 200 });
    }
    return new Response(JSON.stringify({ ok: true }), { status: 200 });
  };

  try {
    const client = new CkgApiClient({ useDemoFixtures: false });
    await client.getGlobalGraph({
      asOf: "2025-06-01",
      systemAsOf: "2025-07-01",
      compareAsOf: "2024-06-01",
      conglomerate: "Bajaj Engineering Holdings",
      entityKind: "company",
      onlyFires: true,
    });
    await client.getAccount("bajaj-precision-robotics", {
      asOf: "2025-06-01",
      systemAsOf: "2025-07-01",
    });
    await client.getEvidenceBundle("bajaj-precision-robotics", { nodeId: "bpr-legal" });
    await client.reviewEvidence("bajaj-precision-robotics", "prov-1", {
      action: "verified",
      note: "Checked",
    });
    const csv = await client.downloadOnboardingSample("flat-csv");
    assert.ok(csv.includes("name,pan"));

    assert.ok(calls[0].url.startsWith("/api/graph?"));
    assert.ok(calls[0].url.includes("as_of=2025-06-01"));
    assert.ok(calls[0].url.includes("system_as_of=2025-07-01"));
    assert.ok(calls[0].url.includes("compare_as_of=2024-06-01"));
    assert.ok(calls[0].url.includes("entity_kind=company"));
    assert.ok(calls[0].url.includes("only_fires=true"));

    assert.ok(calls[1].url.includes("/api/accounts/bajaj-precision-robotics?"));
    assert.ok(calls[1].url.includes("as_of=2025-06-01"));
    assert.ok(calls[1].url.includes("system_as_of=2025-07-01"));

    assert.equal(calls[2].url, "/api/accounts/bajaj-precision-robotics/evidence?node_id=bpr-legal");
    assert.equal(calls[3].url, "/api/accounts/bajaj-precision-robotics/evidence/prov-1/review");
    assert.equal(calls[3].method, "POST");
    assert.deepEqual(JSON.parse(calls[3].body ?? "{}"), { action: "verified", note: "Checked" });
  } finally {
    globalThis.fetch = origFetch;
  }
});

test("globals.css defines distinct dark and light theme token blocks", () => {
  const cssPath = path.resolve(process.cwd(), "apps/web/src/app/globals.css");
  const fallbackPath = path.resolve(process.cwd(), "src/app/globals.css");
  const target = fs.existsSync(cssPath) ? cssPath : fallbackPath;
  const css = fs.readFileSync(target, "utf-8");

  assert.ok(css.includes(".light") || css.includes(":root"), "Missing light theme selector");
  assert.ok(css.includes(".dark"), "Missing dark theme selector");
  assert.ok(css.includes("#f4f6fa"), "Missing light theme --color-canvas-bg (#f4f6fa)");
  assert.ok(css.includes("#0b0a16"), "Missing dark theme --color-canvas-bg (#0b0a16)");
  assert.ok(css.includes("--color-edge-label-bg"), "Missing --color-edge-label-bg token");
  assert.ok(css.includes("--xy-minimap-background-color"), "Missing --xy-minimap-background-color override");
  assert.ok(css.includes("--xy-minimap-mask-background-color"), "Missing --xy-minimap-mask-background-color override");
});

test("GlobalGraphCanvas passes explicit node dimensions, colorMode, and themed MiniMap props", () => {
  const canvasPath = path.resolve(process.cwd(), "apps/web/src/components/GlobalGraphCanvas.tsx");
  const fallbackPath = path.resolve(process.cwd(), "src/components/GlobalGraphCanvas.tsx");
  const src = fs.readFileSync(fs.existsSync(canvasPath) ? canvasPath : fallbackPath, "utf-8");

  assert.ok(src.includes("colorMode={theme}"), "Missing ReactFlow colorMode={theme}");
  assert.ok(src.includes("initialWidth: nodeWidth"), "Missing top-level initialWidth for MiniMap nodeHasDimensions");
  assert.ok(src.includes("initialHeight: nodeHeight"), "Missing top-level initialHeight for MiniMap nodeHasDimensions");
  assert.ok(src.includes("bgColor={theme ==="), "Missing themed MiniMap bgColor");
  assert.ok(src.includes("maskColor={theme ==="), "Missing themed MiniMap maskColor");
});

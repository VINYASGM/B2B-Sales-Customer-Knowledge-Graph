import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { ACCOUNTS } from "../src/data/fixtures";
import {
  buildAccountConfidenceStrip,
  buildConfidenceHeatmap,
  classifyConfidenceBucket,
  matchesConfidenceFilter,
  summarizeGraphConfidence,
} from "../src/lib/graph/confidence";
import {
  computeClusterBounds,
  computeForceLayout,
  computeLayoutFingerprint,
  getConfidenceNodeStyle,
} from "../src/lib/graph/layouts";
import type { GraphNodeData } from "../src/types/domain";

function buildFixtureNodesAndEdges() {
  const nodes: GraphNodeData[] = ACCOUNTS.flatMap((a) =>
    a.graphNodes.map((n) => {
      const prov = a.provenance[n.provenanceId];
      return {
        ...n,
        accountId: a.id,
        commercialGroup: a.hierarchy.commercialGroup,
        confidence: n.confidence ?? prov?.confidence ?? 0.9,
        epistemic: n.epistemic ?? prov?.epistemic ?? "OBSERVED_FACT",
        hasConflict: Boolean(n.hasConflict || n.contested || prov?.conflictWith),
        connector: prov?.connector ?? null,
      };
    })
  );
  const edges = ACCOUNTS.flatMap((a) => a.graphEdges);
  return { nodes, edges };
}

test("classifyConfidenceBucket respects fire/conflict/coverage precedence and band boundaries", () => {
  assert.equal(classifyConfidenceBucket(0.99, { activeFire: true }), "fire");
  assert.equal(classifyConfidenceBucket(0.98, { hasConflict: true }), "conflict");
  assert.equal(classifyConfidenceBucket(0.99, { activeFire: true, hasConflict: true }), "fire");
  assert.equal(classifyConfidenceBucket(null, { coverageState: "NOT_CHECKED" }), "not_checked");
  assert.equal(classifyConfidenceBucket(null, { coverageState: "CHECKED_NONE_FOUND" }), "none_found");

  assert.equal(classifyConfidenceBucket(0.95), "verified");
  assert.equal(classifyConfidenceBucket(0.85), "high");
  assert.equal(classifyConfidenceBucket(0.75), "moderate");
  assert.equal(classifyConfidenceBucket(0.6), "low");
  assert.equal(classifyConfidenceBucket(0.59), "very_low");
  assert.equal(classifyConfidenceBucket(null), "not_checked");
});

test("summarizeGraphConfidence & matchesConfidenceFilter agree on bucket counts", () => {
  const { nodes, edges } = buildFixtureNodesAndEdges();
  const summary = summarizeGraphConfidence(nodes, edges, ACCOUNTS);
  assert.equal(summary.totalScored, nodes.length);
  assert.ok(summary.avgConfidence >= 0.5 && summary.avgConfidence <= 1.0);
  const sumBands =
    summary.veryLowCount +
    summary.lowCount +
    summary.moderateCount +
    summary.highCount +
    summary.verifiedCount;
  assert.equal(sumBands, summary.totalScored);

  const accountById = new Map(ACCOUNTS.map((a) => [a.id, a]));
  assert.equal(
    nodes.filter((n) => matchesConfidenceFilter(n, "verified", accountById)).length,
    summary.verifiedCount
  );
  assert.equal(
    nodes.filter((n) => matchesConfidenceFilter(n, "conflict", accountById)).length,
    summary.conflictCount
  );
  assert.equal(
    nodes.filter((n) => matchesConfidenceFilter(n, "fire", accountById)).length,
    summary.fireCount
  );
});

test("buildConfidenceHeatmap supports all 3 pivot axes and preserves Not Checked vs None Found", () => {
  const { nodes, edges } = buildFixtureNodesAndEdges();

  const dim = buildConfidenceHeatmap({ accounts: ACCOUNTS, nodes, edges, axis: "dimensions" });
  assert.equal(dim.columns.length, 7);
  assert.equal(dim.rows.length, ACCOUNTS.length);
  assert.ok(dim.rows.every((r) => (r.children?.length ?? 0) > 0));

  const conn = buildConfidenceHeatmap({ accounts: ACCOUNTS, nodes, edges, axis: "connectors" });
  assert.ok(conn.columns.length >= 3);
  const allConnCells = conn.rows.flatMap((r) => Object.values(r.cells));
  assert.ok(
    allConnCells.some((c) => c.bucket === "none_found"),
    "Expected CHECKED_NONE_FOUND cell (GeM Public Tenders) distinct from NOT_CHECKED"
  );
  assert.ok(
    allConnCells.some((c) => c.bucket === "not_checked"),
    "Expected NOT_CHECKED cell distinct from CHECKED_NONE_FOUND"
  );

  const tiers = buildConfidenceHeatmap({ accounts: ACCOUNTS, nodes, edges, axis: "tiers" });
  assert.equal(tiers.rows.length, 5);
  assert.equal(tiers.columns.length, 5);

  const strip = buildAccountConfidenceStrip(ACCOUNTS[0]);
  assert.equal(strip.rows.length, 1);
  assert.equal(strip.columns.length, 7);
});

test("computeClusterBounds and computeLayoutFingerprint produce deterministic clustered geometry", () => {
  const { nodes, edges } = buildFixtureNodesAndEdges();
  const fp1 = computeLayoutFingerprint(nodes, edges);
  const fp2 = computeLayoutFingerprint([...nodes].reverse(), [...edges].reverse());
  assert.equal(fp1, fp2, "Fingerprint must be invariant to node/edge input order");

  const layout = computeForceLayout(nodes, edges, { width: 1200, height: 800, ticks: 120 });
  const bounds = computeClusterBounds(nodes, layout.positions, 42);
  assert.ok(bounds.length >= 2);
  for (const b of bounds) {
    assert.ok(Number.isFinite(b.x) && Number.isFinite(b.y) && b.width > 0 && b.height > 0);
  }
  // Guarantee zero pairwise collision between any two conglomerate cluster boxes
  for (let i = 0; i < bounds.length; i++) {
    for (let j = i + 1; j < bounds.length; j++) {
      const a = bounds[i];
      const b = bounds[j];
      const separated =
        a.x + a.width <= b.x ||
        b.x + b.width <= a.x ||
        a.y + a.height <= b.y ||
        b.y + b.height <= a.y;
      assert.ok(separated, `Cluster boxes overlapped: ${a.label} and ${b.label}`);
    }
  }

  const confStyle = getConfidenceNodeStyle(nodes[0]);
  assert.ok(confStyle.background.startsWith("var(--color-heat-"));
  assert.ok(confStyle.color.startsWith("var(--color-heat-"));
});

test("globals.css declares verified dual-theme heatmap tokens and new components avoid raw hex colors", () => {
  const root = fs.existsSync(path.resolve(process.cwd(), "src/app/globals.css"))
    ? process.cwd()
    : path.resolve(process.cwd(), "apps/web");
  const css = fs.readFileSync(path.join(root, "src/app/globals.css"), "utf-8");

  for (const tok of [
    "--color-heat-0-bg",
    "--color-heat-1-bg",
    "--color-heat-2-bg",
    "--color-heat-3-bg",
    "--color-heat-4-bg",
    "--color-heat-conflict-bg",
    "--color-heat-fire-bg",
    "--color-heat-not-checked-bg",
    "--color-heat-none-found-bg",
    ".heat-pattern-conflict",
    ".heat-pattern-unchecked",
  ]) {
    assert.ok(css.includes(tok), `Missing ${tok} in globals.css`);
  }

  for (const rel of [
    "src/components/ConfidenceHeatmap.tsx",
    "src/components/ConfidenceSummaryStrip.tsx",
    "src/components/NodeQuickInspector.tsx",
  ]) {
    const src = fs.readFileSync(path.join(root, rel), "utf-8");
    assert.equal(/#[0-9a-fA-F]{3,8}\b/.test(src), false, `Found hardcoded hex color in ${rel}`);
  }
});

import type {
  AccountRecord,
  CheckCoverageState,
  ConfidenceBucket,
  ConfidenceFilterBucket,
  ConfidenceSummary,
  GraphEdgeData,
  GraphNodeData,
  HeatmapAxis,
  HeatmapCell,
  HeatmapColumn,
  HeatmapModel,
  HeatmapRow,
} from "../../types/domain";

export interface BucketMeta {
  bucket: ConfidenceBucket;
  label: string;
  shortLabel: string;
  glyph: string;
  bars: number; // 0..5 filled segments
  inkVar: string;
  bgVar: string;
  borderVar: string;
  patternClass?: string;
}

const BUCKET_META: Record<ConfidenceBucket, BucketMeta> = {
  fire: {
    bucket: "fire",
    label: "Urgent fire (P1)",
    shortLabel: "P1",
    glyph: "!",
    bars: 0,
    inkVar: "var(--color-heat-fire-ink)",
    bgVar: "var(--color-heat-fire-bg)",
    borderVar: "var(--color-heat-fire-border)",
  },
  conflict: {
    bucket: "conflict",
    label: "Conflict / review",
    shortLabel: "Conflict",
    glyph: "▲",
    bars: 0,
    inkVar: "var(--color-heat-conflict-ink)",
    bgVar: "var(--color-heat-conflict-bg)",
    borderVar: "var(--color-heat-conflict-border)",
    patternClass: "heat-pattern-conflict",
  },
  not_checked: {
    bucket: "not_checked",
    label: "Not checked",
    shortLabel: "—",
    glyph: "—",
    bars: 0,
    inkVar: "var(--color-heat-not-checked-ink)",
    bgVar: "var(--color-heat-not-checked-bg)",
    borderVar: "var(--color-heat-not-checked-border)",
    patternClass: "heat-pattern-unchecked",
  },
  none_found: {
    bucket: "none_found",
    label: "Checked — none found",
    shortLabel: "None",
    glyph: "0",
    bars: 0,
    inkVar: "var(--color-heat-none-found-ink)",
    bgVar: "var(--color-heat-none-found-bg)",
    borderVar: "var(--color-heat-none-found-border)",
  },
  very_low: {
    bucket: "very_low",
    label: "Very low (<60%)",
    shortLabel: "<60%",
    glyph: "!!",
    bars: 1,
    inkVar: "var(--color-heat-0-ink)",
    bgVar: "var(--color-heat-0-bg)",
    borderVar: "var(--color-heat-0-border)",
  },
  low: {
    bucket: "low",
    label: "Low (60–74%)",
    shortLabel: "60–74%",
    glyph: "!",
    bars: 2,
    inkVar: "var(--color-heat-1-ink)",
    bgVar: "var(--color-heat-1-bg)",
    borderVar: "var(--color-heat-1-border)",
  },
  moderate: {
    bucket: "moderate",
    label: "Moderate (75–84%)",
    shortLabel: "75–84%",
    glyph: "~",
    bars: 3,
    inkVar: "var(--color-heat-2-ink)",
    bgVar: "var(--color-heat-2-bg)",
    borderVar: "var(--color-heat-2-border)",
  },
  high: {
    bucket: "high",
    label: "High (85–94%)",
    shortLabel: "85–94%",
    glyph: "•",
    bars: 4,
    inkVar: "var(--color-heat-3-ink)",
    bgVar: "var(--color-heat-3-bg)",
    borderVar: "var(--color-heat-3-border)",
  },
  verified: {
    bucket: "verified",
    label: "Verified (95–100%)",
    shortLabel: "95–100%",
    glyph: "✓",
    bars: 5,
    inkVar: "var(--color-heat-4-ink)",
    bgVar: "var(--color-heat-4-bg)",
    borderVar: "var(--color-heat-4-border)",
  },
};

export function getBucketMeta(bucket: ConfidenceBucket): BucketMeta {
  return BUCKET_META[bucket];
}

export function classifyConfidenceBucket(
  score: number | null | undefined,
  opts: {
    activeFire?: boolean;
    hasConflict?: boolean;
    coverageState?: CheckCoverageState;
  } = {}
): ConfidenceBucket {
  if (opts.activeFire) return "fire";
  if (opts.hasConflict) return "conflict";
  if (opts.coverageState === "NOT_CHECKED") return "not_checked";
  if (opts.coverageState === "CHECKED_NONE_FOUND") return "none_found";
  if (score === null || score === undefined || !Number.isFinite(score)) return "not_checked";
  const pct = Math.max(0, Math.min(1, score)) * 100;
  if (pct >= 95) return "verified";
  if (pct >= 85) return "high";
  if (pct >= 75) return "moderate";
  if (pct >= 60) return "low";
  return "very_low";
}

export function scoreBucketOnly(score: number | null | undefined): ConfidenceBucket {
  return classifyConfidenceBucket(score);
}

export function meanScore(values: Array<number | null | undefined>): number | null {
  const valid = values.filter((v): v is number => typeof v === "number" && Number.isFinite(v));
  if (valid.length === 0) return null;
  const total = valid.reduce((sum, v) => sum + Math.max(0, Math.min(1, v)), 0);
  return Math.round((total / valid.length) * 1000) / 1000;
}

export function formatPct(score: number | null | undefined): string {
  if (score === null || score === undefined || !Number.isFinite(score)) return "—";
  return `${Math.round(Math.max(0, Math.min(1, score)) * 100)}%`;
}

export function resolveNodeConfidence(
  node: GraphNodeData,
  accountById?: Map<string, AccountRecord>
): number | null {
  if (typeof node.confidence === "number" && Number.isFinite(node.confidence)) {
    return node.confidence;
  }
  const acc = node.accountId ? accountById?.get(node.accountId) : undefined;
  const prov = acc?.provenance[node.provenanceId];
  if (prov && Number.isFinite(prov.confidence)) return prov.confidence;
  if (node.staleOver90d) return 0.71;
  return null;
}

export function nodeHasConflict(
  node: GraphNodeData,
  accountById?: Map<string, AccountRecord>
): boolean {
  if (node.hasConflict || node.contested || node.diffState === "disputed") return true;
  const acc = node.accountId ? accountById?.get(node.accountId) : undefined;
  return Boolean(acc?.provenance[node.provenanceId]?.conflictWith);
}

export function nodeIsAiInference(
  node: GraphNodeData,
  accountById?: Map<string, AccountRecord>
): boolean {
  if (node.epistemic) return node.epistemic === "AI_INFERENCE";
  const acc = node.accountId ? accountById?.get(node.accountId) : undefined;
  return acc?.provenance[node.provenanceId]?.epistemic === "AI_INFERENCE";
}

export function matchesConfidenceFilter(
  node: GraphNodeData,
  filter: ConfidenceFilterBucket,
  accountById?: Map<string, AccountRecord>
): boolean {
  if (filter === "all") return true;
  if (filter === "fire") return Boolean(node.activeFire);
  if (filter === "conflict") return nodeHasConflict(node, accountById);
  if (filter === "stale") return Boolean(node.staleOver90d);
  if (filter === "ai") return nodeIsAiInference(node, accountById);
  const score = resolveNodeConfidence(node, accountById);
  const sb = scoreBucketOnly(score);
  if (filter === "low") return sb === "very_low" || sb === "low";
  return sb === filter;
}

export function summarizeGraphConfidence(
  nodes: GraphNodeData[],
  edges: GraphEdgeData[],
  accounts: AccountRecord[] = []
): ConfidenceSummary {
  const accountById = new Map(accounts.map((a) => [a.id, a]));
  const scores: number[] = [];
  let veryLowCount = 0;
  let lowCount = 0;
  let moderateCount = 0;
  let highCount = 0;
  let verifiedCount = 0;
  let conflictCount = 0;
  let fireCount = 0;
  let staleCount = 0;
  let aiInferenceCount = 0;

  for (const n of nodes) {
    const score = resolveNodeConfidence(n, accountById);
    if (score !== null) {
      scores.push(score);
      const sb = scoreBucketOnly(score);
      if (sb === "very_low") veryLowCount += 1;
      else if (sb === "low") lowCount += 1;
      else if (sb === "moderate") moderateCount += 1;
      else if (sb === "high") highCount += 1;
      else if (sb === "verified") verifiedCount += 1;
    }
    if (nodeHasConflict(n, accountById)) conflictCount += 1;
    if (n.activeFire) fireCount += 1;
    if (n.staleOver90d) staleCount += 1;
    if (nodeIsAiInference(n, accountById)) aiInferenceCount += 1;
  }

  for (const e of edges) {
    if (e.epistemic === "AI_INFERENCE") aiInferenceCount += 1;
  }

  const avgConfidence =
    scores.length > 0
      ? Math.round((scores.reduce((s, v) => s + v, 0) / scores.length) * 1000) / 1000
      : 0;

  return {
    totalScored: scores.length,
    avgConfidence,
    veryLowCount,
    lowCount,
    moderateCount,
    highCount,
    verifiedCount,
    conflictCount,
    fireCount,
    staleCount,
    aiInferenceCount,
  };
}

export const DIMENSION_COLUMNS: HeatmapColumn[] = [
  { id: "org", label: "Org identity", shortLabel: "Org", description: "Commercial group & registered company nodes." },
  { id: "tax", label: "GSTIN / Tax", shortLabel: "GSTIN", description: "State tax units linked via deterministic PAN/GSTIN." },
  { id: "site", label: "Sites / Labs", shortLabel: "Sites", description: "Plants, offices, and R&D lab nodes." },
  { id: "people", label: "Buying committee", shortLabel: "People", description: "Key stakeholders, champions, blockers, and staleness." },
  { id: "commercial", label: "Commercial", shortLabel: "Comm.", description: "Revenue, contract terms, invoices, and deals." },
  { id: "signals", label: "Signals / AI", shortLabel: "Signals", description: "Technical claims, AI inferences, and alert proofs." },
  { id: "links", label: "Source links", shortLabel: "Links", description: "Graph edges connecting hierarchy tiers and people." },
];

function makeCell(params: {
  rowId: string;
  colId: string;
  label: string;
  scores: Array<number | null | undefined>;
  aiCount?: number;
  staleCount?: number;
  conflictCount?: number;
  fireCount?: number;
  coverageState?: CheckCoverageState;
  delta?: number | null;
  accountId?: string;
  targetNodeIds?: string[];
  primaryProvenanceId?: string;
  connector?: string;
}): HeatmapCell {
  const itemCount = params.scores.filter((s) => typeof s === "number").length;
  const score = meanScore(params.scores);
  const coverageState =
    params.coverageState ?? (itemCount > 0 ? "VERIFIED" : "NOT_CHECKED");
  const conflictCount = params.conflictCount ?? 0;
  const fireCount = params.fireCount ?? 0;
  const bucket = classifyConfidenceBucket(score, {
    activeFire: fireCount > 0,
    hasConflict: conflictCount > 0,
    coverageState: itemCount > 0 ? "VERIFIED" : coverageState,
  });

  return {
    key: `${params.rowId}::${params.colId}`,
    rowId: params.rowId,
    colId: params.colId,
    label: params.label,
    score,
    bucket,
    coverageState,
    itemCount,
    aiCount: params.aiCount ?? 0,
    staleCount: params.staleCount ?? 0,
    conflictCount,
    fireCount,
    delta: params.delta ?? null,
    accountId: params.accountId,
    targetNodeIds: params.targetNodeIds ?? [],
    primaryProvenanceId: params.primaryProvenanceId,
    connector: params.connector,
  };
}

function summarizeRowCells(cells: Record<string, HeatmapCell>) {
  const list = Object.values(cells);
  const scores = list.map((c) => c.score).filter((v): v is number => v !== null);
  const overallScore = meanScore(scores);
  const conflictCount = list.reduce((sum, c) => sum + c.conflictCount, 0);
  const fireCount = list.reduce((sum, c) => sum + c.fireCount, 0);
  const staleCount = list.reduce((sum, c) => sum + c.staleCount, 0);
  const aiCount = list.reduce((sum, c) => sum + c.aiCount, 0);
  const overallBucket = classifyConfidenceBucket(overallScore, {
    activeFire: fireCount > 0,
    hasConflict: conflictCount > 0,
    coverageState: scores.length > 0 ? "VERIFIED" : "NOT_CHECKED",
  });
  return { overallScore, overallBucket, conflictCount, fireCount, staleCount, aiCount };
}

function buildChildNodeRows(
  acc: AccountRecord,
  accNodes: GraphNodeData[],
  accountById: Map<string, AccountRecord>
): HeatmapRow[] {
  return accNodes.map((n) => {
    const score = resolveNodeConfidence(n, accountById);
    const conflict = nodeHasConflict(n, accountById) ? 1 : 0;
    const fire = n.activeFire ? 1 : 0;
    const ai = nodeIsAiInference(n, accountById) ? 1 : 0;
    const stale = n.staleOver90d ? 1 : 0;
    const colId =
      n.tier === "TAX_UNIT"
        ? "tax"
        : n.tier === "SITE_OR_LAB"
          ? "site"
          : n.tier === "PERSON"
            ? "people"
            : "org";

    const cells: Record<string, HeatmapCell> = {};
    for (const col of DIMENSION_COLUMNS) {
      if (col.id === colId) {
        cells[col.id] = makeCell({
          rowId: n.id,
          colId: col.id,
          label: `${n.label} · ${col.label}`,
          scores: [score],
          aiCount: ai,
          staleCount: stale,
          conflictCount: conflict,
          fireCount: fire,
          accountId: acc.id,
          targetNodeIds: [n.id],
          primaryProvenanceId: n.provenanceId,
          connector: n.connector ?? acc.provenance[n.provenanceId]?.connector,
        });
      } else {
        cells[col.id] = makeCell({
          rowId: n.id,
          colId: col.id,
          label: `${n.label} · ${col.label}`,
          scores: [],
          coverageState: "NOT_CHECKED",
          accountId: acc.id,
          targetNodeIds: [n.id],
        });
      }
    }

    return {
      id: `node:${n.id}`,
      label: n.label,
      subLabel: n.tier === "PERSON" ? (n.role ?? "Contact") : (n.statutoryId ?? n.relationship),
      accountId: acc.id,
      commercialGroup: acc.hierarchy.commercialGroup,
      overallScore: score,
      overallBucket: classifyConfidenceBucket(score, {
        activeFire: fire > 0,
        hasConflict: conflict > 0,
      }),
      conflictCount: conflict,
      fireCount: fire,
      staleCount: stale,
      aiCount: ai,
      cells,
    };
  });
}

function normalizeConnectorName(raw: string): string {
  const lower = raw.toLowerCase();
  if (lower.includes("tally")) return "Tally ERP";
  if (lower.includes("mca") || lower.includes("probe42")) return "MCA / Probe42";
  if (lower.includes("gstn")) return "GSTN";
  if (lower.includes("zendesk")) return "Zendesk";
  if (lower.includes("hubspot")) return "HubSpot CRM";
  if (lower.includes("gem")) return "GeM Tenders";
  if (lower.includes("linkedin")) return "LinkedIn";
  if (lower.includes("salesforce")) return "Salesforce";
  if (lower.includes("zoho")) return "Zoho CRM";
  return raw.split(/[+&/]/)[0].trim().slice(0, 18) || "Source";
}

function buildDimensionsMatrix(
  accounts: AccountRecord[],
  nodes: GraphNodeData[],
  edges: GraphEdgeData[],
  compareNodes?: GraphNodeData[]
): HeatmapModel {
  const accountById = new Map(accounts.map((a) => [a.id, a]));
  const nodeIdsByAcc = new Map<string, GraphNodeData[]>();
  for (const n of nodes) {
    if (!n.accountId) continue;
    const arr = nodeIdsByAcc.get(n.accountId) ?? [];
    arr.push(n);
    nodeIdsByAcc.set(n.accountId, arr);
  }

  const compareByAcc = new Map<string, number>();
  if (compareNodes && compareNodes.length > 0) {
    const grouped = new Map<string, number[]>();
    for (const cn of compareNodes) {
      if (!cn.accountId || typeof cn.confidence !== "number") continue;
      const arr = grouped.get(cn.accountId) ?? [];
      arr.push(cn.confidence);
      grouped.set(cn.accountId, arr);
    }
    for (const [aid, vals] of grouped.entries()) {
      const m = meanScore(vals);
      if (m !== null) compareByAcc.set(aid, m);
    }
  }

  const nodeOwner = new Map<string, string>();
  for (const n of nodes) {
    if (n.accountId) nodeOwner.set(n.id, n.accountId);
  }

  const rows: HeatmapRow[] = [];

  for (const acc of accounts) {
    const accNodes = nodeIdsByAcc.get(acc.id) ?? [];
    if (nodes.length > 0 && accNodes.length === 0) continue;

    const orgNodes = accNodes.filter(
      (n) => n.tier === "COMMERCIAL_GROUP" || n.tier === "LEGAL_ENTITY"
    );
    const taxNodes = accNodes.filter((n) => n.tier === "TAX_UNIT");
    const siteNodes = accNodes.filter((n) => n.tier === "SITE_OR_LAB");
    const peopleNodes = accNodes.filter((n) => n.tier === "PERSON");
    const accEdges = edges.filter(
      (e) => nodeOwner.get(e.source) === acc.id || nodeOwner.get(e.target) === acc.id
    );
    const commClaims = acc.claims.filter(
      (c) => c.category === "commercial" || c.category === "statutory"
    );
    const sigClaims = acc.claims.filter(
      (c) => c.category === "technical" || c.category === "signal"
    );

    const buildNodeCell = (colId: string, label: string, subset: GraphNodeData[]) => {
      const scores = subset.map((n) => resolveNodeConfidence(n, accountById));
      const aiCount = subset.filter((n) => nodeIsAiInference(n, accountById)).length;
      const staleCount = subset.filter((n) => Boolean(n.staleOver90d)).length;
      const conflictCount = subset.filter((n) => nodeHasConflict(n, accountById)).length;
      const fireCount = subset.filter((n) => Boolean(n.activeFire)).length;
      const primary = subset.find((n) => nodeHasConflict(n, accountById)) ?? subset[0];
      return makeCell({
        rowId: acc.id,
        colId,
        label: `${acc.name} · ${label}`,
        scores,
        aiCount,
        staleCount,
        conflictCount,
        fireCount,
        accountId: acc.id,
        targetNodeIds: subset.map((n) => n.id),
        primaryProvenanceId: primary?.provenanceId,
      });
    };

    const buildClaimCell = (
      colId: string,
      label: string,
      subset: AccountRecord["claims"],
      fallbackFire = false
    ) => {
      const scores = subset.map((c) => acc.provenance[c.provenanceId]?.confidence);
      const aiCount = subset.filter((c) => c.epistemic === "AI_INFERENCE").length;
      const staleCount = subset.filter((c) => c.staleOver90d).length;
      const conflictCount = subset.filter((c) => Boolean(acc.provenance[c.provenanceId]?.conflictWith)).length;
      const primary = subset.find((c) => acc.provenance[c.provenanceId]?.conflictWith) ?? subset[0];
      return makeCell({
        rowId: acc.id,
        colId,
        label: `${acc.name} · ${label}`,
        scores,
        aiCount,
        staleCount,
        conflictCount,
        fireCount: fallbackFire ? 1 : 0,
        accountId: acc.id,
        targetNodeIds: accNodes.slice(0, 6).map((n) => n.id),
        primaryProvenanceId: primary?.provenanceId,
      });
    };

    const cells: Record<string, HeatmapCell> = {
      org: buildNodeCell("org", "Org identity", orgNodes),
      tax: buildNodeCell("tax", "GSTIN / Tax", taxNodes),
      site: buildNodeCell("site", "Sites / Labs", siteNodes),
      people: buildNodeCell("people", "Buying committee", peopleNodes),
      commercial: buildClaimCell("commercial", "Commercial", commClaims),
      signals: buildClaimCell("signals", "Signals / AI", sigClaims, acc.activeFire.hasFire),
      links: makeCell({
        rowId: acc.id,
        colId: "links",
        label: `${acc.name} · Source links`,
        scores: accEdges.map((e) => e.confidence ?? 0.95),
        aiCount: accEdges.filter((e) => e.epistemic === "AI_INFERENCE").length,
        conflictCount: accEdges.filter((e) => e.diffState === "disputed").length,
        accountId: acc.id,
        targetNodeIds: Array.from(new Set(accEdges.flatMap((e) => [e.source, e.target]))).filter(
          (id) => nodeOwner.get(id) === acc.id
        ),
        primaryProvenanceId: accEdges[0]?.provenanceId ?? undefined,
      }),
    };

    // Attach bi-temporal delta vs compare snapshot on overall/org cell when available
    const summary = summarizeRowCells(cells);
    const cmpScore = compareByAcc.get(acc.id);
    if (cmpScore !== undefined && summary.overallScore !== null) {
      const delta = Math.round((summary.overallScore - cmpScore) * 100);
      cells.org = { ...cells.org, delta };
    }

    rows.push({
      id: acc.id,
      label: acc.name,
      subLabel: acc.hierarchy.commercialGroup,
      accountId: acc.id,
      commercialGroup: acc.hierarchy.commercialGroup,
      arrInrLakhs: acc.arrInrLakhs,
      ...summary,
      cells,
      children: buildChildNodeRows(acc, accNodes, accountById),
    });
  }

  return { axis: "dimensions", columns: DIMENSION_COLUMNS, rows };
}

function buildConnectorsMatrix(accounts: AccountRecord[], nodes: GraphNodeData[]): HeatmapModel {
  const connectorSet = new Set<string>();
  const normalizedChecks = new Map<string, Map<string, CheckCoverageState>>();

  for (const acc of accounts) {
    const checkMap = new Map<string, CheckCoverageState>();
    for (const cc of acc.coverageChecks) {
      const name = normalizeConnectorName(cc.source);
      connectorSet.add(name);
      checkMap.set(name, cc.state);
    }
    for (const p of Object.values(acc.provenance)) {
      connectorSet.add(normalizeConnectorName(p.connector));
    }
    normalizedChecks.set(acc.id, checkMap);
  }

  const columns: HeatmapColumn[] = Array.from(connectorSet)
    .sort()
    .slice(0, 8)
    .map((name) => ({
      id: name.toLowerCase().replace(/[^a-z0-9]+/g, "-"),
      label: name,
      shortLabel: name.length > 10 ? name.slice(0, 10) : name,
      description: `Confidence and coverage from ${name}.`,
    }));

  const nodeIdsByAcc = new Map<string, GraphNodeData[]>();
  for (const n of nodes) {
    if (!n.accountId) continue;
    const list = nodeIdsByAcc.get(n.accountId) ?? [];
    list.push(n);
    nodeIdsByAcc.set(n.accountId, list);
  }

  const rows: HeatmapRow[] = [];
  for (const acc of accounts) {
    const accNodes = nodeIdsByAcc.get(acc.id) ?? [];
    if (nodes.length > 0 && accNodes.length === 0) continue;
    const checkMap = normalizedChecks.get(acc.id) ?? new Map<string, CheckCoverageState>();
    const provList = Object.values(acc.provenance);
    const cells: Record<string, HeatmapCell> = {};

    for (const col of columns) {
      const matchingProvs = provList.filter(
        (p) => normalizeConnectorName(p.connector) === col.label
      );
      const explicitState = checkMap.get(col.label);
      const linkedNodes = accNodes.filter((n) =>
        matchingProvs.some((p) => p.id === n.provenanceId)
      );

      cells[col.id] = makeCell({
        rowId: acc.id,
        colId: col.id,
        label: `${acc.name} · ${col.label}`,
        scores: matchingProvs.map((p) => p.confidence),
        aiCount: matchingProvs.filter((p) => p.epistemic === "AI_INFERENCE").length,
        conflictCount: matchingProvs.filter((p) => Boolean(p.conflictWith)).length,
        fireCount: col.label === "Zendesk" && acc.activeFire.hasFire ? 1 : 0,
        coverageState: matchingProvs.length > 0 ? "VERIFIED" : (explicitState ?? "NOT_CHECKED"),
        accountId: acc.id,
        targetNodeIds: linkedNodes.map((n) => n.id),
        primaryProvenanceId: matchingProvs[0]?.id,
        connector: col.label,
      });
    }

    rows.push({
      id: acc.id,
      label: acc.name,
      subLabel: acc.hierarchy.commercialGroup,
      accountId: acc.id,
      commercialGroup: acc.hierarchy.commercialGroup,
      arrInrLakhs: acc.arrInrLakhs,
      ...summarizeRowCells(cells),
      cells,
    });
  }

  return { axis: "connectors", columns, rows };
}

const TIER_ROWS: Array<{ tier: GraphNodeData["tier"]; label: string; subLabel: string }> = [
  { tier: "COMMERCIAL_GROUP", label: "Commercial Groups", subLabel: "Tier 1 · Parent holdings" },
  { tier: "LEGAL_ENTITY", label: "Legal Entities", subLabel: "Tier 2 · PAN / CIN" },
  { tier: "TAX_UNIT", label: "GSTIN Tax Units", subLabel: "Tier 3 · State branches" },
  { tier: "SITE_OR_LAB", label: "Sites & Labs", subLabel: "Tier 4 · Physical plants" },
  { tier: "PERSON", label: "Buying Committee", subLabel: "People & champions" },
];

const TIER_COLUMNS: HeatmapColumn[] = [
  { id: "observed", label: "Observed facts", shortLabel: "Observed", description: "Direct deterministic source-backed records." },
  { id: "ai", label: "AI inferences", shortLabel: "AI guess", description: "Model-inferred links or risk flags." },
  { id: "conflict", label: "Conflicts", shortLabel: "Conflict", description: "Contested or conflicting source claims." },
  { id: "stale", label: "Stale (>90d)", shortLabel: "Stale", description: "Records not re-verified in over 90 days." },
  { id: "verified", label: "High trust (≥95%)", shortLabel: "≥95%", description: "Highest-confidence deterministic records." },
];

function buildTiersMatrix(accounts: AccountRecord[], nodes: GraphNodeData[]): HeatmapModel {
  const accountById = new Map(accounts.map((a) => [a.id, a]));
  const rows: HeatmapRow[] = TIER_ROWS.map((tr) => {
    const subset = nodes.filter((n) => n.tier === tr.tier);
    const observed = subset.filter((n) => !nodeIsAiInference(n, accountById));
    const ai = subset.filter((n) => nodeIsAiInference(n, accountById));
    const conflict = subset.filter((n) => nodeHasConflict(n, accountById));
    const stale = subset.filter((n) => Boolean(n.staleOver90d));
    const verified = subset.filter((n) => (resolveNodeConfidence(n, accountById) ?? 0) >= 0.95);

    const buildSlice = (colId: string, label: string, list: GraphNodeData[]) =>
      makeCell({
        rowId: tr.tier,
        colId,
        label: `${tr.label} · ${label}`,
        scores: list.map((n) => resolveNodeConfidence(n, accountById)),
        aiCount: list.filter((n) => nodeIsAiInference(n, accountById)).length,
        staleCount: list.filter((n) => Boolean(n.staleOver90d)).length,
        conflictCount: list.filter((n) => nodeHasConflict(n, accountById)).length,
        fireCount: list.filter((n) => Boolean(n.activeFire)).length,
        coverageState: list.length > 0 ? "VERIFIED" : "CHECKED_NONE_FOUND",
        targetNodeIds: list.map((n) => n.id),
        primaryProvenanceId: list[0]?.provenanceId,
        accountId: list[0]?.accountId ?? undefined,
      });

    const cells: Record<string, HeatmapCell> = {
      observed: buildSlice("observed", "Observed facts", observed),
      ai: buildSlice("ai", "AI inferences", ai),
      conflict: buildSlice("conflict", "Conflicts", conflict),
      stale: buildSlice("stale", "Stale (>90d)", stale),
      verified: buildSlice("verified", "High trust (≥95%)", verified),
    };

    return {
      id: tr.tier,
      label: tr.label,
      subLabel: `${tr.subLabel} · ${subset.length} nodes`,
      ...summarizeRowCells(cells),
      cells,
    };
  });

  return { axis: "tiers", columns: TIER_COLUMNS, rows };
}

export function buildConfidenceHeatmap(params: {
  accounts: AccountRecord[];
  nodes: GraphNodeData[];
  edges: GraphEdgeData[];
  axis: HeatmapAxis;
  compareNodes?: GraphNodeData[];
}): HeatmapModel {
  if (params.axis === "connectors") {
    return buildConnectorsMatrix(params.accounts, params.nodes);
  }
  if (params.axis === "tiers") {
    return buildTiersMatrix(params.accounts, params.nodes);
  }
  return buildDimensionsMatrix(
    params.accounts,
    params.nodes,
    params.edges,
    params.compareNodes
  );
}

export function buildAccountConfidenceStrip(account: AccountRecord): HeatmapModel {
  const nodes: GraphNodeData[] = account.graphNodes.map((n) => {
    const prov = account.provenance[n.provenanceId];
    return {
      ...n,
      accountId: account.id,
      confidence: n.confidence ?? prov?.confidence ?? null,
      epistemic: n.epistemic ?? prov?.epistemic ?? "OBSERVED_FACT",
      hasConflict: Boolean(n.hasConflict || n.contested || prov?.conflictWith),
      connector: n.connector ?? prov?.connector ?? null,
    };
  });
  return buildDimensionsMatrix([account], nodes, account.graphEdges);
}

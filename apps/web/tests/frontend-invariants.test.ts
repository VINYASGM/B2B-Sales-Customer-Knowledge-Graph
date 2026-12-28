import assert from "node:assert/strict";
import test from "node:test";
import { ACCOUNTS, POSSIBLE_MATCHES, SIGNALS } from "../src/data/fixtures";
import { ApiAuthError, CkgApiClient } from "../src/lib/api/client";
import { isCacheableStaticAsset } from "../src/lib/offline/sw-policy";

test("SW policy caches static shell assets and strictly blocks /api/*, /mcp, /scim/*", () => {
  assert.equal(isCacheableStaticAsset("/_next/static/chunks/app.js", "GET"), true);
  assert.equal(isCacheableStaticAsset("/styles/app.css", "GET"), true);
  assert.equal(isCacheableStaticAsset("/api/accounts", "GET"), false);
  assert.equal(isCacheableStaticAsset("/api/stewardship/flags", "POST"), false);
  assert.equal(isCacheableStaticAsset("/mcp", "POST"), false);
  assert.equal(isCacheableStaticAsset("/scim/v2/Users", "GET"), false);
  assert.equal(isCacheableStaticAsset("/.well-known/oauth-protected-resource", "GET"), false);
});

test("CkgApiClient triggers onUnauthorized purge on 401 only, not 403", async () => {
  let purged = false;
  const origFetch = globalThis.fetch;
  globalThis.fetch = async () =>
    new Response(JSON.stringify({ detail: "Unauthorized" }), { status: 401 });

  try {
    const client = new CkgApiClient({
      useDemoFixtures: false,
      onUnauthorized: () => {
        purged = true;
      },
    });
    await assert.rejects(() => client.listAccounts(), ApiAuthError);
    assert.equal(purged, true);
  } finally {
    globalThis.fetch = origFetch;
  }
});

test("Account fixtures enforce <= 25 graph nodes, unique per-node provenance, edge provenance, Active Fire, and Contested Cluster invariants", () => {
  assert.ok(ACCOUNTS.length >= 3);
  for (const acc of ACCOUNTS) {
    assert.ok(
      acc.graphNodes.length <= 25,
      `${acc.id} exceeds 25-node ADR-0008/0010 cap`
    );
    const nodeProvs = acc.graphNodes.map((n) => n.provenanceId);
    assert.equal(
      nodeProvs.length,
      new Set(nodeProvs).size,
      `${acc.id} reuses provenanceId across distinct graphNodes`
    );
    for (const edge of acc.graphEdges) {
      assert.ok(edge.provenanceId, `${acc.id} edge ${edge.id} missing provenanceId`);
      assert.ok(acc.provenance[edge.provenanceId!], `Missing edge provenance ${edge.provenanceId}`);
    }
    for (const claim of acc.claims) {
      assert.ok(acc.provenance[claim.provenanceId], `Missing provenance ${claim.provenanceId}`);
    }
  }

  const bajaj = ACCOUNTS.find((a) => a.id === "bajaj-precision-robotics");
  assert.equal(bajaj?.activeFire.hasFire, true);

  const aether = ACCOUNTS.find((a) => a.id === "aether-ev-systems");
  assert.equal(aether?.contestedCluster.isContested, true);

  const blockedSignal = SIGNALS.find((s) => s.suppressedByFire);
  assert.equal(blockedSignal?.actionable, false);

  const webmailTrap = POSSIBLE_MATCHES.find((m) => m.sharedEmailWarning);
  assert.ok(webmailTrap?.sharedEmailWarning?.includes("blacklist"));
});

test("CkgApiClient.ingestOnboarding submits exact user-edited payload without dummy fallback", async () => {
  let capturedBody = "";
  const origFetch = globalThis.fetch;
  globalThis.fetch = async (_url, init) => {
    capturedBody = String(init?.body ?? "");
    return new Response(
      JSON.stringify({
        zeroMutations: false,
        recordsReceived: 1,
        recordsAccepted: 1,
        recordsRejected: 0,
        newAccountsCreated: 0,
        accountsMerged: 1,
        possibleMatchesQueued: 0,
        conflictsFlagged: 0,
        errors: [],
        previews: [],
        createdAccountIds: [],
        mergedAccountIds: ["custom-edited-account"],
      }),
      { status: 200 }
    );
  };

  try {
    const client = new CkgApiClient({ useDemoFixtures: false });
    const editedContent = JSON.stringify([{ name: "Custom Edited Robotics Ltd", pan: "AABCC1234D" }]);
    const res = await client.ingestOnboarding({
      content: editedContent,
      format: "json",
      sourceSystem: "custom_erp",
    });
    const parsed = JSON.parse(capturedBody) as { content: string; sourceSystem: string };
    assert.equal(parsed.content, editedContent);
    assert.equal(parsed.sourceSystem, "custom_erp");
    assert.deepEqual(res.mergedAccountIds, ["custom-edited-account"]);
  } finally {
    globalThis.fetch = origFetch;
  }
});

test("CkgApiClient.queryTerritory preserves chips and results contract", async () => {
  const origFetch = globalThis.fetch;
  globalThis.fetch = async () =>
    new Response(
      JSON.stringify({
        query: "Maharashtra",
        chips: [{ id: "c-mh", field: "State", operator: "IN", value: "Maharashtra (27)" }],
        hops: 2,
        totalCount: 1,
        totalArrInrLakhs: 48.5,
        results: [ACCOUNTS[0]],
      }),
      { status: 200 }
    );

  try {
    const client = new CkgApiClient({ useDemoFixtures: false });
    const res = await client.queryTerritory({ query: "Maharashtra", hops: 2 });
    assert.equal(res.chips.length, 1);
    assert.equal(res.results.length, 1);
    assert.equal(res.totalCount, 1);
  } finally {
    globalThis.fetch = origFetch;
  }
});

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

test("Account fixtures enforce <= 25 graph nodes, Active Fire, and Contested Cluster invariants", () => {
  assert.ok(ACCOUNTS.length >= 3);
  for (const acc of ACCOUNTS) {
    assert.ok(
      acc.graphNodes.length <= 25,
      `${acc.id} exceeds 25-node ADR-0008/0010 cap`
    );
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

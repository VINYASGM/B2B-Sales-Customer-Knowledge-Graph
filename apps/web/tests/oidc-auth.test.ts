import assert from "node:assert/strict";
import test from "node:test";
import { ApiAuthError, CkgApiClient } from "../src/lib/api/client";
import {
  ID_TOKEN_CLOCK_SKEW_SECONDS,
  PKCE_TX_MAX_AGE_MS,
  buildAuthorizationUrl,
  buildTenantUserKey,
  completeAuthCallback,
  DEFAULT_OIDC_BROWSER_SCOPE,
  createSingleFlightCallbackRunner,
  createSingleFlightTokenGetter,
  discoverOidcEndpoints,
  getOidcConfig,
  isDevStubAuthEnabled,
  isSessionExpired,
  refreshOidcSession,
  sessionFromToken,
  validateIdTokenClaims,
  type OidcConfig,
  type OidcSession,
} from "../src/lib/auth/oidc";

function makeJwt(payload: Record<string, unknown>): string {
  const b64 = (obj: Record<string, unknown>) =>
    Buffer.from(JSON.stringify(obj)).toString("base64url");
  return `${b64({ alg: "RS256", typ: "JWT" })}.${b64(payload)}.sig`;
}

const CFG: OidcConfig = {
  issuer: "https://idp.example.com",
  clientId: "ckg-web",
  redirectUri: "https://localhost/auth/callback",
  audience: "ckg-api",
  scope: "openid profile ckg:read",
  authorizationEndpoint: "https://idp.example.com/authorize",
  tokenEndpoint: "https://idp.example.com/token",
};

function memoryStorage() {
  const map = new Map<string, string>();
  return {
    getItem: (k: string) => map.get(k) ?? null,
    setItem: (k: string, v: string) => void map.set(k, v),
    removeItem: (k: string) => void map.delete(k),
  };
}

test("getOidcConfig defaults the browser to read-only scopes and derives the callback URL", () => {
  const cfg = getOidcConfig(
    {
      issuer: "https://localhost/realms/thinkgraph/",
      clientId: "ckg-web",
    },
    "https://sales.example.com"
  );
  assert.ok(cfg);
  assert.equal(cfg.scope, DEFAULT_OIDC_BROWSER_SCOPE);
  assert.equal(cfg.scope, "openid profile email ckg:read");
  assert.equal(cfg.issuer, "https://localhost/realms/thinkgraph");
  assert.equal(cfg.redirectUri, "https://sales.example.com/auth/callback");
  assert.equal(cfg.audience, "ckg-api");

  const production = getOidcConfig(
    {
      nodeEnv: "production",
      issuer: "https://id.example.com/realms/thinkgraph",
      clientId: "ckg-web",
    },
    "https://sales.example.com"
  );
  assert.ok(production);
});

test("getOidcConfig fails closed for privileged browser scopes, partial config, or production dev stub", () => {
  const base = {
    issuer: "https://id.example.com/realms/thinkgraph",
    clientId: "ckg-web",
  };
  for (const scope of [
    "openid profile email ckg:read ckg:steward",
    "openid profile email ckg:read ckg:draft:approve",
    "openid profile email ckg:read ckg:erasure",
    "openid profile email ckg:read ckg:scim",
    "profile email ckg:read",
  ]) {
    assert.equal(getOidcConfig({ ...base, scope }, "https://sales.example.com"), null, scope);
  }
  assert.equal(getOidcConfig({ clientId: "ckg-web" }, "https://sales.example.com"), null);
  assert.equal(getOidcConfig({ issuer: base.issuer }, "https://sales.example.com"), null);
  assert.equal(
    getOidcConfig({ ...base, nodeEnv: "production", devStubEnabled: "true" }, "https://sales.example.com"),
    null
  );
});

test("isDevStubAuthEnabled requires an explicit flag and is always false in production", () => {
  assert.equal(isDevStubAuthEnabled({ nodeEnv: "development", flag: "true" }), true);
  assert.equal(isDevStubAuthEnabled({ nodeEnv: "test", flag: "true" }), true);
  assert.equal(isDevStubAuthEnabled({ nodeEnv: "development", flag: "false" }), false);
  assert.equal(isDevStubAuthEnabled({ nodeEnv: "development" }), false);
  assert.equal(isDevStubAuthEnabled({ nodeEnv: "production", flag: "true" }), false);
});

test("PKCE login initiation and callback validation (state + nonce + token exchange)", async () => {
  const storage = memoryStorage();
  const { url, tx } = await buildAuthorizationUrl(CFG, { authorizationEndpoint: CFG.authorizationEndpoint! }, storage);
  const parsed = new URL(url);
  assert.equal(parsed.searchParams.get("code_challenge_method"), "S256");
  assert.ok(parsed.searchParams.get("code_challenge"));
  assert.equal(parsed.searchParams.get("state"), tx.state);

  const nowSec = Math.floor(Date.now() / 1000);
  const accessToken = makeJwt({
    sub: "user-42",
    tenant_id: "tenant-acme",
    roles: ["rep"],
    territories: ["KA-BLR"],
    scope: "ckg:read",
    exp: nowSec + 600,
  });
  const idToken = makeJwt({
    sub: "user-42",
    iss: CFG.issuer,
    aud: CFG.clientId,
    iat: nowSec,
    nonce: tx.nonce,
    exp: nowSec + 600,
  });

  const session = await completeAuthCallback(
    { code: "auth-code-1", state: tx.state },
    CFG,
    { tokenEndpoint: CFG.tokenEndpoint! },
    {
      storage,
      fetchFn: async () =>
        new Response(
          JSON.stringify({ access_token: accessToken, id_token: idToken, refresh_token: "rt-1", expires_in: 600 }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        ),
    }
  );
  assert.equal(session.principal.userId, "user-42");
  assert.equal(session.principal.tenantId, "tenant-acme");
  assert.equal(buildTenantUserKey(session.principal), "tenant-acme:user-42");
  assert.equal(buildTenantUserKey(null), null);
  assert.equal(isSessionExpired(session), false);

  // Refresh token exchange
  const accessToken2 = makeJwt({ sub: "user-42", tenant_id: "tenant-acme", exp: nowSec + 1200 });
  const renewed = await refreshOidcSession(
    session,
    CFG,
    { tokenEndpoint: CFG.tokenEndpoint! },
    async () =>
      new Response(JSON.stringify({ access_token: accessToken2, expires_in: 1200 }), { status: 200 })
  );
  assert.equal(renewed.accessToken, accessToken2);
});

test("OIDC callback rejects state mismatch, nonce mismatch, and expired tokens", async () => {
  const storage = memoryStorage();
  const { tx } = await buildAuthorizationUrl(CFG, { authorizationEndpoint: CFG.authorizationEndpoint! }, storage);
  await assert.rejects(
    () => completeAuthCallback({ code: "c", state: "wrong-state" }, CFG, { tokenEndpoint: CFG.tokenEndpoint! }, { storage }),
    /state mismatch/i
  );

  const storage2 = memoryStorage();
  const { tx: tx2 } = await buildAuthorizationUrl(CFG, { authorizationEndpoint: CFG.authorizationEndpoint! }, storage2);
  const nowSec = Math.floor(Date.now() / 1000);
  const accessToken = makeJwt({ sub: "u", tenant_id: "t", exp: nowSec + 600 });
  const badId = makeJwt({
    sub: "u",
    iss: CFG.issuer,
    aud: CFG.clientId,
    iat: nowSec,
    nonce: "wrong-nonce",
    exp: nowSec + 600,
  });
  await assert.rejects(
    () =>
      completeAuthCallback(
        { code: "c", state: tx2.state },
        CFG,
        { tokenEndpoint: CFG.tokenEndpoint! },
        {
          storage: storage2,
          fetchFn: async () => new Response(JSON.stringify({ access_token: accessToken, id_token: badId }), { status: 200 }),
        }
      ),
    /nonce mismatch/i
  );

  const expiredJwt = makeJwt({ sub: "u", tenant_id: "t", exp: nowSec - 60 });
  assert.throws(() => sessionFromToken(expiredJwt), /expired/i);
});

test("CkgApiClient injects Bearer token from getToken and handles unauthenticated requests", async () => {
  const seenHeaders: Array<string | null> = [];
  const origFetch = globalThis.fetch;
  globalThis.fetch = (async (_url: RequestInfo | URL, init?: RequestInit) => {
    const h = init?.headers as Record<string, string> | undefined;
    seenHeaders.push(h?.Authorization ?? null);
    return new Response(JSON.stringify([]), { status: 200 });
  }) as typeof fetch;

  try {
    const authed = new CkgApiClient({ useDemoFixtures: false, getToken: () => "tok-123" });
    await authed.listAccounts();
    const unauthed = new CkgApiClient({ useDemoFixtures: false, getToken: () => null });
    await unauthed.listAccounts();
    assert.deepEqual(seenHeaders, ["Bearer tok-123", null]);
  } finally {
    globalThis.fetch = origFetch;
  }
});

test("single-flight refresh deduplicates 6 concurrent callers and handles rotation, failure, and logout", async () => {
  const nowSec = Math.floor(Date.now() / 1000);
  // Session within 30s expiry skew (expires in 5s) with refreshToken
  let session: OidcSession | null = {
    accessToken: makeJwt({ sub: "u1", tenant_id: "t1", exp: nowSec + 5 }),
    refreshToken: "rt-1",
    expiresAtMs: (nowSec + 5) * 1000,
    principal: { userId: "u1", tenantId: "t1", roles: ["rep"], territories: [], scopes: ["ckg:read"] },
  };
  let generation = 1;
  let refreshCalls = 0;

  const rotatedToken = makeJwt({ sub: "u1", tenant_id: "t1", exp: nowSec + 600 });
  const getToken = createSingleFlightTokenGetter({
    getSession: () => session,
    getGeneration: () => generation,
    getConfig: () => CFG,
    refresh: async (cur, cfg) => {
      refreshCalls += 1;
      return refreshOidcSession(cur, cfg, { tokenEndpoint: cfg.tokenEndpoint! }, async () => {
        await new Promise((r) => setTimeout(r, 15));
        return new Response(
          JSON.stringify({ access_token: rotatedToken, refresh_token: "rt-2", expires_in: 600 }),
          { status: 200 }
        );
      });
    },
    onSessionRefreshed: (s) => {
      session = s;
    },
    onSessionInvalidated: () => {
      generation += 1;
      session = null;
    },
  });

  // 1. Six concurrent callers share 1 refresh HTTP request
  const results = await Promise.all(Array.from({ length: 6 }, () => getToken()));
  assert.equal(refreshCalls, 1);
  assert.deepEqual(results, Array(6).fill(rotatedToken));
  assert.equal(session?.refreshToken, "rt-2");

  // 2. Refresh failure clears session cleanly
  session = {
    accessToken: makeJwt({ sub: "u1", tenant_id: "t1", exp: nowSec + 5 }),
    refreshToken: "rt-bad",
    expiresAtMs: (nowSec + 5) * 1000,
    principal: { userId: "u1", tenantId: "t1", roles: ["rep"], territories: [], scopes: ["ckg:read"] },
  };
  const failGetter = createSingleFlightTokenGetter({
    getSession: () => session,
    getGeneration: () => generation,
    getConfig: () => CFG,
    refresh: async () => {
      throw new Error("invalid_grant");
    },
    onSessionRefreshed: (s) => {
      session = s;
    },
    onSessionInvalidated: () => {
      generation += 1;
      session = null;
    },
  });
  const failResults = await Promise.all([failGetter(), failGetter()]);
  assert.deepEqual(failResults, [null, null]);
  assert.equal(session, null);

  // 3. Logout mid-refresh discards stale renewed session
  session = {
    accessToken: makeJwt({ sub: "u1", tenant_id: "t1", exp: nowSec + 5 }),
    refreshToken: "rt-mid",
    expiresAtMs: (nowSec + 5) * 1000,
    principal: { userId: "u1", tenantId: "t1", roles: ["rep"], territories: [], scopes: ["ckg:read"] },
  };
  const logoutGetter = createSingleFlightTokenGetter({
    getSession: () => session,
    getGeneration: () => generation,
    getConfig: () => CFG,
    refresh: async () => {
      await new Promise((r) => setTimeout(r, 15));
      return {
        accessToken: rotatedToken,
        refreshToken: "rt-new",
        expiresAtMs: (nowSec + 600) * 1000,
        principal: { userId: "u1", tenantId: "t1", roles: ["rep"], territories: [], scopes: ["ckg:read"] },
      };
    },
    onSessionRefreshed: (s) => {
      session = s;
    },
    onSessionInvalidated: () => {
      generation += 1;
      session = null;
    },
  });
  const p = logoutGetter();
  // Simulate logout while refresh is in flight
  generation += 1;
  session = null;
  assert.equal(await p, null);
  assert.equal(session, null);
});

test("single-flight callback deduplicates StrictMode remounts and allows fresh login after failure", async () => {
  const storage = memoryStorage();
  const { tx } = await buildAuthorizationUrl(CFG, { authorizationEndpoint: CFG.authorizationEndpoint! }, storage);
  const nowSec = Math.floor(Date.now() / 1000);
  const accessToken = makeJwt({ sub: "u1", tenant_id: "t1", exp: nowSec + 600 });
  const idToken = makeJwt({
    sub: "u1",
    iss: CFG.issuer,
    aud: CFG.clientId,
    iat: nowSec,
    nonce: tx.nonce,
    exp: nowSec + 600,
  });

  let tokenExchangeCalls = 0;
  const runner = createSingleFlightCallbackRunner(async (params) => {
    tokenExchangeCalls += 1;
    return completeAuthCallback(params, CFG, { tokenEndpoint: CFG.tokenEndpoint! }, {
      storage,
      fetchFn: async () => {
        await new Promise((r) => setTimeout(r, 10));
        return new Response(JSON.stringify({ access_token: accessToken, id_token: idToken }), { status: 200 });
      },
    });
  });

  // StrictMode double-effect invocation / remount with same code & state
  const [s1, s2] = await Promise.all([
    runner({ code: "code-1", state: tx.state }),
    runner({ code: "code-1", state: tx.state }),
  ]);
  // Subsequent remount after completion also reuses the completed promise
  const s3 = await runner({ code: "code-1", state: tx.state });
  assert.equal(tokenExchangeCalls, 1);
  assert.equal(s1.accessToken, accessToken);
  assert.equal(s2.accessToken, accessToken);
  assert.equal(s3.accessToken, accessToken);

  // Failed callback rejects cleanly and allows a fresh legitimate login afterward
  const storage2 = memoryStorage();
  const { tx: txBad } = await buildAuthorizationUrl(CFG, { authorizationEndpoint: CFG.authorizationEndpoint! }, storage2);
  const runner2 = createSingleFlightCallbackRunner((params) =>
    completeAuthCallback(params, CFG, { tokenEndpoint: CFG.tokenEndpoint! }, {
      storage: storage2,
      fetchFn: async () => new Response("bad", { status: 400 }),
    })
  );
  await assert.rejects(() => runner2({ code: "bad-code", state: txBad.state }), /HTTP 400/);

  // Fresh login attempt with new state succeeds
  const { tx: txFresh } = await buildAuthorizationUrl(CFG, { authorizationEndpoint: CFG.authorizationEndpoint! }, storage2);
  const freshId = makeJwt({
    sub: "u1",
    iss: CFG.issuer,
    aud: CFG.clientId,
    iat: nowSec,
    nonce: txFresh.nonce,
    exp: nowSec + 600,
  });
  const runner3 = createSingleFlightCallbackRunner((params) =>
    completeAuthCallback(params, CFG, { tokenEndpoint: CFG.tokenEndpoint! }, {
      storage: storage2,
      fetchFn: async () => new Response(JSON.stringify({ access_token: accessToken, id_token: freshId }), { status: 200 }),
    })
  );
  const freshSession = await runner3({ code: "fresh-code", state: txFresh.state });
  assert.equal(freshSession.accessToken, accessToken);
});

test("ID-token validation enforces iss, aud, azp, exp, iat, nbf, nonce, and openid id_token requirement", async () => {
  const nowSec = Math.floor(Date.now() / 1000);
  const base = {
    sub: "u-1",
    iss: CFG.issuer,
    aud: CFG.clientId,
    iat: nowSec,
    exp: nowSec + 300,
    nonce: "nonce-1",
  };
  const opts = { issuer: CFG.issuer, clientId: CFG.clientId, expectedNonce: "nonce-1", nowMs: nowSec * 1000 };

  // Valid single-audience and multi-audience with matching azp
  assert.equal(validateIdTokenClaims(makeJwt(base), opts).sub, "u-1");
  assert.equal(
    validateIdTokenClaims(makeJwt({ ...base, aud: [CFG.clientId, "other-client"], azp: CFG.clientId }), opts).azp,
    CFG.clientId
  );

  // Clock-skew boundary: within skew passes, beyond skew fails
  assert.equal(
    validateIdTokenClaims(makeJwt({ ...base, exp: nowSec - (ID_TOKEN_CLOCK_SKEW_SECONDS - 5) }), opts).sub,
    "u-1"
  );
  assert.throws(
    () => validateIdTokenClaims(makeJwt({ ...base, exp: nowSec - ID_TOKEN_CLOCK_SKEW_SECONDS }), opts),
    /expired/i
  );

  // Negative cases
  assert.throws(() => validateIdTokenClaims(makeJwt({ ...base, iss: "https://evil.example.com" }), opts), /issuer/i);
  assert.throws(() => validateIdTokenClaims(makeJwt({ ...base, aud: "wrong-client" }), opts), /audience/i);
  assert.throws(
    () => validateIdTokenClaims(makeJwt({ ...base, aud: [CFG.clientId, "other"] }), opts),
    /azp/i
  );
  assert.throws(
    () => validateIdTokenClaims(makeJwt({ ...base, aud: [CFG.clientId, "other"], azp: "other" }), opts),
    /azp/i
  );
  assert.throws(() => validateIdTokenClaims(makeJwt({ ...base, nonce: "wrong" }), opts), /nonce/i);
  assert.throws(() => validateIdTokenClaims(makeJwt({ ...base, sub: "" }), opts), /sub/i);
  assert.throws(() => validateIdTokenClaims(makeJwt({ ...base, iat: "bad" }), opts), /iat/i);
  assert.throws(() => validateIdTokenClaims(makeJwt({ ...base, iat: nowSec + 300 }), opts), /future/i);
  assert.throws(() => validateIdTokenClaims(makeJwt({ ...base, nbf: nowSec + 300 }), opts), /nbf/i);
  assert.throws(() => validateIdTokenClaims(makeJwt({ ...base, nbf: "bad" }), opts), /nbf/i);

  // Missing id_token when openid scope is requested
  const storage = memoryStorage();
  const { tx } = await buildAuthorizationUrl(CFG, { authorizationEndpoint: CFG.authorizationEndpoint! }, storage);
  const accessToken = makeJwt({ sub: "u-1", tenant_id: "t-1", exp: nowSec + 300 });
  await assert.rejects(
    () =>
      completeAuthCallback(
        { code: "c", state: tx.state },
        CFG,
        { tokenEndpoint: CFG.tokenEndpoint! },
        {
          storage,
          fetchFn: async () => new Response(JSON.stringify({ access_token: accessToken }), { status: 200 }),
        }
      ),
    /id_token/i
  );
});

test("OIDC discovery validates issuer, HTTPS requirement, and localhost-only HTTP exception", async () => {
  const discCfg: OidcConfig = {
    issuer: "https://idp.example.com",
    clientId: "ckg-web",
    redirectUri: "https://localhost/auth/callback",
    audience: "ckg-api",
    scope: "openid",
  };

  // Valid discovery
  const ok = await discoverOidcEndpoints(discCfg, async () =>
    new Response(
      JSON.stringify({
        issuer: "https://idp.example.com",
        authorization_endpoint: "https://idp.example.com/authorize",
        token_endpoint: "https://idp.example.com/token",
        jwks_uri: "https://idp.example.com/jwks.json",
        end_session_endpoint: "https://idp.example.com/logout",
      }),
      { status: 200 }
    )
  );
  assert.equal(ok.authorizationEndpoint, "https://idp.example.com/authorize");

  // Missing or mismatched issuer
  await assert.rejects(
    () =>
      discoverOidcEndpoints(discCfg, async () =>
        new Response(JSON.stringify({ authorization_endpoint: "https://idp.example.com/a", token_endpoint: "https://idp.example.com/t" }), { status: 200 })
      ),
    /missing issuer/i
  );
  await assert.rejects(
    () =>
      discoverOidcEndpoints(discCfg, async () =>
        new Response(JSON.stringify({ issuer: "https://evil.example.com", authorization_endpoint: "https://idp.example.com/a", token_endpoint: "https://idp.example.com/t" }), { status: 200 })
      ),
    /issuer mismatch/i
  );

  // HTTP rejected for remote and private-IP hosts, allowed strictly for localhost
  await assert.rejects(
    () =>
      discoverOidcEndpoints(discCfg, async () =>
        new Response(JSON.stringify({ issuer: "https://idp.example.com", authorization_endpoint: "http://10.0.0.5/a", token_endpoint: "https://idp.example.com/t" }), { status: 200 })
      ),
    /insecure or unsupported/i
  );
  await assert.rejects(
    () =>
      discoverOidcEndpoints(discCfg, async () =>
        new Response(JSON.stringify({ issuer: "https://idp.example.com", authorization_endpoint: "http://localhost.evil.com/a", token_endpoint: "https://idp.example.com/t" }), { status: 200 })
      ),
    /insecure or unsupported/i
  );
  await assert.rejects(
    () =>
      discoverOidcEndpoints(discCfg, async () =>
        new Response(JSON.stringify({ issuer: "https://idp.example.com", authorization_endpoint: "not-a-url", token_endpoint: "https://idp.example.com/t" }), { status: 200 })
      ),
    /malformed/i
  );

  const localCfg: OidcConfig = { ...discCfg, issuer: "http://localhost:8080" };
  const localOk = await discoverOidcEndpoints(localCfg, async () =>
    new Response(
      JSON.stringify({
        issuer: "http://localhost:8080",
        authorization_endpoint: "http://localhost:8080/authorize",
        token_endpoint: "http://127.0.0.1:8080/token",
      }),
      { status: 200 }
    )
  );
  assert.equal(localOk.authorizationEndpoint, "http://localhost:8080/authorize");
});

test("PKCE transaction enforces 10-minute TTL, validates createdAt, and recovers for fresh login", async () => {
  const nowSec = Math.floor(Date.now() / 1000);
  const accessToken = makeJwt({ sub: "u-1", tenant_id: "t-1", exp: nowSec + 600 });

  // Exactly at 10-minute boundary (600,000 ms) -> valid
  const sBoundary = memoryStorage();
  const { tx: txBoundary } = await buildAuthorizationUrl(CFG, { authorizationEndpoint: CFG.authorizationEndpoint! }, sBoundary);
  const idBoundary = makeJwt({ sub: "u-1", iss: CFG.issuer, aud: CFG.clientId, iat: nowSec, nonce: txBoundary.nonce, exp: nowSec + 600 });
  const resBoundary = await completeAuthCallback(
    { code: "c", state: txBoundary.state },
    CFG,
    { tokenEndpoint: CFG.tokenEndpoint! },
    {
      storage: sBoundary,
      nowMs: txBoundary.createdAt + PKCE_TX_MAX_AGE_MS,
      fetchFn: async () => new Response(JSON.stringify({ access_token: accessToken, id_token: idBoundary }), { status: 200 }),
    }
  );
  assert.equal(resBoundary.principal.userId, "u-1");

  // 1 ms past 10-minute TTL -> rejected and cleared
  const sExpired = memoryStorage();
  const { tx: txExp } = await buildAuthorizationUrl(CFG, { authorizationEndpoint: CFG.authorizationEndpoint! }, sExpired);
  await assert.rejects(
    () =>
      completeAuthCallback(
        { code: "c", state: txExp.state },
        CFG,
        { tokenEndpoint: CFG.tokenEndpoint! },
        { storage: sExpired, nowMs: txExp.createdAt + PKCE_TX_MAX_AGE_MS + 1 }
      ),
    /expired/i
  );
  assert.equal(sExpired.getItem("ckg_oidc_pkce_tx"), null);

  // Missing, invalid, and future createdAt -> rejected
  const sBad = memoryStorage();
  sBad.setItem("ckg_oidc_pkce_tx", JSON.stringify({ state: "st", nonce: "n", codeVerifier: "v", redirectUri: CFG.redirectUri }));
  await assert.rejects(() => completeAuthCallback({ code: "c", state: "st" }, CFG, { tokenEndpoint: CFG.tokenEndpoint! }, { storage: sBad }), /timestamp/i);

  sBad.setItem("ckg_oidc_pkce_tx", JSON.stringify({ state: "st", nonce: "n", codeVerifier: "v", redirectUri: CFG.redirectUri, createdAt: "bad" }));
  await assert.rejects(() => completeAuthCallback({ code: "c", state: "st" }, CFG, { tokenEndpoint: CFG.tokenEndpoint! }, { storage: sBad }), /timestamp/i);

  sBad.setItem("ckg_oidc_pkce_tx", JSON.stringify({ state: "st", nonce: "n", codeVerifier: "v", redirectUri: CFG.redirectUri, createdAt: Date.now() + 300_000 }));
  await assert.rejects(() => completeAuthCallback({ code: "c", state: "st" }, CFG, { tokenEndpoint: CFG.tokenEndpoint! }, { storage: sBad }), /future/i);

  // Fresh legitimate login succeeds on same storage after expired attempt
  const { tx: txFresh } = await buildAuthorizationUrl(CFG, { authorizationEndpoint: CFG.authorizationEndpoint! }, sExpired);
  const idFresh = makeJwt({ sub: "u-1", iss: CFG.issuer, aud: CFG.clientId, iat: nowSec, nonce: txFresh.nonce, exp: nowSec + 600 });
  const freshSession = await completeAuthCallback(
    { code: "c2", state: txFresh.state },
    CFG,
    { tokenEndpoint: CFG.tokenEndpoint! },
    {
      storage: sExpired,
      fetchFn: async () => new Response(JSON.stringify({ access_token: accessToken, id_token: idFresh }), { status: 200 }),
    }
  );
  assert.equal(freshSession.accessToken, accessToken);
});

test("401 deduplicates concurrent session invalidation while 403 preserves session and offline cache", async () => {
  const origFetch = globalThis.fetch;
  let unauthCalls = 0;
  let sessionCleared = false;
  let cachePurged = false;
  let generation = 1;
  const activeToken = "valid-read-token";

  try {
    // 1. 403 Forbidden preserves session, generation, and offline cache, and propagates detail
    globalThis.fetch = async (url) => {
      if (String(url).includes("/api/stewardship/matches")) {
        return new Response(
          JSON.stringify({ detail: "Missing required OAuth scopes: ckg:steward" }),
          { status: 403 }
        );
      }
      return new Response(JSON.stringify([]), { status: 200 });
    };

    const client403 = new CkgApiClient({
      useDemoFixtures: false,
      getToken: () => (sessionCleared ? null : activeToken),
      onUnauthorized: async () => {
        unauthCalls += 1;
        sessionCleared = true;
        await new Promise((r) => setTimeout(r, 20));
        cachePurged = true;
        generation += 1;
      },
    });

    await assert.rejects(
      () => client403.adjudicateMatch("pm-1", "merged"),
      (err: unknown) =>
        err instanceof ApiAuthError &&
        err.status === 403 &&
        err.message.includes("ckg:steward")
    );
    assert.equal(unauthCalls, 0);
    assert.equal(sessionCleared, false);
    assert.equal(cachePurged, false);
    assert.equal(generation, 1);

    // Subsequent 200 read succeeds with same session intact
    const accounts = await client403.listAccounts();
    assert.deepEqual(accounts, []);

    // 2. Concurrent 401 responses trigger onUnauthorized cleanup exactly once
    globalThis.fetch = async () => {
      await new Promise((r) => setTimeout(r, 10));
      return new Response(JSON.stringify({ detail: "Token expired" }), { status: 401 });
    };
    const results = await Promise.allSettled(
      Array.from({ length: 5 }, () => client403.listAccounts())
    );
    assert.equal(unauthCalls, 1);
    assert.equal(sessionCleared, true);
    assert.equal(cachePurged, true);
    assert.equal(generation, 2);
    assert.ok(results.every((r) => r.status === "rejected" && r.reason instanceof ApiAuthError && r.reason.status === 401));
  } finally {
    globalThis.fetch = origFetch;
  }
});

export interface OidcConfig {
  issuer: string;
  clientId: string;
  redirectUri: string;
  audience: string;
  scope: string;
  authorizationEndpoint?: string;
  tokenEndpoint?: string;
  endSessionEndpoint?: string;
}

export interface OidcPrincipal {
  userId: string;
  tenantId: string;
  roles: string[];
  territories: string[];
  scopes: string[];
}

export interface OidcSession {
  accessToken: string;
  idToken?: string;
  refreshToken?: string;
  expiresAtMs: number;
  principal: OidcPrincipal;
}

export interface PkceTransaction {
  state: string;
  nonce: string;
  codeVerifier: string;
  redirectUri: string;
  createdAt: number;
}

export class OidcAuthError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "OidcAuthError";
  }
}

const TX_STORAGE_KEY = "ckg_oidc_pkce_tx";
export const ID_TOKEN_CLOCK_SKEW_SECONDS = 60;
export const PKCE_TX_MAX_AGE_MS = 10 * 60 * 1000;
export const PKCE_TX_FUTURE_SKEW_MS = 60 * 1000;

const LOCALHOST_DEV_HOSTS = new Set(["localhost", "127.0.0.1", "[::1]"]);

export function validateOidcEndpointUrl(rawUrl: string, label: string): string {
  let parsed: URL;
  try {
    parsed = new URL(rawUrl);
  } catch {
    throw new OidcAuthError(`Malformed OIDC ${label} URL.`);
  }
  if (parsed.protocol === "https:") {
    return parsed.toString();
  }
  if (parsed.protocol === "http:" && LOCALHOST_DEV_HOSTS.has(parsed.hostname)) {
    return parsed.toString();
  }
  throw new OidcAuthError(`Insecure or unsupported protocol for OIDC ${label}: ${parsed.protocol}`);
}

export const DEFAULT_OIDC_BROWSER_SCOPE = "openid profile email ckg:read";
const FORBIDDEN_BROWSER_SCOPES = new Set([
  "ckg:write",
  "ckg:admin",
  "ckg:steward",
  "ckg:draft:approve",
  "ckg:erasure",
  "ckg:scim",
]);

export interface OidcEnvironmentInput {
  nodeEnv?: string;
  issuer?: string;
  clientId?: string;
  redirectUri?: string;
  audience?: string;
  scope?: string;
  authorizationEndpoint?: string;
  tokenEndpoint?: string;
  endSessionEndpoint?: string;
  devStubEnabled?: string;
}

function readOidcEnvironment(): OidcEnvironmentInput {
  return {
    nodeEnv: process.env.NODE_ENV,
    issuer: process.env.NEXT_PUBLIC_OIDC_ISSUER,
    clientId: process.env.NEXT_PUBLIC_OIDC_CLIENT_ID,
    redirectUri: process.env.NEXT_PUBLIC_OIDC_REDIRECT_URI,
    audience: process.env.NEXT_PUBLIC_OIDC_AUDIENCE,
    scope: process.env.NEXT_PUBLIC_OIDC_SCOPE,
    authorizationEndpoint: process.env.NEXT_PUBLIC_OIDC_AUTH_ENDPOINT,
    tokenEndpoint: process.env.NEXT_PUBLIC_OIDC_TOKEN_ENDPOINT,
    endSessionEndpoint: process.env.NEXT_PUBLIC_OIDC_LOGOUT_ENDPOINT,
    devStubEnabled: process.env.NEXT_PUBLIC_OIDC_DEV_STUB_ENABLED,
  };
}

export function isDevStubAuthEnabled(input?: { nodeEnv?: string; flag?: string }): boolean {
  const nodeEnv = input?.nodeEnv ?? process.env.NODE_ENV;
  const flag = input?.flag ?? process.env.NEXT_PUBLIC_OIDC_DEV_STUB_ENABLED;
  return nodeEnv !== "production" && flag === "true";
}

export function getOidcConfig(
  env: OidcEnvironmentInput = readOidcEnvironment(),
  originOverride?: string
): OidcConfig | null {
  if (env.nodeEnv === "production" && env.devStubEnabled === "true") {
    return null;
  }
  const issuer = env.issuer?.trim() ?? "";
  const clientId = env.clientId?.trim() ?? "";
  if (!issuer || !clientId) {
    return null;
  }
  const scope = env.scope?.trim() || DEFAULT_OIDC_BROWSER_SCOPE;
  const requestedScopes = scope.split(/\s+/);
  if (
    !requestedScopes.includes("openid") ||
    requestedScopes.some((requested) => FORBIDDEN_BROWSER_SCOPES.has(requested))
  ) {
    return null;
  }
  const origin =
    originOverride ?? (typeof window !== "undefined" ? window.location.origin : "");
  const redirectUri =
    env.redirectUri?.trim() || (origin ? `${origin}/auth/callback` : "/auth/callback");
  return {
    issuer: issuer.replace(/\/+$/, ""),
    clientId,
    redirectUri,
    audience: env.audience?.trim() || "ckg-api",
    scope,
    authorizationEndpoint: env.authorizationEndpoint?.trim() || undefined,
    tokenEndpoint: env.tokenEndpoint?.trim() || undefined,
    endSessionEndpoint: env.endSessionEndpoint?.trim() || undefined,
  };
}

function toBase64Url(bytes: Uint8Array): string {
  let binary = "";
  for (let i = 0; i < bytes.length; i += 1) {
    binary += String.fromCharCode(bytes[i]);
  }
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function randomBase64Url(byteLength = 32): string {
  const bytes = new Uint8Array(byteLength);
  crypto.getRandomValues(bytes);
  return toBase64Url(bytes);
}

export async function generatePkcePair(): Promise<{
  codeVerifier: string;
  codeChallenge: string;
}> {
  const codeVerifier = randomBase64Url(32);
  const digest = await crypto.subtle.digest(
    "SHA-256",
    new TextEncoder().encode(codeVerifier)
  );
  return {
    codeVerifier,
    codeChallenge: toBase64Url(new Uint8Array(digest)),
  };
}

export function decodeJwtPayload(token: string): Record<string, unknown> {
  const parts = token.split(".");
  if (parts.length !== 3) {
    throw new OidcAuthError("Malformed JWT token.");
  }
  const normalized = parts[1].replace(/-/g, "+").replace(/_/g, "/");
  const pad = normalized.length % 4 === 0 ? "" : "=".repeat(4 - (normalized.length % 4));
  const json = atob(normalized + pad);
  const parsed = JSON.parse(json) as unknown;
  if (!parsed || typeof parsed !== "object") {
    throw new OidcAuthError("Invalid JWT claims payload.");
  }
  return parsed as Record<string, unknown>;
}

/**
 * Validate OIDC ID-token claims per OIDC Core §3.1.3.7.
 * NOTE: Decoding JWT claims in the browser is NOT cryptographic signature verification;
 * FastAPI's backend JWKS verification remains the authoritative resource-server trust boundary.
 */
export function validateIdTokenClaims(
  idToken: string,
  opts: {
    issuer: string;
    clientId: string;
    expectedNonce: string;
    nowMs?: number;
    clockSkewSeconds?: number;
  }
): Record<string, unknown> {
  const claims = decodeJwtPayload(idToken);
  const nowSec = (opts.nowMs ?? Date.now()) / 1000;
  const skew = opts.clockSkewSeconds ?? ID_TOKEN_CLOCK_SKEW_SECONDS;

  if (typeof claims.sub !== "string" || !claims.sub.trim()) {
    throw new OidcAuthError("ID token missing valid sub claim.");
  }
  if (typeof claims.iss !== "string" || claims.iss !== opts.issuer) {
    throw new OidcAuthError("ID token issuer mismatch.");
  }

  const aud = claims.aud;
  let audList: string[];
  if (typeof aud === "string" && aud.trim()) {
    audList = [aud];
  } else if (Array.isArray(aud) && aud.length > 0 && aud.every((a) => typeof a === "string" && a.trim())) {
    audList = aud;
  } else {
    throw new OidcAuthError("ID token missing valid aud claim.");
  }
  if (!audList.includes(opts.clientId)) {
    throw new OidcAuthError("ID token audience does not include client ID.");
  }

  if (audList.length > 1 && (typeof claims.azp !== "string" || claims.azp !== opts.clientId)) {
    throw new OidcAuthError("ID token with multiple audiences requires matching azp.");
  }
  if (claims.azp !== undefined && (typeof claims.azp !== "string" || claims.azp !== opts.clientId)) {
    throw new OidcAuthError("ID token azp mismatch.");
  }

  if (typeof claims.nonce !== "string" || claims.nonce !== opts.expectedNonce) {
    throw new OidcAuthError("OIDC ID token nonce mismatch.");
  }

  if (typeof claims.exp !== "number" || !Number.isFinite(claims.exp)) {
    throw new OidcAuthError("ID token missing valid numeric exp claim.");
  }
  if (nowSec >= claims.exp + skew) {
    throw new OidcAuthError("ID token is expired.");
  }

  if (typeof claims.iat !== "number" || !Number.isFinite(claims.iat)) {
    throw new OidcAuthError("ID token missing valid numeric iat claim.");
  }
  if (claims.iat > nowSec + skew) {
    throw new OidcAuthError("ID token iat is in the future.");
  }

  if (claims.nbf !== undefined) {
    if (typeof claims.nbf !== "number" || !Number.isFinite(claims.nbf)) {
      throw new OidcAuthError("ID token has invalid non-numeric nbf claim.");
    }
    if (nowSec + skew < claims.nbf) {
      throw new OidcAuthError("ID token is not yet valid (nbf).");
    }
  }

  return claims;
}

export function extractPrincipalFromClaims(
  claims: Record<string, unknown>
): OidcPrincipal {
  const sub = typeof claims.sub === "string" ? claims.sub.trim() : "";
  const tenantRaw =
    claims.tenant_id ?? claims.tid ?? claims.tenant ?? "";
  const tenantId = typeof tenantRaw === "string" ? tenantRaw.trim() : "";
  if (!sub || !tenantId) {
    throw new OidcAuthError("Token missing required sub or tenant_id claim.");
  }
  const roles = Array.isArray(claims.roles)
    ? claims.roles.filter((r): r is string => typeof r === "string")
    : ["rep"];
  const territories = Array.isArray(claims.territories)
    ? claims.territories.filter((t): t is string => typeof t === "string")
    : [];
  const scopeStr = typeof claims.scope === "string" ? claims.scope : "";
  const scopes = scopeStr.split(/\s+/).filter(Boolean);
  return { userId: sub, tenantId, roles, territories, scopes };
}

export function buildTenantUserKey(principal: OidcPrincipal | null): string | null {
  if (!principal || !principal.tenantId || !principal.userId) {
    return null;
  }
  return `${principal.tenantId}:${principal.userId}`;
}

export function isSessionExpired(session: OidcSession | null, skewSeconds = 30): boolean {
  if (!session) return true;
  return Date.now() >= session.expiresAtMs - skewSeconds * 1000;
}

export function sessionFromToken(
  accessToken: string,
  options: { idToken?: string; refreshToken?: string; expiresInSeconds?: number } = {}
): OidcSession {
  const claims = decodeJwtPayload(accessToken);
  const principal = extractPrincipalFromClaims(claims);
  const expClaim = typeof claims.exp === "number" ? claims.exp * 1000 : undefined;
  const expiresAtMs =
    expClaim ??
    (options.expiresInSeconds
      ? Date.now() + options.expiresInSeconds * 1000
      : Date.now() + 3600 * 1000);
  if (Date.now() >= expiresAtMs) {
    throw new OidcAuthError("Token is already expired.");
  }
  return {
    accessToken,
    idToken: options.idToken,
    refreshToken: options.refreshToken,
    expiresAtMs,
    principal,
  };
}

export async function discoverOidcEndpoints(
  config: OidcConfig,
  fetchFn: typeof fetch = fetch
): Promise<{ authorizationEndpoint: string; tokenEndpoint: string; endSessionEndpoint?: string }> {
  validateOidcEndpointUrl(config.issuer, "issuer");
  if (config.redirectUri.startsWith("http://") || config.redirectUri.startsWith("https://")) {
    validateOidcEndpointUrl(config.redirectUri, "redirect_uri");
  }

  if (config.authorizationEndpoint && config.tokenEndpoint) {
    return {
      authorizationEndpoint: validateOidcEndpointUrl(
        config.authorizationEndpoint,
        "authorization_endpoint"
      ),
      tokenEndpoint: validateOidcEndpointUrl(config.tokenEndpoint, "token_endpoint"),
      endSessionEndpoint: config.endSessionEndpoint
        ? validateOidcEndpointUrl(config.endSessionEndpoint, "end_session_endpoint")
        : undefined,
    };
  }
  const res = await fetchFn(`${config.issuer}/.well-known/openid-configuration`);
  if (!res.ok) {
    throw new OidcAuthError(`OIDC discovery failed with HTTP ${res.status}.`);
  }
  const doc = (await res.json()) as Record<string, unknown>;
  if (typeof doc.issuer !== "string" || !doc.issuer.trim()) {
    throw new OidcAuthError("OIDC discovery document missing issuer.");
  }
  if (doc.issuer !== config.issuer) {
    throw new OidcAuthError("OIDC discovery issuer mismatch.");
  }

  const rawAuth =
    config.authorizationEndpoint ||
    (typeof doc.authorization_endpoint === "string" ? doc.authorization_endpoint : "");
  const rawToken =
    config.tokenEndpoint ||
    (typeof doc.token_endpoint === "string" ? doc.token_endpoint : "");
  const rawEndSession =
    config.endSessionEndpoint ||
    (typeof doc.end_session_endpoint === "string" ? doc.end_session_endpoint : undefined);

  if (!rawAuth || !rawToken) {
    throw new OidcAuthError("OIDC discovery missing authorization_endpoint or token_endpoint.");
  }
  if (typeof doc.jwks_uri === "string" && doc.jwks_uri.trim()) {
    validateOidcEndpointUrl(doc.jwks_uri, "jwks_uri");
  }

  return {
    authorizationEndpoint: validateOidcEndpointUrl(rawAuth, "authorization_endpoint"),
    tokenEndpoint: validateOidcEndpointUrl(rawToken, "token_endpoint"),
    endSessionEndpoint: rawEndSession
      ? validateOidcEndpointUrl(rawEndSession, "end_session_endpoint")
      : undefined,
  };
}

export async function buildAuthorizationUrl(
  config: OidcConfig,
  endpoints: { authorizationEndpoint: string },
  storage: Pick<Storage, "setItem"> | null = typeof window !== "undefined" ? window.sessionStorage : null
): Promise<{ url: string; tx: PkceTransaction }> {
  const { codeVerifier, codeChallenge } = await generatePkcePair();
  const tx: PkceTransaction = {
    state: randomBase64Url(24),
    nonce: randomBase64Url(24),
    codeVerifier,
    redirectUri: config.redirectUri,
    createdAt: Date.now(),
  };
  storage?.setItem(TX_STORAGE_KEY, JSON.stringify(tx));

  const params = new URLSearchParams({
    response_type: "code",
    client_id: config.clientId,
    redirect_uri: config.redirectUri,
    scope: config.scope,
    state: tx.state,
    nonce: tx.nonce,
    code_challenge: codeChallenge,
    code_challenge_method: "S256",
  });
  if (config.audience) {
    params.set("audience", config.audience);
  }
  return {
    url: `${endpoints.authorizationEndpoint}?${params.toString()}`,
    tx,
  };
}

export async function completeAuthCallback(
  params: { code?: string | null; state?: string | null; error?: string | null; errorDescription?: string | null },
  config: OidcConfig,
  endpoints: { tokenEndpoint: string },
  options: {
    storage?: Pick<Storage, "getItem" | "removeItem"> | null;
    fetchFn?: typeof fetch;
    nowMs?: number;
  } = {}
): Promise<OidcSession> {
  const storage = options.storage ?? (typeof window !== "undefined" ? window.sessionStorage : null);
  const fetchFn = options.fetchFn ?? fetch;
  const nowMs = options.nowMs ?? Date.now();

  if (params.error) {
    storage?.removeItem(TX_STORAGE_KEY);
    throw new OidcAuthError(params.errorDescription || `OIDC login error: ${params.error}`);
  }
  if (!params.code || !params.state) {
    storage?.removeItem(TX_STORAGE_KEY);
    throw new OidcAuthError("OIDC callback missing required code or state.");
  }
  const rawTx = storage?.getItem(TX_STORAGE_KEY);
  storage?.removeItem(TX_STORAGE_KEY);
  if (!rawTx) {
    throw new OidcAuthError("Missing PKCE transaction state (session expired or invalid).");
  }
  let tx: PkceTransaction;
  try {
    tx = JSON.parse(rawTx) as PkceTransaction;
  } catch {
    throw new OidcAuthError("Malformed PKCE transaction state.");
  }
  if (typeof tx.createdAt !== "number" || !Number.isFinite(tx.createdAt)) {
    throw new OidcAuthError("Invalid PKCE transaction timestamp.");
  }
  if (tx.createdAt > nowMs + PKCE_TX_FUTURE_SKEW_MS) {
    throw new OidcAuthError("PKCE transaction timestamp is in the future.");
  }
  if (nowMs - tx.createdAt > PKCE_TX_MAX_AGE_MS) {
    throw new OidcAuthError("PKCE transaction expired (exceeded 10-minute TTL).");
  }
  if (tx.state !== params.state) {
    throw new OidcAuthError("OIDC state mismatch.");
  }

  const body = new URLSearchParams({
    grant_type: "authorization_code",
    client_id: config.clientId,
    code: params.code,
    redirect_uri: tx.redirectUri,
    code_verifier: tx.codeVerifier,
  });

  const tokenRes = await fetchFn(endpoints.tokenEndpoint, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: body.toString(),
  });
  if (!tokenRes.ok) {
    throw new OidcAuthError(`Token exchange failed with HTTP ${tokenRes.status}.`);
  }
  const tokenJson = (await tokenRes.json()) as Record<string, unknown>;
  const accessToken = typeof tokenJson.access_token === "string" ? tokenJson.access_token : "";
  if (!accessToken) {
    throw new OidcAuthError("Token response missing access_token.");
  }
  const idToken = typeof tokenJson.id_token === "string" ? tokenJson.id_token : undefined;
  const requestedScopes = config.scope.split(/\s+/).filter(Boolean);
  if (requestedScopes.includes("openid") && !idToken) {
    throw new OidcAuthError("Token response missing required id_token for openid scope.");
  }
  if (idToken) {
    validateIdTokenClaims(idToken, {
      issuer: config.issuer,
      clientId: config.clientId,
      expectedNonce: tx.nonce,
    });
  }
  const refreshToken =
    typeof tokenJson.refresh_token === "string" ? tokenJson.refresh_token : undefined;
  const expiresIn =
    typeof tokenJson.expires_in === "number" ? tokenJson.expires_in : undefined;

  return sessionFromToken(accessToken, {
    idToken,
    refreshToken,
    expiresInSeconds: expiresIn,
  });
}

export async function refreshOidcSession(
  session: OidcSession,
  config: OidcConfig,
  endpoints: { tokenEndpoint: string },
  fetchFn: typeof fetch = fetch
): Promise<OidcSession> {
  if (!session.refreshToken) {
    throw new OidcAuthError("No refresh token available.");
  }
  const body = new URLSearchParams({
    grant_type: "refresh_token",
    client_id: config.clientId,
    refresh_token: session.refreshToken,
  });
  const res = await fetchFn(endpoints.tokenEndpoint, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: body.toString(),
  });
  if (!res.ok) {
    throw new OidcAuthError(`Token refresh failed with HTTP ${res.status}.`);
  }
  const tokenJson = (await res.json()) as Record<string, unknown>;
  const accessToken = typeof tokenJson.access_token === "string" ? tokenJson.access_token : "";
  if (!accessToken) {
    throw new OidcAuthError("Refresh response missing access_token.");
  }
  return sessionFromToken(accessToken, {
    idToken: typeof tokenJson.id_token === "string" ? tokenJson.id_token : session.idToken,
    refreshToken:
      typeof tokenJson.refresh_token === "string"
        ? tokenJson.refresh_token
        : session.refreshToken,
    expiresInSeconds:
      typeof tokenJson.expires_in === "number" ? tokenJson.expires_in : undefined,
  });
}

export function createSingleFlightTokenGetter(deps: {
  getSession: () => OidcSession | null;
  getGeneration: () => number;
  getConfig: () => OidcConfig | null;
  refresh: (session: OidcSession, config: OidcConfig) => Promise<OidcSession>;
  onSessionRefreshed: (session: OidcSession) => void;
  onSessionInvalidated: () => void;
}): () => Promise<string | null> {
  let inFlight: { promise: Promise<string | null>; generation: number } | null = null;

  return async () => {
    const cur = deps.getSession();
    if (!cur) return null;
    if (!isSessionExpired(cur, 30)) {
      return cur.accessToken;
    }

    const gen = deps.getGeneration();
    if (inFlight && inFlight.generation === gen) {
      return inFlight.promise;
    }

    const cfg = deps.getConfig();
    if (!cfg || !cur.refreshToken) {
      deps.onSessionInvalidated();
      return null;
    }

    let currentRefresh: Promise<string | null> | null = null;
    currentRefresh = (async () => {
      try {
        const renewed = await deps.refresh(cur, cfg);
        // If logout or 401 invalidation bumped generation mid-flight, discard stale result.
        if (deps.getGeneration() !== gen) {
          return null;
        }
        deps.onSessionRefreshed(renewed);
        return renewed.accessToken;
      } catch {
        if (deps.getGeneration() === gen) {
          deps.onSessionInvalidated();
        }
        return null;
      } finally {
        if (inFlight && inFlight.promise === currentRefresh) {
          inFlight = null;
        }
      }
    })();

    inFlight = { promise: currentRefresh, generation: gen };
    return currentRefresh;
  };
}

export interface OidcCallbackParams {
  code?: string | null;
  state?: string | null;
  error?: string | null;
  errorDescription?: string | null;
}

export function createSingleFlightCallbackRunner(
  execute: (params: OidcCallbackParams) => Promise<OidcSession>
): (params: OidcCallbackParams) => Promise<OidcSession> {
  const inflightOrCompleted = new Map<string, Promise<OidcSession>>();

  return (params: OidcCallbackParams) => {
    const key = `${params.code ?? ""}:${params.state ?? ""}:${params.error ?? ""}`;
    const existing = inflightOrCompleted.get(key);
    if (existing) {
      return existing;
    }

    const run = execute(params).catch((err) => {
      // Allow a subsequent fresh login attempt (or retry with new state) after failure.
      inflightOrCompleted.delete(key);
      throw err;
    });

    inflightOrCompleted.set(key, run);
    return run;
  };
}

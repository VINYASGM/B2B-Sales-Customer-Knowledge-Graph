/**
 * DPDP-safe Service Worker caching policy (ADR-0010):
 * - Caches static app-shell assets only (/_next/static/*, icons, fonts).
 * - NEVER caches authenticated /api/*, /mcp, /scim/*, or /.well-known/* responses.
 */
const FORBIDDEN_PREFIXES = ["/api/", "/mcp", "/scim/", "/.well-known/"];

export function isCacheableStaticAsset(urlString: string, method = "GET"): boolean {
  if (method.toUpperCase() !== "GET") {
    return false;
  }

  let pathname: string;
  try {
    const parsed = new URL(urlString, "http://localhost");
    pathname = parsed.pathname;
  } catch {
    return false;
  }

  if (FORBIDDEN_PREFIXES.some((prefix) => pathname === prefix || pathname.startsWith(prefix))) {
    return false;
  }

  if (pathname.startsWith("/_next/static/")) {
    return true;
  }

  return /\.(?:css|js|woff2|png|svg|ico)$/i.test(pathname);
}

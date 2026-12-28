const CACHE_NAME = "ckg-static-shell-v1";
const FORBIDDEN_PREFIXES = ["/api/", "/mcp", "/scim/", "/.well-known/"];

function isCacheable(request) {
  if (request.method !== "GET") return false;
  const url = new URL(request.url);
  if (FORBIDDEN_PREFIXES.some((p) => url.pathname === p || url.pathname.startsWith(p))) {
    return false;
  }
  return (
    url.pathname.startsWith("/_next/static/") ||
    /\.(?:css|js|woff2|png|svg|ico)$/i.test(url.pathname)
  );
}

self.addEventListener("install", (event) => {
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  if (!isCacheable(event.request)) {
    return; // Never intercept or cache /api/*, /mcp, /scim/*, or mutations
  }
  event.respondWith(
    caches.match(event.request).then(
      (cached) =>
        cached ||
        fetch(event.request).then((res) => {
          if (res.ok) {
            const copy = res.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(event.request, copy));
          }
          return res;
        })
    )
  );
});

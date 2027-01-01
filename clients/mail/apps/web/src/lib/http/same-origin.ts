// Refuses state-changing requests that another site started.
//
// Lax cookies already stop most cross-site posts. This also refuses a site
// that shares our registrable domain (a sibling subdomain), which Lax lets
// through. A browser always sends Origin on a non-GET fetch or form post.

const SAFE_METHODS = new Set(["GET", "HEAD", "OPTIONS"]);

// Browsers post CSP violation reports themselves, sometimes without Origin.
const EXEMPT_PATHS = new Set(["/api/csp-report"]);

type RequestLike = {
  method: string;
  headers: { get(name: string): string | null };
};

export function isSameOrigin(request: RequestLike): boolean {
  const origin = request.headers.get("origin");
  if (!origin) return SAFE_METHODS.has(request.method.toUpperCase());
  const host = request.headers.get("x-forwarded-host") ?? request.headers.get("host");
  if (!host) return false;
  try {
    return new URL(origin).host === host;
  } catch {
    return false;
  }
}

// True when the middleware must refuse this request with 403.
export function refuseCrossSite(request: RequestLike, pathname: string): boolean {
  if (SAFE_METHODS.has(request.method.toUpperCase())) return false;
  if (!pathname.startsWith("/api/")) return false;
  if (EXEMPT_PATHS.has(pathname)) return false;
  return !isSameOrigin(request);
}

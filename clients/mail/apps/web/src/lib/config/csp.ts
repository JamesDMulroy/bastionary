/** Content-Security-Policy for the signed-in mail pages. */
export function contentSecurityPolicy(
  nonce: string,
  idp: string | undefined,
  https: boolean,
  dev = false,
): string {
  const connectSrc = idp ? `connect-src 'self' ${idp} ${idp.replace(/^http/, "ws")}` : "connect-src 'self'";
  return [
    "default-src 'self'",
    // `next dev` runs its module loader and React's debug tools through eval(); without
    // 'unsafe-eval' the page never starts. Production builds never get it.
    `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'${dev ? " 'unsafe-eval'" : ""}`,
    // <style> elements need the nonce. Inline style attributes (React's style={{...}},
    // used by the virtual message list to position rows) cannot run code, so allow them.
    `style-src 'self' 'nonce-${nonce}'`,
    "style-src-attr 'unsafe-inline'",
    "img-src 'self' data: blob:",
    "font-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
    connectSrc,
    // Only over https: on a plain-http install it would make the browser fetch every
    // file over https and the page would not load.
    ...(https ? ["upgrade-insecure-requests"] : []),
    // CSP violation reporting: modern Reporting API group + legacy fallback.
    "report-to csp-endpoint",
    "report-uri /api/csp-report",
  ].join("; ");
}

/** True when the browser reached this server over https (directly or via a proxy). */
export function requestIsHttps(forwardedProto: string | null, urlProtocol: string): boolean {
  const proto = forwardedProto?.split(",")[0]?.trim().toLowerCase() || urlProtocol.replace(/:$/, "").toLowerCase();
  return proto === "https";
}

import { AUTH_COOKIE_NAMES } from "@/lib/auth/server-session";
import { type NextRequest, NextResponse } from "next/server";
import { bastionaryOrigin } from "@/lib/config/site";

export async function middleware(request: NextRequest) {
  const nonce = Buffer.from(crypto.randomUUID()).toString("base64");

  const idp = bastionaryOrigin();
  const connectSrc = idp ? `connect-src 'self' ${idp} ${idp.replace(/^http/, "ws")}` : "connect-src 'self'";

  const cspHeader = [
    "default-src 'self'",
    `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'`,
    `style-src 'self' 'nonce-${nonce}'`,
    "img-src 'self' data: blob:",
    "font-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
    connectSrc,
    "upgrade-insecure-requests",
    // CSP violation reporting: modern Reporting API group + legacy fallback.
    "report-to csp-endpoint",
    "report-uri /api/csp-report",
  ].join("; ");

  // Attaches the CSP and the Reporting API endpoint declaration to a response.
  // `Reporting-Endpoints` names the `csp-endpoint` group referenced by `report-to`.
  const withSecurityHeaders = (response: NextResponse): NextResponse => {
    response.headers.set("Content-Security-Policy", cspHeader);
    response.headers.set("Reporting-Endpoints", 'csp-endpoint="/api/csp-report"');
    return response;
  };

  const requestHeaders = new Headers(request.headers);
  requestHeaders.set("x-nonce", nonce);

  const pathname = request.nextUrl.pathname;

  // CalDAV (RFC 4791) requests pass through middleware untouched. The
  // route handler at `/api/caldav/[[...path]]` accepts POST + the
  // `X-CalDAV-Method: PROPFIND|REPORT` tunnel header (because Next.js
  // App Router only allows standard HTTP verbs as named exports);
  // production deploys behind Caddy translate real PROPFIND/REPORT
  // verbs into the tunneled form using a small reverse-proxy shim.
  if (pathname.startsWith("/api/caldav")) {
    return withSecurityHeaders(NextResponse.next({ request: { headers: requestHeaders } }));
  }

  const accessToken = request.cookies.get(AUTH_COOKIE_NAMES.accessToken)?.value;
  const refreshToken = request.cookies.get(AUTH_COOKIE_NAMES.refreshToken)?.value;

  if (accessToken || refreshToken) {
    return withSecurityHeaders(NextResponse.next({ request: { headers: requestHeaders } }));
  }

  const loginUrl = new URL("/login", request.nextUrl.origin);
  loginUrl.searchParams.set("next", `${request.nextUrl.pathname}${request.nextUrl.search}`);
  return withSecurityHeaders(NextResponse.redirect(loginUrl));
}

export const config = {
  matcher: ["/inbox/:path*", "/mail/:path*"],
};

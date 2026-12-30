import { AUTH_COOKIE_NAMES } from "@/lib/auth/server-session";
import { type NextRequest, NextResponse } from "next/server";
import { bastionaryOrigin, publicOrigin } from "@/lib/config/site";
import { contentSecurityPolicy, requestIsHttps } from "@/lib/config/csp";

export async function middleware(request: NextRequest) {
  const nonce = Buffer.from(crypto.randomUUID()).toString("base64");

  const https = requestIsHttps(request.headers.get("x-forwarded-proto"), request.nextUrl.protocol);
  const cspHeader = contentSecurityPolicy(
    nonce,
    bastionaryOrigin(),
    https,
    process.env.NODE_ENV === "development",
  );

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

  const loginUrl = new URL("/login", publicOrigin(request.nextUrl.origin));
  loginUrl.searchParams.set("next", `${request.nextUrl.pathname}${request.nextUrl.search}`);
  return withSecurityHeaders(NextResponse.redirect(loginUrl));
}

export const config = {
  matcher: ["/inbox/:path*", "/mail/:path*"],
};

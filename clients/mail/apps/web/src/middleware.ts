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
  matcher: ["/inbox/:path*", "/mail/:path*", "/calendar/:path*"],
};

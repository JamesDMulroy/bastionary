import {
  AUTH_COOKIE_NAMES,
  clearAuthCookies,
  getOidcConfiguration,
  setAuthCookies,
} from "@/lib/auth/server-session";
import { checkRateLimit, ipFromRequest } from "@/lib/rate-limit";
import { exchangeAuthorizationCode, verifyIdToken } from "@bastionarymail/core";
import { type NextRequest, NextResponse } from "next/server";
import { safeNextPath } from "@/lib/auth/next-path";

function cookieValue(request: NextRequest, name: string): string | null {
  return request.cookies.get(name)?.value ?? null;
}

function getClientId(): string {
  const clientId =
    process.env.BASTIONARY_OIDC_CLIENT_ID ?? process.env.NEXT_PUBLIC_BASTIONARY_OIDC_CLIENT_ID;
  if (!clientId) {
    throw new Error("Missing BASTIONARY_OIDC_CLIENT_ID.");
  }
  return clientId;
}

export async function GET(request: NextRequest) {
  const ip = ipFromRequest(request);
  const rl = checkRateLimit(`auth:callback:${ip}`, { limit: 20, windowMs: 60_000 });
  if (rl.limited) {
    return NextResponse.redirect(new URL("/login?error=rate_limited", request.nextUrl.origin));
  }

  const code = request.nextUrl.searchParams.get("code");
  const state = request.nextUrl.searchParams.get("state");
  const upstreamError = request.nextUrl.searchParams.get("error");
  const upstreamErrorDescription = request.nextUrl.searchParams.get("error_description");
  const expectedState = cookieValue(request, AUTH_COOKIE_NAMES.oauthState);
  const verifier = cookieValue(request, AUTH_COOKIE_NAMES.pkceVerifier);
  const nextPath = safeNextPath(cookieValue(request, AUTH_COOKIE_NAMES.postLoginRedirect));

  if (upstreamError) {
    const response = NextResponse.redirect(
      new URL(`/login?error=${encodeURIComponent(upstreamError)}`, request.nextUrl.origin),
    );
    clearAuthCookies(response);
    if (upstreamErrorDescription) {
      response.headers.set("X-Bastionary-Auth-Error", upstreamErrorDescription);
    }
    return response;
  }

  if (!code || !state || !verifier || !expectedState || state !== expectedState) {
    const response = NextResponse.redirect(
      new URL("/login?error=state_mismatch", request.nextUrl.origin),
    );
    clearAuthCookies(response);
    return response;
  }

  try {
    const configuration = await getOidcConfiguration();
    const redirectUri = new URL("/api/auth/callback", request.nextUrl.origin).toString();
    const clientId = getClientId();
    const tokenSet = await exchangeAuthorizationCode({
      tokenEndpoint: configuration.tokenEndpoint,
      clientId,
      clientSecret: process.env.BASTIONARY_OIDC_CLIENT_SECRET,
      code,
      codeVerifier: verifier,
      redirectUri,
    });

    // Bastionary always issues an id_token on the openid scope. Require it and
    // the nonce we set, so the signature and nonce checks can never be skipped.
    const expectedNonce = cookieValue(request, AUTH_COOKIE_NAMES.oauthNonce);
    if (!tokenSet.id_token || !expectedNonce) {
      const response = NextResponse.redirect(
        new URL("/login?error=id_token_invalid", request.nextUrl.origin),
      );
      clearAuthCookies(response);
      return response;
    }

    try {
      await verifyIdToken({
        idToken: tokenSet.id_token,
        jwksUri: configuration.jwksUri,
        issuer: configuration.issuer,
        audience: clientId,
        nonce: expectedNonce,
      });
    } catch (verifyErr) {
      const response = NextResponse.redirect(
        new URL("/login?error=id_token_invalid", request.nextUrl.origin),
      );
      clearAuthCookies(response);
      if (verifyErr instanceof Error) {
        response.headers.set("X-Bastionary-Auth-Error", "id_token_verification_failed");
      }
      return response;
    }

    const response = NextResponse.redirect(new URL(nextPath, request.nextUrl.origin));
    // Delete the one-time sign-in cookies first: response.cookies rewrites every
    // Set-Cookie header it writes, so calling it after setAuthCookies (which
    // appends raw headers) would drop the session cookies.
    response.cookies.delete(AUTH_COOKIE_NAMES.pkceVerifier);
    response.cookies.delete(AUTH_COOKIE_NAMES.oauthState);
    response.cookies.delete(AUTH_COOKIE_NAMES.oauthNonce);
    response.cookies.delete(AUTH_COOKIE_NAMES.postLoginRedirect);
    setAuthCookies(response, tokenSet);
    return response;
  } catch {
    const response = NextResponse.redirect(
      new URL("/login?error=token_exchange_failed", request.nextUrl.origin),
    );
    clearAuthCookies(response);
    return response;
  }
}

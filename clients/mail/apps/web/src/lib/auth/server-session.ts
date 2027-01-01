import { refreshAuthorization } from "@bastionary-mail/core";
import { MAIL_SERVER_HOST } from "@/lib/config/site";
import {
  type JWTPayload,
  createRemoteJWKSet,
  decodeJwt,
  errors as joseErrors,
  jwtVerify,
} from "jose";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import type { NextRequest } from "next/server";
import { isTokenRevoked } from "./token-blacklist";
import type { PublicSession, ServerSession, SessionUser } from "./types";

interface OidcConfiguration {
  issuer: string;
  authorizationEndpoint: string;
  tokenEndpoint: string;
  jwksUri: string;
}

type RequestLike = NextRequest | Request;

// In production the session cookies carry the __Host- prefix, so the browser accepts them only
// from this exact host over HTTPS, and a sibling subdomain cannot plant its own session.
// Browsers refuse __Host- cookies without Secure, so local development keeps the plain names.
const HOST_PREFIX = process.env.NODE_ENV === "production" ? "__Host-" : "";

export const AUTH_COOKIE_NAMES = {
  accessToken: `${HOST_PREFIX}bm_access_token`,
  refreshToken: `${HOST_PREFIX}bm_refresh_token`,
  pkceVerifier: "bm_pkce_verifier",
  oauthState: "bm_oauth_state",
  oauthNonce: "bm_oauth_nonce",
  postLoginRedirect: "bm_auth_next",
} as const;

const DEFAULT_JMAP_SESSION_URL = `https://${MAIL_SERVER_HOST}/.well-known/jmap`;

let oidcConfigPromise: Promise<OidcConfiguration> | null = null;

function env(name: string): string | undefined {
  const value = process.env[name]?.trim();
  return value ? value : undefined;
}

function getCookieValueFromRequest(request: RequestLike, name: string): string | null {
  const cookieHeader = request.headers.get("cookie");
  if (!cookieHeader) {
    return null;
  }

  const segments = cookieHeader.split(";");
  for (const segment of segments) {
    const [rawName, ...rawValueParts] = segment.trim().split("=");
    if (rawName === name) {
      return decodeURIComponent(rawValueParts.join("="));
    }
  }

  return null;
}

function buildCookieOptions(maxAge?: number) {
  return {
    httpOnly: true,
    sameSite: "lax" as const,
    secure: process.env.NODE_ENV === "production",
    path: "/",
    ...(maxAge ? { maxAge } : {}),
  };
}

function deriveUser(payload: JWTPayload): SessionUser {
  return {
    subject: typeof payload.sub === "string" ? payload.sub : "unknown",
    email: typeof payload.email === "string" ? payload.email : null,
    name: typeof payload.name === "string" ? payload.name : null,
    preferredUsername:
      typeof payload.preferred_username === "string"
        ? payload.preferred_username
        : typeof payload.preferredUsername === "string"
          ? payload.preferredUsername
          : null,
  };
}

function deriveAccountId(payload: JWTPayload): string | null {
  const candidateKeys = ["jmap_account_id", "mail_account_id", "account_id", "accountId"];

  for (const key of candidateKeys) {
    const value = payload[key];
    if (typeof value === "string" && value.length > 0) {
      return value;
    }
  }

  return null;
}

function normalizeEndpoint(value: string | undefined): string | undefined {
  if (!value) {
    return undefined;
  }

  try {
    return new URL(value).toString();
  } catch {
    return undefined;
  }
}

async function discoverOidcConfiguration(): Promise<OidcConfiguration> {
  const configuredIssuer =
    normalizeEndpoint(env("BASTIONARY_OIDC_ISSUER") ?? env("NEXT_PUBLIC_BASTIONARY_OIDC_ISSUER"));
  if (!configuredIssuer) {
    throw new Error("BASTIONARY_OIDC_ISSUER is not set: point it at your Bastionary server.");
  }
  const authorizationEndpoint = normalizeEndpoint(
    env("BASTIONARY_OIDC_AUTHORIZE_ENDPOINT") ??
      env("NEXT_PUBLIC_BASTIONARY_OIDC_AUTHORIZE_ENDPOINT"),
  );
  const tokenEndpoint = normalizeEndpoint(env("BASTIONARY_OIDC_TOKEN_ENDPOINT"));
  const jwksUri = normalizeEndpoint(env("BASTIONARY_OIDC_JWKS_URI"));

  if (authorizationEndpoint && tokenEndpoint && jwksUri) {
    return {
      issuer: configuredIssuer,
      authorizationEndpoint,
      tokenEndpoint,
      jwksUri,
    };
  }

  const wellKnownUrl = new URL("/.well-known/openid-configuration", configuredIssuer);
  const response = await fetch(wellKnownUrl, {
    headers: { Accept: "application/json" },
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(
      `Failed to load OIDC discovery document (${response.status}) from ${wellKnownUrl.toString()}.`,
    );
  }

  const document = (await response.json()) as {
    issuer?: string;
    authorization_endpoint?: string;
    token_endpoint?: string;
    jwks_uri?: string;
  };

  if (!document.authorization_endpoint || !document.token_endpoint || !document.jwks_uri) {
    throw new Error("OIDC discovery document is missing required endpoints.");
  }

  // The discovery document must name the issuer we were configured with, so a
  // swapped or spoofed document cannot change who we trust.
  const sameIssuer = (a: string) => a.replace(/\/+$/, "");
  if (!document.issuer || sameIssuer(document.issuer) !== sameIssuer(configuredIssuer)) {
    throw new Error("OIDC discovery issuer does not match BASTIONARY_OIDC_ISSUER.");
  }

  return {
    issuer: document.issuer,
    authorizationEndpoint: document.authorization_endpoint,
    tokenEndpoint: document.token_endpoint,
    jwksUri: document.jwks_uri,
  };
}

export async function getOidcConfiguration(): Promise<OidcConfiguration> {
  if (!oidcConfigPromise) {
    oidcConfigPromise = discoverOidcConfiguration().catch((error: unknown) => {
      oidcConfigPromise = null;
      throw error;
    });
  }

  return oidcConfigPromise;
}

function getOidcClientId(): string {
  const clientId = env("BASTIONARY_OIDC_CLIENT_ID") ?? env("NEXT_PUBLIC_BASTIONARY_OIDC_CLIENT_ID");
  if (!clientId) {
    throw new Error("Missing BASTIONARY_OIDC_CLIENT_ID.");
  }
  return clientId;
}

function getOidcClientSecret(): string | undefined {
  return env("BASTIONARY_OIDC_CLIENT_SECRET");
}

function getJwtAudience(): string | string[] {
  const explicit = env("BASTIONARY_OIDC_AUDIENCE");
  if (explicit) {
    return explicit
      .split(",")
      .map((value) => value.trim())
      .filter(Boolean);
  }

  return getOidcClientId();
}

// One key set per URI, so keys are cached between requests instead of
// fetched for every token.
const jwksByUri = new Map<string, ReturnType<typeof createRemoteJWKSet>>();
function jwksFor(uri: string): ReturnType<typeof createRemoteJWKSet> {
  let jwks = jwksByUri.get(uri);
  if (!jwks) {
    jwks = createRemoteJWKSet(new URL(uri));
    jwksByUri.set(uri, jwks);
  }
  return jwks;
}

async function verifyAccessToken(token: string): Promise<{ payload: JWTPayload; issuer: string }> {
  const configuration = await getOidcConfiguration();
  const jwks = jwksFor(configuration.jwksUri);

  const verified = await jwtVerify(token, jwks, {
    issuer: configuration.issuer,
    audience: getJwtAudience(),
  });

  return {
    payload: verified.payload,
    issuer: configuration.issuer,
  };
}

function isExpiredTokenError(error: unknown): boolean {
  return error instanceof joseErrors.JWTExpired;
}

function isJwtVerificationError(error: unknown): boolean {
  // Only a token problem means "try the refresh token". Other errors, such as the sign-in
  // server being unreachable, are passed up instead of silently signing the person out.
  return error instanceof joseErrors.JOSEError;
}

function expiresAtFromToken(accessToken: string, fallbackExpiresIn?: number): string {
  try {
    const payload = decodeJwt(accessToken);
    if (typeof payload.exp === "number") {
      return new Date(payload.exp * 1000).toISOString();
    }
  } catch {}

  const maxAge = fallbackExpiresIn ?? 3600;
  return new Date(Date.now() + maxAge * 1000).toISOString();
}

export function getJmapSessionUrl(): string {
  return normalizeEndpoint(env("BASTIONARY_JMAP_SESSION_URL")) ?? DEFAULT_JMAP_SESSION_URL;
}

export function toPublicSession(session: ServerSession | null): PublicSession | null {
  if (!session) {
    return null;
  }

  const { accessToken: _accessToken, refreshToken: _refreshToken, ...publicSession } = session;
  return publicSession;
}

export async function createSessionFromTokens(
  accessToken: string,
  refreshToken: string | null,
): Promise<ServerSession> {
  const verified = await verifyAccessToken(accessToken);

  // Check if this token's JTI has been revoked (logout event)
  const jti = verified.payload.jti;
  if (typeof jti === "string" && (await isTokenRevoked(jti))) {
    throw new Error("Token has been revoked");
  }

  return {
    issuer: verified.issuer,
    expiresAt: expiresAtFromToken(accessToken),
    accountId: deriveAccountId(verified.payload),
    user: deriveUser(verified.payload),
    accessToken,
    refreshToken,
  };
}

async function readCookieStoreValue(name: string): Promise<string | null> {
  const cookieStore = await cookies();
  return cookieStore.get(name)?.value ?? null;
}

export async function getServerSession(request?: RequestLike): Promise<ServerSession | null> {
  const accessToken = request
    ? getCookieValueFromRequest(request, AUTH_COOKIE_NAMES.accessToken)
    : await readCookieStoreValue(AUTH_COOKIE_NAMES.accessToken);

  const refreshToken = request
    ? getCookieValueFromRequest(request, AUTH_COOKIE_NAMES.refreshToken)
    : await readCookieStoreValue(AUTH_COOKIE_NAMES.refreshToken);

  if (!accessToken) {
    if (!refreshToken) {
      return null;
    }

    try {
      const refreshed = await refreshSessionTokens(refreshToken);
      return await createSessionFromTokens(
        refreshed.access_token,
        refreshed.refresh_token ?? refreshToken,
      );
    } catch {
      return null;
    }
  }

  try {
    return await createSessionFromTokens(accessToken, refreshToken);
  } catch (error: unknown) {
    if (isExpiredTokenError(error) || isJwtVerificationError(error)) {
      if (!refreshToken) {
        return null;
      }

      try {
        const refreshed = await refreshSessionTokens(refreshToken);
        return await createSessionFromTokens(
          refreshed.access_token,
          refreshed.refresh_token ?? refreshToken,
        );
      } catch {
        return null;
      }
    }

    throw error;
  }
}

export class AuthenticationRequiredError extends Error {
  constructor(message = "Authentication required.") {
    super(message);
    this.name = "AuthenticationRequiredError";
  }
}

export async function requireServerSession(input?: {
  request?: RequestLike;
  loginPath?: string;
}): Promise<ServerSession> {
  const session = await getServerSession(input?.request);

  if (session) {
    return session;
  }

  if (input?.request) {
    throw new AuthenticationRequiredError();
  }

  redirect(input?.loginPath ?? "/login");
}

export function setAuthCookies(
  response: Response,
  tokenSet: {
    access_token: string;
    refresh_token?: string;
    expires_in?: number;
  },
): void {
  const headers = response.headers;
  const accessTokenExpiresAt = expiresAtFromToken(tokenSet.access_token, tokenSet.expires_in);
  const accessMaxAge = Math.max(
    60,
    Math.floor((new Date(accessTokenExpiresAt).getTime() - Date.now()) / 1000),
  );

  const accessCookie = serializeCookie(
    AUTH_COOKIE_NAMES.accessToken,
    tokenSet.access_token,
    buildCookieOptions(accessMaxAge),
  );
  headers.append("Set-Cookie", accessCookie);

  if (tokenSet.refresh_token) {
    const refreshCookie = serializeCookie(
      AUTH_COOKIE_NAMES.refreshToken,
      tokenSet.refresh_token,
      buildCookieOptions(60 * 60 * 24 * 30),
    );
    headers.append("Set-Cookie", refreshCookie);
  }
}

export function clearAuthCookies(response: Response): void {
  const headers = response.headers;
  for (const name of Object.values(AUTH_COOKIE_NAMES)) {
    headers.append("Set-Cookie", serializeCookie(name, "", { ...buildCookieOptions(), maxAge: 0 }));
  }
}

function serializeCookie(
  name: string,
  value: string,
  options: {
    httpOnly: boolean;
    sameSite: "lax";
    secure: boolean;
    path: string;
    maxAge?: number;
  },
): string {
  const attributes = [
    `${name}=${encodeURIComponent(value)}`,
    `Path=${options.path}`,
    `SameSite=${options.sameSite}`,
    options.httpOnly ? "HttpOnly" : "",
    options.secure ? "Secure" : "",
    typeof options.maxAge === "number" ? `Max-Age=${options.maxAge}` : "",
  ].filter(Boolean);

  return attributes.join("; ");
}

export async function refreshSessionTokens(refreshToken: string) {
  const configuration = await getOidcConfiguration();
  return refreshAuthorization({
    tokenEndpoint: configuration.tokenEndpoint,
    clientId: getOidcClientId(),
    clientSecret: getOidcClientSecret(),
    refreshToken,
    scope:
      env("BASTIONARY_OIDC_SCOPE") ??
      env("NEXT_PUBLIC_BASTIONARY_OIDC_SCOPE") ??
      "openid profile email offline_access",
  });
}

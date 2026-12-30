export interface BuildAuthorizeUrlOptions {
  authorizationEndpoint: string;
  clientId: string;
  redirectUri: string;
  scope: string;
  state: string;
  codeChallenge: string;
  nonce?: string;
  prompt?: string;
  loginHint?: string;
  responseType?: "code";
  extraParams?: Record<string, string | undefined>;
}

export interface ExchangeCodeOptions {
  tokenEndpoint: string;
  clientId: string;
  code: string;
  codeVerifier: string;
  redirectUri: string;
  clientSecret?: string;
}

export interface RefreshTokenOptions {
  tokenEndpoint: string;
  clientId: string;
  refreshToken: string;
  clientSecret?: string;
  scope?: string;
}

export interface OidcTokenSet {
  access_token: string;
  refresh_token?: string;
  token_type: string;
  expires_in?: number;
  id_token?: string;
  scope?: string;
}

function encodeBase64(input: string): string {
  const bytes = new TextEncoder().encode(input);
  let binary = "";

  for (const byte of bytes) {
    binary += String.fromCharCode(byte);
  }

  return btoa(binary);
}

function randomString(bytes = 32): string {
  const cryptoObject = globalThis.crypto;
  if (!cryptoObject?.getRandomValues) {
    throw new Error("Web Crypto is required for PKCE generation.");
  }

  const buffer = new Uint8Array(bytes);
  cryptoObject.getRandomValues(buffer);

  return base64UrlEncode(buffer);
}

function ensureCrypto(): Crypto {
  if (!globalThis.crypto?.subtle) {
    throw new Error("Web Crypto subtle API is required.");
  }

  return globalThis.crypto;
}

function base64UrlEncode(value: ArrayBuffer | Uint8Array): string {
  const bytes = value instanceof Uint8Array ? value : new Uint8Array(value);
  let binary = "";

  for (const byte of bytes) {
    binary += String.fromCharCode(byte);
  }

  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/g, "");
}

async function sha256(input: string): Promise<ArrayBuffer> {
  const cryptoObject = ensureCrypto();
  const encoder = new TextEncoder();
  return cryptoObject.subtle.digest("SHA-256", encoder.encode(input));
}

function buildFormBody(params: Record<string, string | undefined>): URLSearchParams {
  const body = new URLSearchParams();

  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined) {
      body.set(key, value);
    }
  }

  return body;
}

async function postTokenRequest(
  endpoint: string,
  body: URLSearchParams,
  clientId: string,
  clientSecret?: string,
): Promise<OidcTokenSet> {
  const headers = new Headers({
    Accept: "application/json",
    "Content-Type": "application/x-www-form-urlencoded",
  });

  if (clientSecret) {
    headers.set("Authorization", `Basic ${encodeBase64(`${clientId}:${clientSecret}`)}`);
  }

  const response = await fetch(endpoint, {
    method: "POST",
    headers,
    body,
    cache: "no-store",
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(`OIDC token exchange failed (${response.status}): ${detail}`);
  }

  return (await response.json()) as OidcTokenSet;
}

export function buildAuthorizeUrl(options: BuildAuthorizeUrlOptions): string {
  const url = new URL(options.authorizationEndpoint);
  url.searchParams.set("client_id", options.clientId);
  url.searchParams.set("redirect_uri", options.redirectUri);
  url.searchParams.set("response_type", options.responseType ?? "code");
  url.searchParams.set("scope", options.scope);
  url.searchParams.set("state", options.state);
  url.searchParams.set("code_challenge", options.codeChallenge);
  url.searchParams.set("code_challenge_method", "S256");

  if (options.nonce) {
    url.searchParams.set("nonce", options.nonce);
  }

  if (options.prompt) {
    url.searchParams.set("prompt", options.prompt);
  }

  if (options.loginHint) {
    url.searchParams.set("login_hint", options.loginHint);
  }

  for (const [key, value] of Object.entries(options.extraParams ?? {})) {
    if (value) {
      url.searchParams.set(key, value);
    }
  }

  return url.toString();
}

export async function createPkcePair(): Promise<{ codeVerifier: string; codeChallenge: string }> {
  const codeVerifier = randomString(48);
  const digest = await sha256(codeVerifier);

  return {
    codeVerifier,
    codeChallenge: base64UrlEncode(digest),
  };
}

export function createOAuthState(): string {
  return randomString(24);
}

export function createOAuthNonce(): string {
  return randomString(24);
}

export async function exchangeAuthorizationCode(
  options: ExchangeCodeOptions,
): Promise<OidcTokenSet> {
  const body = buildFormBody({
    grant_type: "authorization_code",
    client_id: options.clientId,
    code: options.code,
    code_verifier: options.codeVerifier,
    redirect_uri: options.redirectUri,
  });

  return postTokenRequest(options.tokenEndpoint, body, options.clientId, options.clientSecret);
}

export async function refreshAuthorization(options: RefreshTokenOptions): Promise<OidcTokenSet> {
  const body = buildFormBody({
    grant_type: "refresh_token",
    client_id: options.clientId,
    refresh_token: options.refreshToken,
    scope: options.scope,
  });

  return postTokenRequest(options.tokenEndpoint, body, options.clientId, options.clientSecret);
}

// ─── ID-Token verification (Phase 5) ──────────────────────────────────
// Implements RFC 7519 (JWT) + RFC 7517 (JWK) signature + claim verification
// for Bastionary-issued id_tokens. Currently supports RS256/RS384/RS512.
// HS256 is intentionally rejected (Bastionary signs with asymmetric keys
// only) so a stolen client_secret can't forge tokens.

export interface BastionaryClaims {
  iss: string;
  sub: string;
  aud: string | string[];
  exp: number;
  iat: number;
  nonce?: string;
  email?: string;
  email_verified?: boolean;
  name?: string;
  preferred_username?: string;
  tenant_id?: string;
  primary_account_id?: string;
}

export interface VerifyIdTokenOptions {
  idToken: string;
  jwksUri: string;
  issuer: string;
  audience: string;
  nonce?: string;
  clockSkewSeconds?: number; // default 60
  fetchImpl?: typeof fetch; // override for tests
}

interface JwkSet {
  keys: Array<{
    kty: string;
    kid?: string;
    use?: string;
    alg?: string;
    n?: string;
    e?: string;
    x5c?: string[];
  }>;
}

const JWKS_CACHE = new Map<string, { fetched: number; keys: JwkSet["keys"] }>();
const JWKS_TTL_MS = 10 * 60 * 1000;

async function fetchJwks(uri: string, fetchImpl: typeof fetch): Promise<JwkSet["keys"]> {
  const cached = JWKS_CACHE.get(uri);
  if (cached && Date.now() - cached.fetched < JWKS_TTL_MS) return cached.keys;

  const res = await fetchImpl(uri, { headers: { Accept: "application/json" } });
  if (!res.ok) {
    throw new Error(`JWKS fetch failed: ${res.status} ${res.statusText}`);
  }
  const set = (await res.json()) as JwkSet;
  if (!set?.keys || !Array.isArray(set.keys)) {
    throw new Error("JWKS response missing 'keys' array");
  }
  JWKS_CACHE.set(uri, { fetched: Date.now(), keys: set.keys });
  return set.keys;
}

function base64UrlDecodeToBuffer(input: string): Uint8Array {
  const pad = "=".repeat((4 - (input.length % 4)) % 4);
  const b64 = (input + pad).replace(/-/g, "+").replace(/_/g, "/");
  const binary = atob(b64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
  return bytes;
}

function decodeJwtSegments(token: string): {
  header: Record<string, unknown>;
  payload: BastionaryClaims;
  signingInput: Uint8Array;
  signature: Uint8Array;
} {
  const parts = token.split(".");
  if (parts.length !== 3) throw new Error("malformed JWT: expected 3 segments");
  const headerB64 = parts[0]!;
  const payloadB64 = parts[1]!;
  const sigB64 = parts[2]!;

  const decoder = new TextDecoder();
  const header = JSON.parse(decoder.decode(base64UrlDecodeToBuffer(headerB64))) as Record<
    string,
    unknown
  >;
  const payload = JSON.parse(
    decoder.decode(base64UrlDecodeToBuffer(payloadB64)),
  ) as BastionaryClaims;

  const encoder = new TextEncoder();
  const signingInput = encoder.encode(`${headerB64}.${payloadB64}`);
  const signature = base64UrlDecodeToBuffer(sigB64);

  return { header, payload, signingInput, signature };
}

function algToHash(alg: string): string {
  switch (alg) {
    case "RS256":
      return "SHA-256";
    case "RS384":
      return "SHA-384";
    case "RS512":
      return "SHA-512";
    default:
      throw new Error(`unsupported alg '${alg}' (only RS256/RS384/RS512 accepted)`);
  }
}

async function importRsaPublicKey(jwk: JwkSet["keys"][number], hash: string): Promise<CryptoKey> {
  const cryptoObj = ensureCrypto();
  return cryptoObj.subtle.importKey(
    "jwk",
    { kty: jwk.kty, n: jwk.n, e: jwk.e, alg: jwk.alg, use: jwk.use, ext: true } as JsonWebKey,
    { name: "RSASSA-PKCS1-v1_5", hash },
    false,
    ["verify"],
  );
}

export async function verifyIdToken(options: VerifyIdTokenOptions): Promise<BastionaryClaims> {
  const fetchImpl = options.fetchImpl ?? globalThis.fetch;
  if (!fetchImpl) throw new Error("verifyIdToken requires a fetch implementation");

  const { header, payload, signingInput, signature } = decodeJwtSegments(options.idToken);
  const alg = String(header.alg ?? "");
  const kid = header.kid ? String(header.kid) : undefined;
  const hash = algToHash(alg);

  // ── 1. Signature verification ────────────────────────────────────
  const keys = await fetchJwks(options.jwksUri, fetchImpl);
  const candidates = keys.filter((k) => k.kty === "RSA" && (kid ? k.kid === kid : true));
  if (candidates.length === 0) throw new Error(`no JWK matches header kid='${kid ?? "(none)"}'`);

  let verified = false;
  let lastError: unknown = null;
  for (const jwk of candidates) {
    try {
      const cryptoObj = ensureCrypto();
      const key = await importRsaPublicKey(jwk, hash);
      const ok = await cryptoObj.subtle.verify(
        "RSASSA-PKCS1-v1_5",
        key,
        signature as BufferSource,
        signingInput as BufferSource,
      );
      if (ok) {
        verified = true;
        break;
      }
    } catch (e) {
      lastError = e;
    }
  }
  if (!verified) {
    throw new Error(
      `id_token signature did not verify against any JWK${lastError ? ` (last error: ${String(lastError)})` : ""}`,
    );
  }

  // ── 2. Claim verification (RFC 7519 §4.1) ─────────────────────────
  const skew = options.clockSkewSeconds ?? 60;
  const nowSec = Math.floor(Date.now() / 1000);

  if (payload.iss !== options.issuer) {
    throw new Error(`iss mismatch: token='${payload.iss}' expected='${options.issuer}'`);
  }
  const audOk = Array.isArray(payload.aud)
    ? payload.aud.includes(options.audience)
    : payload.aud === options.audience;
  if (!audOk) {
    throw new Error(
      `aud mismatch: token aud=${JSON.stringify(payload.aud)} expected='${options.audience}'`,
    );
  }
  if (typeof payload.exp !== "number" || payload.exp + skew < nowSec) {
    throw new Error(`id_token expired (exp=${payload.exp}, now=${nowSec})`);
  }
  if (typeof payload.iat !== "number" || payload.iat - skew > nowSec) {
    throw new Error(`id_token iat in future (iat=${payload.iat}, now=${nowSec})`);
  }
  if (options.nonce !== undefined && payload.nonce !== options.nonce) {
    throw new Error(
      `nonce mismatch (expected='${options.nonce}' got='${payload.nonce ?? "(none)"}')`,
    );
  }

  return payload;
}

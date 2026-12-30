// apps/web/src/lib/auth/session.ts
//
// OIDC SSO session scaffolding. Consumes the typed `BastionaryClaims`
// emitted by `verifyIdToken()` in `@bastionarymail/core` and produces
// a compact, HMAC-integrity-protected session cookie that the Next
// middleware + API routes can validate without round-tripping back to
// the OIDC issuer.
//
// HMAC integrity uses Web Crypto (HMAC-SHA-256). The cookie format is
// `<base64url(json)>.<base64url(hmac)>` — JSON-payload-then-MAC, not
// JWT, because we don't need the alg-negotiation surface and the
// payload is already coming out of a verified id_token.
//
// Created 2026-05-03 to back the [BUILT] claim in FEATURES.md.

import type { BastionaryClaims } from "@bastionarymail/core";

export interface Session {
  /** OIDC `sub` — stable user id within the Bastionary issuer. */
  sub: string;
  /** Verified primary email (may be undefined for service identities). */
  email?: string;
  /** Bastionary tenant id (multi-tenant Stalwart routing key). */
  tenantId?: string;
  /** Unix-seconds expiration — typically id_token.exp. */
  expiresAt: number;
}

/** Construct a typed Session from the verified id_token claims. */
export function createSessionFromIdToken(claims: BastionaryClaims): Session {
  if (!claims.sub) throw new Error("createSessionFromIdToken: claims.sub is required");
  if (typeof claims.exp !== "number")
    throw new Error("createSessionFromIdToken: claims.exp must be a number");
  return {
    sub: claims.sub,
    email: claims.email,
    tenantId: claims.tenant_id,
    expiresAt: claims.exp,
  };
}

/** Returns true if the session is at or past its `expiresAt` boundary. */
export function isSessionExpired(
  s: Session,
  nowSec: number = Math.floor(Date.now() / 1000),
): boolean {
  return nowSec >= s.expiresAt;
}

// ── HMAC integrity helpers ────────────────────────────────────────────

function ensureSubtle(): SubtleCrypto {
  if (!globalThis.crypto?.subtle) {
    throw new Error("session cookie helpers require Web Crypto subtle API");
  }
  return globalThis.crypto.subtle;
}

function base64UrlEncodeBytes(bytes: Uint8Array): string {
  let binary = "";
  for (const b of bytes) binary += String.fromCharCode(b);
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/g, "");
}

function base64UrlDecodeToBytes(input: string): Uint8Array {
  const pad = "=".repeat((4 - (input.length % 4)) % 4);
  const b64 = (input + pad).replace(/-/g, "+").replace(/_/g, "/");
  const bin = atob(b64);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

async function importHmacKey(secret: string): Promise<CryptoKey> {
  const enc = new TextEncoder().encode(secret);
  return ensureSubtle().importKey(
    "raw",
    enc as BufferSource,
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign", "verify"],
  );
}

async function hmacSign(secret: string, data: Uint8Array): Promise<Uint8Array> {
  const key = await importHmacKey(secret);
  const sig = await ensureSubtle().sign("HMAC", key, data as BufferSource);
  return new Uint8Array(sig);
}

async function hmacVerify(secret: string, data: Uint8Array, sig: Uint8Array): Promise<boolean> {
  const key = await importHmacKey(secret);
  return ensureSubtle().verify("HMAC", key, sig as BufferSource, data as BufferSource);
}

/**
 * Serialize a session into a cookie-safe string with HMAC integrity.
 * Format: `<base64url(JSON(session))>.<base64url(HMAC-SHA256)>`.
 */
export async function serializeSessionCookie(session: Session, secret: string): Promise<string> {
  if (!secret) throw new Error("serializeSessionCookie requires a non-empty secret");
  const json = JSON.stringify(session);
  const payload = new TextEncoder().encode(json);
  const payloadB64 = base64UrlEncodeBytes(payload);
  const sig = await hmacSign(secret, new TextEncoder().encode(payloadB64));
  return `${payloadB64}.${base64UrlEncodeBytes(sig)}`;
}

/**
 * Parse and verify a cookie produced by `serializeSessionCookie`.
 * Returns the typed Session on success, or `null` on tamper / malformed input.
 */
export async function parseSessionCookie(text: string, secret: string): Promise<Session | null> {
  if (!text || !secret) return null;
  const dot = text.indexOf(".");
  if (dot === -1) return null;

  const payloadB64 = text.slice(0, dot);
  const sigB64 = text.slice(dot + 1);
  if (!payloadB64 || !sigB64) return null;

  let sigBytes: Uint8Array;
  try {
    sigBytes = base64UrlDecodeToBytes(sigB64);
  } catch {
    return null;
  }

  const ok = await hmacVerify(secret, new TextEncoder().encode(payloadB64), sigBytes);
  if (!ok) return null;

  let parsed: unknown;
  try {
    const payloadBytes = base64UrlDecodeToBytes(payloadB64);
    parsed = JSON.parse(new TextDecoder().decode(payloadBytes));
  } catch {
    return null;
  }

  if (!parsed || typeof parsed !== "object") return null;
  const obj = parsed as Record<string, unknown>;
  if (typeof obj.sub !== "string" || typeof obj.expiresAt !== "number") return null;

  return {
    sub: obj.sub,
    email: typeof obj.email === "string" ? obj.email : undefined,
    tenantId: typeof obj.tenantId === "string" ? obj.tenantId : undefined,
    expiresAt: obj.expiresAt,
  };
}

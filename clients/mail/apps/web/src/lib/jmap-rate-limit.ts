/**
 * JMAP Per-Method Rate Limiting
 *
 * Enforces per-JMAP-method limits to prevent abuse:
 * - Email/query: prevents mailbox enumeration DoS
 * - Email/get: prevents bulk message download
 * - Email/set: prevents bulk delete/move spam
 * - Blob/upload: prevents storage exhaustion
 * - Blob/download: prevents bulk attachment download
 *
 * Limits are per-user, enforced at the web-level JMAP proxy.
 * Bastionary Mail also enforces server-side limits; this is a defense-in-depth layer.
 */

import { checkRateLimit } from "./rate-limit";

/**
 * JMAP method rate-limit configuration.
 * Tuned for typical user behavior; adjust based on production monitoring.
 */
const JMAP_METHOD_LIMITS = {
  // Email/query: enumerate mailbox. Limit prevents scanning large folders rapidly.
  "Email/query": {
    limit: 100, // queries per minute per user
    windowMs: 60 * 1000, // 1 minute
  },

  // Email/get: fetch messages. Limit prevents downloading entire mailbox at once.
  "Email/get": {
    limit: 500, // messages per minute per user
    windowMs: 60 * 1000, // 1 minute
  },

  // Email/set: create/update/delete. Limit prevents bulk mutations.
  "Email/set": {
    limit: 200, // operations per minute per user
    windowMs: 60 * 1000, // 1 minute
  },

  // Blob/upload: upload attachments. Limit prevents storage exhaustion.
  "Blob/upload": {
    limit: 50, // uploads per hour per user
    windowMs: 60 * 60 * 1000, // 1 hour
  },

  // Blob/download: download attachments. Limit prevents bulk download.
  "Blob/download": {
    limit: 500, // downloads per minute per user
    windowMs: 60 * 1000, // 1 minute
  },

  // Mailbox/get: list mailboxes. Should be infrequent.
  "Mailbox/get": {
    limit: 100, // calls per minute per user
    windowMs: 60 * 1000, // 1 minute
  },

  // Identity/get: list sender identities. Should be infrequent.
  "Identity/get": {
    limit: 100, // calls per minute per user
    windowMs: 60 * 1000, // 1 minute
  },

  // EmailSubmission/set: send emails. Limit prevents spam.
  "EmailSubmission/set": {
    limit: 50, // sends per hour per user
    windowMs: 60 * 60 * 1000, // 1 hour
  },

  // Core/echo: ping. No real limit needed, but track for abuse detection.
  "Core/echo": {
    limit: 1000, // calls per minute per user
    windowMs: 60 * 1000, // 1 minute
  },
} as const;

export type JmapMethod = keyof typeof JMAP_METHOD_LIMITS;

/** Shared limit for every method that has no entry above. */
export const DEFAULT_JMAP_METHOD_LIMIT = { limit: 300, windowMs: 60 * 1000 } as const;

/** Most method calls one JMAP request may carry. RFC 8620 lets the server set
 *  maxCallsInRequest; the server's default is far above what the app sends. */
export const MAX_JMAP_CALLS_PER_REQUEST = 64;

// Own keys only: "constructor" or "__proto__" must not match the prototype.
function isKnownMethod(method: string): method is JmapMethod {
  return Object.hasOwn(JMAP_METHOD_LIMITS, method);
}

/** Method names of a JMAP request body, or null when it is not a readable
 *  JMAP request ({"using": [...], "methodCalls": [["name", {...}, "id"], ...]}). */
export function extractJmapMethods(body: string): string[] | null {
  let parsed: unknown;
  try {
    parsed = JSON.parse(body);
  } catch {
    return null;
  }
  const calls = Array.isArray(parsed)
    ? parsed
    : parsed && typeof parsed === "object"
      ? (parsed as { methodCalls?: unknown }).methodCalls
      : undefined;
  if (!Array.isArray(calls)) return null;
  const methods: string[] = [];
  for (const call of calls) {
    if (!Array.isArray(call) || typeof call[0] !== "string") return null;
    methods.push(call[0]);
  }
  return methods;
}

/**
 * Check if a JMAP method is rate-limited.
 *
 * @param method - JMAP method name (e.g., "Email/query")
 * @param userId - User ID for rate-limit keying
 * @returns { limited, retryAfter } - if limited is true, retryAfter is seconds to wait
 */
export function enforceJmapMethodLimit(
  method: JmapMethod | string,
  userId: string,
): { limited: boolean; retryAfter?: number } {
  // Methods without their own limit share one bucket, so a method name we do
  // not list (or an invented one) cannot be used to skip limiting.
  const known = isKnownMethod(method);
  const config = known ? JMAP_METHOD_LIMITS[method] : DEFAULT_JMAP_METHOD_LIMIT;
  const key = known ? `jmap:${method}:${userId}` : `jmap:*:${userId}`;

  return checkRateLimit(key, config);
}

/**
 * Get the configured limit for a JMAP method.
 *
 * @param method - JMAP method name
 * @returns { limit, windowMs } or undefined if not configured
 */
export function getJmapMethodLimitConfig(method: string | JmapMethod) {
  return isKnownMethod(method) ? JMAP_METHOD_LIMITS[method] : DEFAULT_JMAP_METHOD_LIMIT;
}

/**
 * Human-readable rate-limit error message.
 *
 * @param method - JMAP method name
 * @param retryAfterSeconds - Seconds to wait before retrying
 */
export function formatJmapRateLimitError(method: string, retryAfterSeconds: number): string {
  const config = getJmapMethodLimitConfig(method);
  if (!config) {
    return `${method}: Rate limit exceeded`;
  }

  const windowMinutes = Math.floor(config.windowMs / (60 * 1000));
  const windowLabel = windowMinutes === 1 ? "minute" : `${windowMinutes} minutes`;

  return `${method}: Rate limit (${config.limit} per ${windowLabel}). Retry in ${retryAfterSeconds}s`;
}

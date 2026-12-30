import type { NextRequest } from "next/server";
import { logger } from "./logger";

type RateLimitOptions = {
  limit?: number;
  windowMs?: number;
};

type RateLimitResult = {
  limited: boolean;
  retryAfter?: number;
};

const DEFAULT_LIMIT = 20;
const DEFAULT_WINDOW_MS = 60_000;

const MAX_KEYS = 10_000;
const rateLimitStore = new Map<string, number[]>();

// Keeps the store bounded: drops the least recently used keys once full.
function remember(key: string, timestamps: number[]): void {
  rateLimitStore.delete(key);
  rateLimitStore.set(key, timestamps);
  while (rateLimitStore.size > MAX_KEYS) {
    const oldest = rateLimitStore.keys().next().value;
    if (oldest === undefined) break;
    rateLimitStore.delete(oldest);
  }
}

export function checkRateLimit(key: string, options: RateLimitOptions = {}): RateLimitResult {
  const limit = options.limit ?? DEFAULT_LIMIT;
  const windowMs = options.windowMs ?? DEFAULT_WINDOW_MS;
  const now = Date.now();
  const windowStart = now - windowMs;

  const timestamps = rateLimitStore.get(key) ?? [];
  const prunedTimestamps = timestamps.filter((timestamp) => timestamp > windowStart);

  if (prunedTimestamps.length >= limit) {
    const oldestTimestamp = prunedTimestamps[0];
    const retryAfterMs = oldestTimestamp + windowMs - now;
    remember(key, prunedTimestamps);
    logger.warn("rate_limit_rejected", { reason: "threshold_exceeded" });

    return {
      limited: true,
      retryAfter: Math.max(1, Math.ceil(retryAfterMs / 1000)),
    };
  }

  prunedTimestamps.push(now);
  remember(key, prunedTimestamps);

  return { limited: false };
}

export function ipFromRequest(request: NextRequest): string {
  const forwardedFor = request.headers.get("x-forwarded-for");

  // The last entry is the one your own reverse proxy added; earlier entries
  // come from the client and can be forged.
  if (forwardedFor) {
    const ip = forwardedFor
      .split(",")
      .map((value) => value.trim())
      .filter((value) => value.length > 0)
      .at(-1);

    if (ip) {
      return ip;
    }
  }

  return "unknown";
}

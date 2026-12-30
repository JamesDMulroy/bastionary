// maxKeys bounds memory: past it, full (idle) buckets are dropped, then the
// oldest. A dropped key starts again with a full bucket.
export function createRateLimiter({ capacity, refillPerSecond, now = () => Date.now(), maxKeys = 100_000 } = {}) {
  if (!(capacity >= 1)) throw new RangeError("capacity must be >= 1");
  if (!(refillPerSecond > 0)) throw new RangeError("refillPerSecond must be > 0");

  const buckets = new Map();

  function refilled(bucket, t) {
    const elapsed = Math.max(0, t - bucket.last);
    return Math.min(capacity, bucket.tokens + (elapsed * refillPerSecond) / 1000);
  }

  function prune(t) {
    for (const [key, bucket] of buckets) {
      if (refilled(bucket, t) >= capacity) buckets.delete(key);
    }
    for (const key of buckets.keys()) {
      if (buckets.size < maxKeys) break;
      buckets.delete(key);
    }
  }

  function take(key, cost = 1) {
    const t = now();
    if (!buckets.has(key) && buckets.size >= maxKeys) prune(t);
    const bucket = buckets.get(key) ?? { tokens: capacity, last: t };
    const tokens = refilled(bucket, t);
    if (cost > tokens) {
      buckets.delete(key);
      buckets.set(key, { tokens, last: t });
      const retryAfterMs =
        cost > capacity ? Infinity : Math.ceil(((cost - tokens) * 1000) / refillPerSecond);
      return { ok: false, retryAfterMs };
    }
    const remaining = tokens - cost;
    buckets.delete(key);
    buckets.set(key, { tokens: remaining, last: t });
    return { ok: true, remaining };
  }

  function peek(key) {
    const bucket = buckets.get(key);
    if (!bucket) return { remaining: capacity };
    return { remaining: refilled(bucket, now()) };
  }

  function size() {
    const t = now();
    for (const [key, bucket] of buckets) {
      if (refilled(bucket, t) >= capacity) buckets.delete(key);
    }
    return buckets.size;
  }

  return { take, peek, size };
}

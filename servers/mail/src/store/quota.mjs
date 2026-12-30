function assertNonNegative(name, value) {
  if (typeof value !== "number" || Number.isNaN(value) || value < 0) {
    throw new RangeError(`${name} must be a non-negative number`);
  }
}

export function checkQuota({ usedBytes, limitBytes, incomingBytes = 0 }) {
  assertNonNegative("usedBytes", usedBytes);
  assertNonNegative("incomingBytes", incomingBytes);
  if (limitBytes !== null && limitBytes !== undefined) {
    assertNonNegative("limitBytes", limitBytes);
  }

  if (!limitBytes) {
    return { ok: true, remainingBytes: Infinity, percentUsed: 0, level: "ok" };
  }

  const percentUsed = (usedBytes / limitBytes) * 100;
  let level = "ok";
  if (percentUsed >= 100) level = "full";
  else if (percentUsed >= 80) level = "warn";

  return {
    ok: usedBytes + incomingBytes <= limitBytes,
    remainingBytes: Math.max(0, limitBytes - usedBytes),
    percentUsed,
    level,
  };
}

const UNITS = ["B", "KB", "MB", "GB", "TB", "PB"];

export function formatBytes(n) {
  assertNonNegative("n", n);
  if (n === 0) return "0 B";
  let value = n;
  let unit = 0;
  while (value >= 1024 && unit < UNITS.length - 1) {
    value /= 1024;
    unit += 1;
  }
  if (unit === 0) return `${value} B`;
  return `${value.toFixed(1)} ${UNITS[unit]}`;
}

// Measuring an account means summing every stored message and blob, which is too
// slow to repeat for each recipient or upload. accountUsageOf caches the measure
// per store and account for ttlMs; noteUsage adds bytes just written so the cache
// stays close between measures. The quota is therefore exact to within what one
// account writes in ttlMs, which is the intended trade.
const usageCache = new WeakMap();

export function accountUsageOf(store, accountId, { ttlMs = 30_000, now = Date.now() } = {}) {
  let perStore = usageCache.get(store);
  if (!perStore) usageCache.set(store, (perStore = new Map()));
  const hit = perStore.get(accountId);
  if (hit && now - hit.at < ttlMs) return hit.bytes;
  const bytes = typeof store.accountUsage === "function" ? store.accountUsage(accountId) : 0;
  perStore.delete(accountId);
  perStore.set(accountId, { bytes, at: now });
  if (perStore.size > 10_000) perStore.delete(perStore.keys().next().value);
  return bytes;
}

export function noteUsage(store, accountId, bytes) {
  const hit = usageCache.get(store)?.get(accountId);
  if (hit) hit.bytes += Math.max(0, bytes);
}

// Would incomingBytes take the account past limitBytes? 0 or null = no limit.
export function wouldExceedQuota(store, accountId, limitBytes, incomingBytes) {
  if (!limitBytes || typeof store.accountUsage !== "function") return false;
  return !checkQuota({ usedBytes: accountUsageOf(store, accountId), limitBytes, incomingBytes }).ok;
}

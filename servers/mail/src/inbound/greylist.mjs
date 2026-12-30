const IPV4 = /^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/;

function maskIp(ip) {
  const text = String(ip);
  const m = IPV4.exec(text);
  return m ? `${m[1]}.${m[2]}.${m[3]}.0/24` : text;
}

export function createGreylist({
  delayMs = 300000,
  expireMs = 86400000 * 36,
  now = () => Date.now(),
  // Bounds memory. Past it, expired entries go first, then the oldest.
  maxEntries = 100_000,
} = {}) {
  const entries = new Map();

  function makeRoom(t) {
    for (const [key, entry] of entries) {
      if (t - (entry.accepted ? entry.lastAccept : entry.firstSeen) > expireMs) entries.delete(key);
    }
    for (const key of entries.keys()) {
      if (entries.size < maxEntries) break;
      entries.delete(key);
    }
  }

  function check(ip, sender, recipient) {
    const from = String(sender ?? "").toLowerCase();
    if (from === "") return { action: "accept" };

    const key = `${maskIp(ip)}|${from}|${String(recipient ?? "").toLowerCase()}`;
    const t = now();
    let entry = entries.get(key);

    if (entry && t - (entry.accepted ? entry.lastAccept : entry.firstSeen) > expireMs) {
      entries.delete(key);
      entry = undefined;
    }

    if (!entry) {
      if (entries.size >= maxEntries) makeRoom(t);
      entries.set(key, { firstSeen: t, accepted: false, lastAccept: 0 });
      return { action: "defer", retryAfterMs: delayMs };
    }

    if (entry.accepted) {
      entry.lastAccept = t;
      return { action: "accept" };
    }

    const elapsed = t - entry.firstSeen;
    if (elapsed < delayMs) {
      return { action: "defer", retryAfterMs: delayMs - elapsed };
    }
    entry.accepted = true;
    entry.lastAccept = t;
    return { action: "accept" };
  }

  return { check, size: () => entries.size };
}

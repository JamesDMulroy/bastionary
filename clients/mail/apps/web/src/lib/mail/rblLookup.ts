/**
 * RBL / DNSBL helpers — RFC 5782.
 *
 * DNS resolution itself is out of scope (server-side). These helpers
 * shape the query hostname and parse the 127.0.0.X reply codes returned
 * by major public DNSBLs (Spamhaus, SpamCop, Barracuda, SORBS).
 */

type ISO = string;

export type RblResult = {
  listed: boolean;
  listName: string;
  reason?: string;
  lastChecked: ISO;
};

/**
 * Build a DNSBL query hostname per RFC 5782 §2.1:
 *   reverse the IPv4 octets, dot-join, append the DNSBL zone.
 *
 * "1.2.3.4" + "zen.spamhaus.org" → "4.3.2.1.zen.spamhaus.org"
 *
 * Throws on malformed IPv4. IPv6 (RFC 5782 §2.4 nibble form) supported.
 */
export function buildRblQueryHostname(
  ipAddress: string,
  dnsbl: "zen.spamhaus.org" | "bl.spamcop.net" | "b.barracudacentral.org" | string,
): string {
  const ip = ipAddress.trim();
  if (!ip) throw new Error("buildRblQueryHostname: empty IP");
  const zone = dnsbl.trim().replace(/^\.+|\.+$/g, "");
  if (!zone) throw new Error("buildRblQueryHostname: empty zone");

  // IPv6 — expand to nibble-reverse form per RFC 5782 §2.4
  if (ip.includes(":")) {
    const expanded = expandIpv6(ip);
    const nibbles = expanded.replace(/:/g, "").split("").reverse().join(".");
    return `${nibbles}.${zone}`;
  }

  // IPv4
  const parts = ip.split(".");
  if (parts.length !== 4) throw new Error(`buildRblQueryHostname: invalid IPv4 "${ip}"`);
  for (const p of parts) {
    if (!/^\d{1,3}$/.test(p)) throw new Error(`buildRblQueryHostname: invalid IPv4 octet "${p}"`);
    const n = Number(p);
    if (n < 0 || n > 255) throw new Error(`buildRblQueryHostname: octet out of range "${p}"`);
  }
  return `${parts[3]}.${parts[2]}.${parts[1]}.${parts[0]}.${zone}`;
}

function expandIpv6(ip: string): string {
  // Handle :: shorthand
  let head = ip;
  let tail = "";
  if (ip.includes("::")) {
    const [h, t] = ip.split("::");
    head = h || "";
    tail = t || "";
  }
  const headParts = head ? head.split(":") : [];
  const tailParts = tail ? tail.split(":") : [];
  const missing = 8 - headParts.length - tailParts.length;
  const middle = missing > 0 ? new Array(missing).fill("0") : [];
  const all = [...headParts, ...middle, ...tailParts].map((g) => g.padStart(4, "0"));
  if (all.length !== 8) throw new Error(`expandIpv6: invalid IPv6 "${ip}"`);
  return all.join(":").toLowerCase();
}

/**
 * Parse a 127.0.0.X DNSBL reply code into a listing decision + human reason.
 *
 * Spamhaus ZEN code map (RFC 5782 §2.3 conformant):
 *   127.0.0.2  SBL — direct UBE source
 *   127.0.0.3  SBL CSS — snowshoe
 *   127.0.0.4  XBL — CBL exploits
 *   127.0.0.9  SBL DROP/EDROP
 *   127.0.0.10 PBL ISP maintained
 *   127.0.0.11 PBL Spamhaus maintained
 * Generic NXDOMAIN / "0.0.0.0" / empty → not listed.
 */
export function parseRblResponse(answer: string): { listed: boolean; reason?: string } {
  const a = (answer || "").trim();
  if (!a) return { listed: false };
  if (a === "NXDOMAIN" || a === "0.0.0.0") return { listed: false };

  // Must look like 127.0.0.X to be a valid DNSBL listing
  const m = a.match(/^127\.0\.0\.(\d{1,3})$/);
  if (!m) {
    // Some DNSBLs return 127.x.y.z (non-standard) — treat any 127/8 as listed
    if (/^127\.\d{1,3}\.\d{1,3}\.\d{1,3}$/.test(a)) {
      return { listed: true, reason: `Listed (non-standard reply ${a})` };
    }
    return { listed: false };
  }
  const code = Number(m[1]);
  switch (code) {
    case 2:
      return { listed: true, reason: "Spamhaus SBL — direct UBE source" };
    case 3:
      return { listed: true, reason: "Spamhaus SBL CSS — snowshoe spam" };
    case 4:
      return { listed: true, reason: "Spamhaus XBL — exploited host (CBL)" };
    case 5:
      return { listed: true, reason: "Spamhaus XBL — exploited host" };
    case 6:
      return { listed: true, reason: "Spamhaus XBL — exploited host" };
    case 7:
      return { listed: true, reason: "Spamhaus XBL — exploited host" };
    case 9:
      return { listed: true, reason: "Spamhaus SBL DROP/EDROP — hijacked netblock" };
    case 10:
      return { listed: true, reason: "Spamhaus PBL — ISP-maintained policy block" };
    case 11:
      return { listed: true, reason: "Spamhaus PBL — Spamhaus-maintained policy block" };
    default:
      return { listed: true, reason: `Listed with code 127.0.0.${code}` };
  }
}

/**
 * A baseline list of widely-deployed public DNSBL zones. Order: most
 * authoritative first.
 */
export function commonDnsbls(): string[] {
  return [
    "zen.spamhaus.org",
    "bl.spamcop.net",
    "b.barracudacentral.org",
    "dnsbl.sorbs.net",
    "spam.dnsbl.sorbs.net",
    "psbl.surriel.com",
    "ubl.unsubscore.com",
    "cbl.abuseat.org",
    "dnsbl-1.uceprotect.net",
    "all.s5h.net",
    "bl.mailspike.net",
    "truncate.gbudb.net",
  ];
}

/**
 * Aggregate multiple lookup results into a single verdict bundle.
 */
export function aggregateRblResults(results: RblResult[]): {
  listedCount: number;
  primarySources: string[];
  combinedReason: string;
} {
  const listed = results.filter((r) => r.listed);
  const primarySources = listed.map((r) => r.listName);

  const seen = new Set<string>();
  const reasonBits: string[] = [];
  for (const r of listed) {
    const piece = r.reason ? `${r.listName}: ${r.reason}` : r.listName;
    if (!seen.has(piece)) {
      seen.add(piece);
      reasonBits.push(piece);
    }
  }

  return {
    listedCount: listed.length,
    primarySources,
    combinedReason: reasonBits.join("; "),
  };
}

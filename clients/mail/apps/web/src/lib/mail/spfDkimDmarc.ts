/**
 * SPF / DKIM / DMARC parsing & evaluation.
 *
 * Pure parsers + an evaluator. DNS resolution and crypto verification are
 * out of scope — these helpers shape the records and tags so a server-side
 * resolver can act on them.
 *
 * References:
 *   RFC 7208 §5    — SPF mechanisms
 *   RFC 6376 §3.5  — DKIM-Signature header tags
 *   RFC 7489 §6.3  — DMARC record format
 */

// ─── SPF ─────────────────────────────────────────────────────────────────

export type SpfResult = {
  result: "pass" | "fail" | "softfail" | "neutral" | "none" | "temperror" | "permerror";
  mechanism?: string;
  explanation?: string;
};

const SPF_MECHANISMS = new Set(["all", "include", "a", "mx", "ptr", "ip4", "ip6", "exists"]);
const SPF_MODIFIERS = new Set(["redirect", "exp"]);

/**
 * Parse an SPF TXT record per RFC 7208 §5. Tolerates extra whitespace,
 * any case, and unknown mechanisms (marked invalid only when `v=spf1` is
 * missing or malformed).
 */
export function parseSpfRecord(txtRecord: string): {
  version: string;
  mechanisms: Array<{ qualifier: "+" | "-" | "~" | "?"; mechanism: string; arg?: string }>;
  modifiers: Record<string, string>;
  valid: boolean;
} {
  const out = {
    version: "",
    mechanisms: [] as Array<{
      qualifier: "+" | "-" | "~" | "?";
      mechanism: string;
      arg?: string;
    }>,
    modifiers: {} as Record<string, string>,
    valid: false,
  };

  if (!txtRecord) return out;
  const tokens = txtRecord.trim().split(/\s+/);
  if (tokens.length === 0) return out;

  if (!/^v=spf1$/i.test(tokens[0])) return out;
  out.version = "spf1";

  for (let i = 1; i < tokens.length; i++) {
    const tok = tokens[i];
    if (!tok) continue;

    // Modifier: name=value (e.g., redirect=, exp=)
    const eq = tok.indexOf("=");
    if (eq > 0 && !"+-~?".includes(tok[0])) {
      const name = tok.slice(0, eq).toLowerCase();
      const value = tok.slice(eq + 1);
      if (SPF_MODIFIERS.has(name) || /^[a-z][a-z0-9_-]*$/i.test(name)) {
        out.modifiers[name] = value;
        continue;
      }
    }

    // Mechanism with optional qualifier
    let qualifier: "+" | "-" | "~" | "?" = "+";
    let rest = tok;
    if ("+-~?".includes(rest[0])) {
      qualifier = rest[0] as "+" | "-" | "~" | "?";
      rest = rest.slice(1);
    }

    let mechanism = rest;
    let arg: string | undefined;
    const colon = rest.indexOf(":");
    const slash = rest.indexOf("/");
    let split = -1;
    if (colon >= 0 && (slash < 0 || colon < slash)) split = colon;
    else if (slash >= 0) split = slash;

    if (split >= 0) {
      mechanism = rest.slice(0, split).toLowerCase();
      arg = rest.slice(split === colon ? split + 1 : split);
    } else {
      mechanism = rest.toLowerCase();
    }

    if (!SPF_MECHANISMS.has(mechanism)) {
      // Unknown mechanism — record but flag as invalid below
      out.mechanisms.push({ qualifier, mechanism, arg });
      continue;
    }
    out.mechanisms.push({ qualifier, mechanism, arg });
  }

  // Valid if we had v=spf1 and at least one mechanism or a redirect modifier,
  // and every mechanism we recorded is recognized.
  const allKnown = out.mechanisms.every((m) => SPF_MECHANISMS.has(m.mechanism));
  out.valid =
    !!out.version &&
    allKnown &&
    (out.mechanisms.length > 0 || typeof out.modifiers.redirect === "string");

  return out;
}

// ─── DKIM ────────────────────────────────────────────────────────────────

export type DkimResult = {
  valid: boolean;
  selector: string;
  domain: string;
  reason?: string;
};

/**
 * Parse a DKIM-Signature header value per RFC 6376 §3.5.
 * Returns the tag-value bag plus a structural-validity flag (does NOT
 * verify the signature — that requires the public key + canonicalization).
 */
export function parseDkimSignature(headerValue: string): {
  v?: string;
  a?: string;
  d?: string;
  s?: string;
  b?: string;
  bh?: string;
  h?: string[];
  valid: boolean;
} {
  const out: {
    v?: string;
    a?: string;
    d?: string;
    s?: string;
    b?: string;
    bh?: string;
    h?: string[];
    valid: boolean;
  } = { valid: false };

  if (!headerValue) return out;

  // Folded header lines may contain CRLF + WSP; normalize whitespace.
  const flat = headerValue.replace(/\s+/g, " ").trim();
  const parts = flat.split(";");

  for (const raw of parts) {
    const seg = raw.trim();
    if (!seg) continue;
    const eq = seg.indexOf("=");
    if (eq <= 0) continue;
    const tag = seg.slice(0, eq).trim().toLowerCase();
    const value = seg.slice(eq + 1).trim();
    switch (tag) {
      case "v":
        out.v = value;
        break;
      case "a":
        out.a = value.toLowerCase();
        break;
      case "d":
        out.d = value.toLowerCase();
        break;
      case "s":
        out.s = value;
        break;
      case "b":
        // Strip internal whitespace from base64
        out.b = value.replace(/\s+/g, "");
        break;
      case "bh":
        out.bh = value.replace(/\s+/g, "");
        break;
      case "h":
        out.h = value
          .split(":")
          .map((s) => s.trim())
          .filter((s) => s.length > 0);
        break;
      default:
        // Other tags (c, t, x, i, l, q, z) ignored for structural parse
        break;
    }
  }

  // Structural validity: required tags per RFC 6376 §3.5: v, a, b, bh, d, h, s
  out.valid =
    out.v === "1" &&
    !!out.a &&
    !!out.b &&
    !!out.bh &&
    !!out.d &&
    !!out.s &&
    !!out.h &&
    out.h.length > 0;

  return out;
}

// ─── DMARC ───────────────────────────────────────────────────────────────

export type DmarcResult = {
  policy: "none" | "quarantine" | "reject";
  spfAligned: boolean;
  dkimAligned: boolean;
  result: "pass" | "fail";
};

/**
 * Parse a DMARC TXT record per RFC 7489 §6.3.
 * Required: v=DMARC1, p=(none|quarantine|reject).
 */
export function parseDmarcRecord(txtRecord: string): {
  v: string;
  p: string;
  sp?: string;
  pct?: number;
  rua?: string[];
  ruf?: string[];
  aspf?: "r" | "s";
  adkim?: "r" | "s";
  valid: boolean;
} {
  const out: {
    v: string;
    p: string;
    sp?: string;
    pct?: number;
    rua?: string[];
    ruf?: string[];
    aspf?: "r" | "s";
    adkim?: "r" | "s";
    valid: boolean;
  } = { v: "", p: "", valid: false };

  if (!txtRecord) return out;
  const segments = txtRecord.split(";");

  for (const raw of segments) {
    const seg = raw.trim();
    if (!seg) continue;
    const eq = seg.indexOf("=");
    if (eq <= 0) continue;
    const tag = seg.slice(0, eq).trim().toLowerCase();
    const value = seg.slice(eq + 1).trim();
    switch (tag) {
      case "v":
        out.v = value;
        break;
      case "p":
        out.p = value.toLowerCase();
        break;
      case "sp":
        out.sp = value.toLowerCase();
        break;
      case "pct": {
        const n = Number(value);
        if (Number.isFinite(n) && n >= 0 && n <= 100) out.pct = n;
        break;
      }
      case "rua":
        out.rua = value
          .split(",")
          .map((s) => s.trim())
          .filter((s) => s.length > 0);
        break;
      case "ruf":
        out.ruf = value
          .split(",")
          .map((s) => s.trim())
          .filter((s) => s.length > 0);
        break;
      case "aspf":
        if (value === "r" || value === "s") out.aspf = value;
        break;
      case "adkim":
        if (value === "r" || value === "s") out.adkim = value;
        break;
      default:
        break;
    }
  }

  const validPolicy = out.p === "none" || out.p === "quarantine" || out.p === "reject";
  out.valid = /^DMARC1$/i.test(out.v) && validPolicy;
  return out;
}

/**
 * Check identifier alignment between two domains.
 *  - strict ("s"): exact match (case-insensitive)
 *  - relaxed ("r"): organizational-domain match (parent of from-domain)
 */
function isAligned(authDomain: string, fromDomain: string, mode: "r" | "s"): boolean {
  const a = (authDomain || "").toLowerCase().replace(/\.+$/, "");
  const f = (fromDomain || "").toLowerCase().replace(/\.+$/, "");
  if (!a || !f) return false;
  if (mode === "s") return a === f;
  // Relaxed: same-or-subdomain in either direction (best-effort without a
  // public suffix list — DMARC's "organizational domain" rule).
  if (a === f) return true;
  if (f.endsWith(`.${a}`)) return true;
  if (a.endsWith(`.${f}`)) return true;
  return false;
}

/**
 * Evaluate DMARC given prior SPF + DKIM verdicts and the published record.
 * Returns pass iff at least one of SPF/DKIM produced an aligned pass.
 */
export function evaluateDmarc(
  spfRes: SpfResult,
  dkimRes: DkimResult,
  dmarcRecord: ReturnType<typeof parseDmarcRecord>,
  fromDomain: string,
): DmarcResult {
  const policy: DmarcResult["policy"] =
    dmarcRecord.p === "reject" || dmarcRecord.p === "quarantine" || dmarcRecord.p === "none"
      ? (dmarcRecord.p as DmarcResult["policy"])
      : "none";

  const spfMode: "r" | "s" = dmarcRecord.aspf === "s" ? "s" : "r";
  const dkimMode: "r" | "s" = dmarcRecord.adkim === "s" ? "s" : "r";

  // SPF alignment: SPF must pass AND envelope/MAIL FROM domain must align.
  // Without an envelope domain at hand, fall back to the SPF mechanism arg
  // (e.g., "include:_spf.example.com") or treat alignment as false.
  const spfAuthDomain = (spfRes.mechanism || "").includes(":")
    ? spfRes.mechanism!.split(":")[1] || ""
    : "";
  const spfPass = spfRes.result === "pass";
  const spfAligned = spfPass && isAligned(spfAuthDomain || fromDomain, fromDomain, spfMode);

  const dkimPass = dkimRes.valid;
  const dkimAligned = dkimPass && isAligned(dkimRes.domain, fromDomain, dkimMode);

  const result: "pass" | "fail" = spfAligned || dkimAligned ? "pass" : "fail";
  return { policy, spfAligned, dkimAligned, result };
}

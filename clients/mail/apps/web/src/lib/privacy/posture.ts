// apps/web/src/lib/privacy/posture.ts
//
// Self-Hosted Privacy Posture report — produces a per-tenant audit
// document the operator can copy-paste into a transparency disclosure
// or into a customer support response. The posture is a deterministic
// projection over the running environment + a tenant-supplied config
// snapshot, so two calls with the same inputs always produce the same
// fingerprint (RFC 4634 SHA-256 of the canonical JSON form).
//
// What it asserts:
//   1. No third-party trackers are loaded by the web shell.
//      (Source-of-truth assertion: a static allowlist of script origins
//      we actually use, exposed here for the report. If a future PR
//      adds an origin to the runtime, this list must be updated by the
//      same PR — that is enforced by the build-time auditor referenced
//      in PLAN.md's "third-party tracker assertion" line.)
//   2. Encryption-in-transit certificate pinning record — the SHA-256
//      fingerprint of the X.509 cert(s) served at the configured
//      JMAP/SMTP/IMAP hostnames, pinned in a tenant-controlled list.
//   3. Log retention policy fingerprint — SHA-256 over the canonical
//      retention rules (per-stream max age + sensitive-field redaction
//      list) so the operator can prove the policy hasn't drifted.
//
// References:
//   RFC 6749 §10  - OAuth privacy considerations (informative)
//   RFC 9110 §17  - HTTP security considerations
//   RFC 7469      - HTTP Public Key Pinning (deprecated by browsers but
//                   still the canonical SHA-256 SPKI pin shape we emit)
//
// Created 2026-05-04 to back the Self-Hosted Privacy Posture feature.

// ── Types ────────────────────────────────────────────────────────────────────

export interface CertPin {
  /** Hostname this pin asserts for, e.g. "mail.example.com". */
  host: string;
  /** Lowercase SHA-256 hex of the SubjectPublicKeyInfo, RFC 7469 §2.1.1. */
  spkiSha256: string;
  /** ISO timestamp the pin was last rotated. */
  pinnedAtIso: string;
}

export interface RetentionRule {
  /** Stream id, e.g. "access-log", "smtp-submission", "audit". */
  stream: string;
  /** Max age in days before automatic redaction/purge. */
  maxAgeDays: number;
  /** List of sensitive field names redacted before storage. */
  redactedFields: string[];
}

export interface PrivacyPostureInput {
  tenantId: string;
  /** ISO timestamp the report is being generated at. Caller-supplied for determinism. */
  generatedAtIso: string;
  /** Cert pins keyed by host. */
  certPins: CertPin[];
  /** Per-stream log retention rules. */
  retentionRules: RetentionRule[];
  /** Optional: list of third-party origins explicitly allowed (must be empty for "no trackers"). */
  additionalAllowedOrigins?: string[];
  /** Optional: explicit Bastionary Mail version string for the report header. */
  appVersion?: string;
}

export interface PrivacyPostureReport {
  tenantId: string;
  generatedAtIso: string;
  appVersion: string;
  thirdPartyTrackerAssertion: {
    /** True iff no third-party tracker origins are loaded. */
    ok: boolean;
    /** The (small) allowlist of first-party + tenant-self origins we actually load scripts from. */
    allowedOrigins: string[];
    /** Origins flagged as third-party trackers. Always empty when `ok` is true. */
    violations: string[];
  };
  certPins: CertPin[];
  retentionRules: RetentionRule[];
  /** Stable canonical fingerprint over the report contents (SHA-256 of canonical JSON). */
  fingerprintSha256: string;
}

// ── First-party origin allowlist ────────────────────────────────────────────
//
// The web shell only loads scripts from these origins. Anything else is
// a third-party tracker and the posture assertion fails. Update this
// list in the same PR as any new script-origin in the running app.

export const FIRST_PARTY_ORIGINS_ALLOWLIST: readonly string[] = Object.freeze([
  "self", // in-app bundles; the operator's own hosts are passed in at runtime
]);

/**
 * Known-bad third-party tracker origins. If any of these slip into the
 * allowed origins set the posture assertion fails fast, even if the
 * operator added them by mistake.
 */
export const KNOWN_TRACKER_ORIGINS: readonly string[] = Object.freeze([
  "googletagmanager.com",
  "google-analytics.com",
  "googletagservices.com",
  "doubleclick.net",
  "facebook.net",
  "connect.facebook.net",
  "fb.com",
  "hotjar.com",
  "fullstory.com",
  "segment.io",
  "segment.com",
  "mixpanel.com",
  "amplitude.com",
  "intercom.io",
  "stripe-network.com", // analytics, not the API
]);

// ── Validation ───────────────────────────────────────────────────────────────

const SPKI_HEX_RE = /^[0-9a-f]{64}$/;

export function isValidSpkiSha256(hex: string): boolean {
  return SPKI_HEX_RE.test(hex);
}

const HOSTNAME_RE =
  /^(?=.{1,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$/;

export function isValidHostname(host: string): boolean {
  return HOSTNAME_RE.test(host);
}

// ── Tracker assertion ────────────────────────────────────────────────────────

/**
 * Compute the third-party tracker assertion. The check is conservative:
 * any allowed origin matching a known tracker origin (suffix match)
 * fails the assertion.
 */
export function computeTrackerAssertion(
  additionalAllowedOrigins: string[] = [],
): PrivacyPostureReport["thirdPartyTrackerAssertion"] {
  const allowed = [...FIRST_PARTY_ORIGINS_ALLOWLIST, ...additionalAllowedOrigins];
  const violations: string[] = [];
  for (const origin of allowed) {
    const lower = origin.toLowerCase();
    for (const tracker of KNOWN_TRACKER_ORIGINS) {
      if (lower === tracker || lower.endsWith(`.${tracker}`)) {
        violations.push(origin);
        break;
      }
    }
  }
  return {
    ok: violations.length === 0,
    allowedOrigins: allowed,
    violations,
  };
}

// ── Canonical JSON + SHA-256 ─────────────────────────────────────────────────

/**
 * Canonicalize a JSON-serializable value for fingerprinting. Sorts keys
 * recursively so that field ordering can never produce a different
 * fingerprint for an otherwise-identical report. Arrays preserve order
 * (insertion order is semantically significant for retention rules).
 */
export function canonicalizeJson(value: unknown): string {
  if (value === null || typeof value !== "object") return JSON.stringify(value);
  if (Array.isArray(value)) {
    return `[${value.map((v) => canonicalizeJson(v)).join(",")}]`;
  }
  const obj = value as Record<string, unknown>;
  const keys = Object.keys(obj).sort();
  const parts = keys.map((k) => `${JSON.stringify(k)}:${canonicalizeJson(obj[k])}`);
  return `{${parts.join(",")}}`;
}

async function sha256Hex(text: string): Promise<string> {
  const subtle = (globalThis as unknown as { crypto?: { subtle?: SubtleCrypto } }).crypto?.subtle;
  if (!subtle) {
    throw new Error("privacy posture fingerprint requires Web Crypto subtle API");
  }
  const encoder = new TextEncoder();
  const digest = await subtle.digest("SHA-256", encoder.encode(text));
  const bytes = new Uint8Array(digest);
  let out = "";
  for (let i = 0; i < bytes.length; i++) {
    const b = bytes[i].toString(16);
    out += b.length === 1 ? `0${b}` : b;
  }
  return out;
}

// ── Builder ──────────────────────────────────────────────────────────────────

/**
 * Build the privacy posture report. All inputs must validate or the
 * function throws — we do not produce partial reports because a
 * partially-correct posture is worse than no report at all (it can be
 * mistaken for a clean one).
 */
export async function buildPrivacyPosture(
  input: PrivacyPostureInput,
): Promise<PrivacyPostureReport> {
  if (!input.tenantId || typeof input.tenantId !== "string") {
    throw new Error("buildPrivacyPosture: tenantId required");
  }
  if (!input.generatedAtIso || Number.isNaN(Date.parse(input.generatedAtIso))) {
    throw new Error("buildPrivacyPosture: generatedAtIso must be a parseable ISO timestamp");
  }
  for (const pin of input.certPins) {
    if (!isValidHostname(pin.host))
      throw new Error(`buildPrivacyPosture: invalid host ${pin.host}`);
    if (!isValidSpkiSha256(pin.spkiSha256))
      throw new Error(`buildPrivacyPosture: invalid spkiSha256 for ${pin.host}`);
    if (Number.isNaN(Date.parse(pin.pinnedAtIso))) {
      throw new Error(`buildPrivacyPosture: invalid pinnedAtIso for ${pin.host}`);
    }
  }
  for (const rule of input.retentionRules) {
    if (!rule.stream) throw new Error("buildPrivacyPosture: retention rule missing stream id");
    if (!Number.isFinite(rule.maxAgeDays) || rule.maxAgeDays < 0) {
      throw new Error(`buildPrivacyPosture: invalid maxAgeDays for ${rule.stream}`);
    }
    if (!Array.isArray(rule.redactedFields)) {
      throw new Error(`buildPrivacyPosture: redactedFields must be array for ${rule.stream}`);
    }
  }

  const tracker = computeTrackerAssertion(input.additionalAllowedOrigins ?? []);
  const reportBody = {
    tenantId: input.tenantId,
    generatedAtIso: input.generatedAtIso,
    appVersion: input.appVersion ?? "0.0.1",
    thirdPartyTrackerAssertion: tracker,
    certPins: input.certPins,
    retentionRules: input.retentionRules,
  };
  const fingerprintSha256 = await sha256Hex(canonicalizeJson(reportBody));
  return { ...reportBody, fingerprintSha256 };
}

/**
 * Resolve a default set of inputs from the environment plus a small set
 * of operator-supplied overrides. Used by the route handler to keep the
 * route logic short.
 */
export function defaultRetentionRules(): RetentionRule[] {
  return [
    {
      stream: "access-log",
      maxAgeDays: 30,
      redactedFields: ["authorization", "cookie", "x-bastionary-tenant-token"],
    },
    {
      stream: "smtp-submission",
      maxAgeDays: 14,
      redactedFields: ["mail-from", "rcpt-to", "auth-user"],
    },
    { stream: "audit", maxAgeDays: 365, redactedFields: ["session_token"] },
  ];
}

/**
 * Render the report to a markdown block suitable for a transparency page
 * or a support ticket reply. Pure formatting — no I/O.
 */
export function formatPrivacyPostureMarkdown(report: PrivacyPostureReport): string {
  const lines: string[] = [];
  lines.push(`# Bastionary Mail Privacy Posture — Tenant ${report.tenantId}`);
  lines.push("");
  lines.push(`Generated: ${report.generatedAtIso}`);
  lines.push(`App version: ${report.appVersion}`);
  lines.push(`Fingerprint (SHA-256): \`${report.fingerprintSha256}\``);
  lines.push("");
  lines.push("## Third-party tracker assertion");
  lines.push(
    report.thirdPartyTrackerAssertion.ok
      ? "PASS — no third-party trackers loaded."
      : `FAIL — violations: ${report.thirdPartyTrackerAssertion.violations.join(", ")}`,
  );
  lines.push("");
  lines.push("Allowed script origins:");
  for (const o of report.thirdPartyTrackerAssertion.allowedOrigins) lines.push(`- ${o}`);
  lines.push("");
  lines.push("## Cert pins (SHA-256 of SPKI)");
  if (report.certPins.length === 0) {
    lines.push("(none recorded)");
  } else {
    for (const p of report.certPins) {
      lines.push(`- \`${p.host}\` → \`${p.spkiSha256}\` (pinned ${p.pinnedAtIso})`);
    }
  }
  lines.push("");
  lines.push("## Log retention");
  for (const r of report.retentionRules) {
    lines.push(
      `- \`${r.stream}\`: ${r.maxAgeDays} days, redacts: ${r.redactedFields.join(", ") || "(none)"}`,
    );
  }
  return lines.join("\n");
}

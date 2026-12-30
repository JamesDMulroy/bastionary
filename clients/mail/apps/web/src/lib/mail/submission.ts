// apps/web/src/lib/mail/submission.ts
//
// Mail Submission (port 587) helpers — RFC 6409.
//
// Covers the submission-side responsibilities a Bastionary outgoing path
// must enforce before handing a message to the SMTP submission server:
//   §6.3  Add `Message-ID` header if absent (RFC 5322 §3.6.4).
//   §6.4  Construct the SMTP envelope from From/To/Cc/Bcc, with `Bcc`
//         stripped from the message headers but kept in the RCPT TO list.
//   §6.5  Enforce / inject a `Date` header within ±2 days of submission
//         time (RFC 5322 §3.6.1).
//   §6    Cross-check envelope and header consistency before submission.
//
// Pure TS, no new deps. Created 2026-05-03.

export interface SubmissionEnvelope {
  mailFrom: string;
  rcptTo: string[];
}

/**
 * RFC 6409 §6.4 envelope construction. The envelope's MAIL FROM is the
 * authenticated submitter (we accept whatever the caller passes — the
 * submission server is the SPF/DKIM/DMARC enforcement point, not us). The
 * RCPT TO list unions To + Cc + Bcc, de-duplicated case-insensitively.
 * Bcc recipients ARE included in the envelope but the caller is expected
 * to drop the Bcc header from the on-wire message body (see
 * `enforceSubmissionEnvelopeChecks`).
 */
export function buildSubmissionEnvelope(
  from: string,
  to: string[],
  cc: string[] = [],
  bcc: string[] = [],
): SubmissionEnvelope {
  const seen = new Set<string>();
  const rcptTo: string[] = [];
  for (const addr of [...to, ...cc, ...bcc]) {
    const norm = (addr ?? "").trim();
    if (!norm) continue;
    const key = norm.toLowerCase();
    if (seen.has(key)) continue;
    seen.add(key);
    rcptTo.push(norm);
  }
  return { mailFrom: (from ?? "").trim(), rcptTo };
}

/**
 * RFC 6409 §6.5 / RFC 5322 §3.6.1: the Date header must be present and
 * within a sane window of submission time. We enforce ±2 days, matching
 * the typical MSA policy of mainstream mail providers. Returns
 * `{ ok: false, error }` on missing, unparseable, or out-of-window dates.
 */
export function validateSubmissionDate(
  headers: Record<string, string>,
  now: Date,
): { ok: boolean; error?: string } {
  const raw = lookupHeader(headers, "date");
  if (!raw) return { ok: false, error: "missing Date header" };
  const t = Date.parse(raw);
  if (!Number.isFinite(t)) return { ok: false, error: "unparseable Date header" };
  const skewMs = Math.abs(t - now.getTime());
  const twoDaysMs = 2 * 24 * 60 * 60 * 1000;
  if (skewMs > twoDaysMs) {
    return {
      ok: false,
      error: `Date header out of ±2 day window (skew ${Math.round(skewMs / 1000)}s)`,
    };
  }
  return { ok: true };
}

/**
 * RFC 6409 §6.3 + RFC 5322 §3.6.4: inject `Message-ID` and `Date` headers
 * if absent. Message-ID is built as `<rand@domain>` using crypto random when
 * available (with a Math.random fallback for SSR / non-crypto contexts).
 * Date is the RFC 5322 representation of `now`. Returns a new headers object;
 * existing values are never overwritten.
 */
export function injectMessageIdAndDate(
  headers: Record<string, string>,
  domain: string,
  now: Date,
): Record<string, string> {
  const out: Record<string, string> = { ...headers };
  if (!lookupHeader(out, "message-id")) {
    const rand = randomToken();
    const ts = now.getTime().toString(36);
    out["Message-ID"] = `<${ts}.${rand}@${domain || "localhost"}>`;
  }
  if (!lookupHeader(out, "date")) {
    out.Date = formatRfc5322Date(now);
  }
  return out;
}

/**
 * RFC 6409 §6 envelope/header consistency checks. Warnings (non-fatal):
 *   - From header missing or doesn't match the envelope MAIL FROM.
 *   - Bcc header present in the on-wire message (must be stripped).
 *   - Recipient count mismatch (envelope RCPT TO < 1).
 * Returns `{ ok: false }` only if the message has zero envelope recipients;
 * everything else is surfaced as a warning so the caller can decide.
 */
export function enforceSubmissionEnvelopeChecks(
  envelope: SubmissionEnvelope,
  headers: Record<string, string>,
): { ok: boolean; warnings: string[] } {
  const warnings: string[] = [];
  if (envelope.rcptTo.length === 0) {
    return { ok: false, warnings: ["no envelope recipients (RCPT TO empty)"] };
  }
  const fromHeader = lookupHeader(headers, "from");
  if (!fromHeader) {
    warnings.push("missing From header");
  } else {
    const headerAddr = extractAddrSpec(fromHeader);
    const envAddr = extractAddrSpec(envelope.mailFrom);
    if (headerAddr && envAddr && headerAddr.toLowerCase() !== envAddr.toLowerCase()) {
      warnings.push(`From header (${headerAddr}) does not match envelope MAIL FROM (${envAddr})`);
    }
  }
  if (lookupHeader(headers, "bcc")) {
    warnings.push("Bcc header present in message body — should be stripped before submission");
  }
  return { ok: true, warnings };
}

// ── Internal helpers ─────────────────────────────────────────────────

function lookupHeader(headers: Record<string, string>, name: string): string | undefined {
  const lower = name.toLowerCase();
  for (const [k, v] of Object.entries(headers)) {
    if (k.toLowerCase() === lower) return v;
  }
  return undefined;
}

function extractAddrSpec(value: string): string | null {
  const trimmed = (value ?? "").trim();
  if (!trimmed) return null;
  const angle = trimmed.match(/<([^>]+)>/);
  if (angle) return angle[1].trim();
  // Bare `local@domain` without display name.
  const bare = trimmed.match(/[^\s<>,]+@[^\s<>,]+/);
  return bare ? bare[0] : null;
}

function randomToken(): string {
  const g = globalThis as unknown as {
    crypto?: { getRandomValues?: (a: Uint8Array) => Uint8Array; randomUUID?: () => string };
  };
  if (g.crypto?.randomUUID) return g.crypto.randomUUID().replace(/-/g, "");
  if (g.crypto?.getRandomValues) {
    const buf = new Uint8Array(16);
    g.crypto.getRandomValues(buf);
    return Array.from(buf, (b) => b.toString(16).padStart(2, "0")).join("");
  }
  let s = "";
  for (let i = 0; i < 16; i++)
    s += Math.floor(Math.random() * 256)
      .toString(16)
      .padStart(2, "0");
  return s;
}

/** RFC 5322 §3.3 date-time formatting (e.g. `Tue, 03 May 2026 14:05:00 +0000`). */
function formatRfc5322Date(d: Date): string {
  const days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
  const months = [
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
  ];
  const pad = (n: number) => n.toString().padStart(2, "0");
  const dayName = days[d.getUTCDay()];
  const day = pad(d.getUTCDate());
  const month = months[d.getUTCMonth()];
  const year = d.getUTCFullYear();
  const hh = pad(d.getUTCHours());
  const mm = pad(d.getUTCMinutes());
  const ss = pad(d.getUTCSeconds());
  return `${dayName}, ${day} ${month} ${year} ${hh}:${mm}:${ss} +0000`;
}

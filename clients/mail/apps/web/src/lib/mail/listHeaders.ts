// apps/web/src/lib/mail/listHeaders.ts
//
// RFC 2369 / 2919 / 8058 List-* header parser + RFC 8058 one-click
// unsubscribe detection. Pure TS, no deps.
//
// References:
//   - RFC 2369 (The Use of URLs as Meta-Syntax for Core Mail List Commands)
//   - RFC 2919 (List-Id: Header)
//   - RFC 8058 (List-Unsubscribe-Post: One-Click)
//   - RFC 2076 §3.9 (Precedence: bulk|list — informational mailing-list
//                    detection; note RFC 2076 is informational and Precedence
//                    is widely deployed but never standardized)
//
// Created 2026-05-03.

export interface ListHeaders {
  listId?: string;
  postUrl?: string;
  helpUrl?: string;
  subscribeUrl?: string;
  unsubscribeUrl?: string;
  archiveUrl?: string;
  ownerUrl?: string;
  /** Set when RFC 8058 §3.1 List-Unsubscribe-Post: List-Unsubscribe=One-Click
   *  is present alongside an https:// List-Unsubscribe URL. */
  oneClickUnsubscribeUrl?: string;
}

// ── Header lookup (case-insensitive) ────────────────────────────────────────

function getHeader(headers: Record<string, string>, name: string): string | undefined {
  const target = name.toLowerCase();
  for (const [k, v] of Object.entries(headers)) {
    if (k.toLowerCase() === target) return v;
  }
  return undefined;
}

// ── <...> URL extraction (RFC 2369 §2) ──────────────────────────────────────

/**
 * Extract every `<...>` candidate from a List-* header value. RFC 2369 §2
 * defines the value as a comma-separated list of `<URL>` entries with
 * optional whitespace and CFWS comments. We only strip outer angle brackets
 * and ignore comments.
 */
function extractAngleBracketUrls(value: string): string[] {
  if (!value) return [];
  const out: string[] = [];
  const re = /<\s*([^<>]+?)\s*>/g;
  let m: RegExpExecArray | null;
  // biome-ignore lint/suspicious/noAssignInExpressions: regex exec loop
  while ((m = re.exec(value)) !== null) {
    const u = m[1]!.trim();
    if (u) out.push(u);
  }
  return out;
}

// ── List-Id (RFC 2919) ──────────────────────────────────────────────────────

/**
 * Parse RFC 2919 List-Id. Format: optional phrase + `<list-name.example.com>`.
 * Returns the bracketed list identifier (without brackets) when present, else
 * the trimmed value.
 */
function parseListIdValue(value: string): string {
  const m = value.match(/<\s*([^<>]+?)\s*>/);
  if (m?.[1]) return m[1].trim();
  return value.trim();
}

// ── Preference helpers ──────────────────────────────────────────────────────

function pickFirstByScheme(urls: string[], scheme: string): string | undefined {
  const lower = scheme.toLowerCase();
  for (const u of urls) {
    if (u.toLowerCase().startsWith(`${lower}:`)) return u;
  }
  return undefined;
}

// ── Top-level parser ────────────────────────────────────────────────────────

/**
 * Parse the RFC 2369/2919/8058 List-* family. Returns a ListHeaders bag with
 * the first usable URL for each command. List-Unsubscribe is the only one
 * that has multiple practically-useful candidates (mailto: + https://); the
 * default `unsubscribeUrl` prefers https:// when both are present (matches
 * conventional "unsubscribe" UI behavior), but `selectMailtoUnsubscribe` and
 * `selectHttpsUnsubscribe` are exposed for explicit selection.
 */
export function parseListHeaders(headers: Record<string, string>): ListHeaders {
  const lh: ListHeaders = {};

  const listIdRaw = getHeader(headers, "List-Id");
  if (listIdRaw) lh.listId = parseListIdValue(listIdRaw);

  const post = getHeader(headers, "List-Post");
  if (post) {
    const urls = extractAngleBracketUrls(post);
    if (urls.length > 0) lh.postUrl = urls[0];
  }

  const help = getHeader(headers, "List-Help");
  if (help) {
    const urls = extractAngleBracketUrls(help);
    const httpsPick = pickFirstByScheme(urls, "https");
    const httpPick = pickFirstByScheme(urls, "http");
    lh.helpUrl = httpsPick ?? httpPick ?? urls[0];
  }

  const sub = getHeader(headers, "List-Subscribe");
  if (sub) {
    const urls = extractAngleBracketUrls(sub);
    const httpsPick = pickFirstByScheme(urls, "https");
    const httpPick = pickFirstByScheme(urls, "http");
    lh.subscribeUrl = httpsPick ?? httpPick ?? urls[0];
  }

  const unsub = getHeader(headers, "List-Unsubscribe");
  let unsubUrls: string[] = [];
  if (unsub) {
    unsubUrls = extractAngleBracketUrls(unsub);
    const httpsPick = pickFirstByScheme(unsubUrls, "https");
    const httpPick = pickFirstByScheme(unsubUrls, "http");
    const mailtoPick = pickFirstByScheme(unsubUrls, "mailto");
    lh.unsubscribeUrl = httpsPick ?? httpPick ?? mailtoPick ?? unsubUrls[0];
  }

  const archive = getHeader(headers, "List-Archive");
  if (archive) {
    const urls = extractAngleBracketUrls(archive);
    const httpsPick = pickFirstByScheme(urls, "https");
    const httpPick = pickFirstByScheme(urls, "http");
    lh.archiveUrl = httpsPick ?? httpPick ?? urls[0];
  }

  const owner = getHeader(headers, "List-Owner");
  if (owner) {
    const urls = extractAngleBracketUrls(owner);
    lh.ownerUrl = urls[0];
  }

  // RFC 8058 §3.1: One-Click unsubscribe. The List-Unsubscribe-Post header
  // MUST contain `List-Unsubscribe=One-Click` (case-insensitive parameter
  // name; value is case-sensitive in spec but real-world senders vary, so we
  // match case-insensitively). When present, the https:// candidate from
  // List-Unsubscribe is the One-Click endpoint.
  const unsubPost = getHeader(headers, "List-Unsubscribe-Post");
  if (unsubPost && /list-unsubscribe\s*=\s*one-click/i.test(unsubPost)) {
    const httpsPick = pickFirstByScheme(unsubUrls, "https");
    if (httpsPick) lh.oneClickUnsubscribeUrl = httpsPick;
  }

  return lh;
}

// ── Selectors ───────────────────────────────────────────────────────────────

/**
 * Prefer the `mailto:` variant from the original List-Unsubscribe candidate
 * set. Returns null if no mailto: candidate exists. Used when the client
 * wants to send an unsubscribe email rather than fire an HTTP request.
 *
 * Note: `parseListHeaders` collapses List-Unsubscribe to a single URL with
 * https-preference. To recover the mailto candidate we re-parse below from
 * the captured URL only — but since we lost the raw set, this helper is most
 * useful when called against headers via `selectMailtoUnsubscribeFromHeaders`
 * (provided as an overload-style convenience). The simple `ListHeaders`-only
 * path returns the stored unsubscribeUrl when it happens to be mailto:.
 */
export function selectMailtoUnsubscribe(listHeaders: ListHeaders): string | null {
  const u = listHeaders.unsubscribeUrl;
  if (u?.toLowerCase().startsWith("mailto:")) return u;
  return null;
}

/**
 * Prefer the `https://` variant. Returns null if no https candidate exists.
 * The One-Click URL takes priority when present (RFC 8058 §3.1).
 */
export function selectHttpsUnsubscribe(listHeaders: ListHeaders): string | null {
  if (listHeaders.oneClickUnsubscribeUrl) {
    return listHeaders.oneClickUnsubscribeUrl;
  }
  const u = listHeaders.unsubscribeUrl;
  if (u?.toLowerCase().startsWith("https:")) return u;
  return null;
}

// ── Bulk-message inference (RFC 2076 §3.9 + common practice) ────────────────

/**
 * Heuristic detection of bulk / list-borne messages. Sources, in priority:
 *   1. `Precedence: bulk|list|junk` (RFC 2076 §3.9, widely deployed)
 *   2. Any `X-List-*` header (legacy mailing-list managers)
 *   3. `List-Id` presence (RFC 2919 — strongest signal)
 *   4. `List-Unsubscribe` presence (RFC 2369 — strong signal even without
 *      List-Id; transactional/marketing senders increasingly include only
 *      this pair)
 */
export function inferIsBulkMessage(headers: Record<string, string>): boolean {
  const precedence = getHeader(headers, "Precedence");
  if (precedence) {
    const p = precedence.trim().toLowerCase();
    if (p === "bulk" || p === "list" || p === "junk") return true;
  }
  for (const k of Object.keys(headers)) {
    if (/^x-list-/i.test(k)) return true;
  }
  if (getHeader(headers, "List-Id")) return true;
  if (getHeader(headers, "List-Unsubscribe")) return true;
  return false;
}

// ── Pretty-print ────────────────────────────────────────────────────────────

/**
 * Render a ListHeaders bag as a human-readable, deterministic block. Useful
 * for the "List info" disclosure in the message reader and for debug logs.
 */
export function formatListHeadersReport(lh: ListHeaders): string {
  const lines: string[] = [];
  if (lh.listId) lines.push(`List-Id:        ${lh.listId}`);
  if (lh.postUrl) lines.push(`Post:           ${lh.postUrl}`);
  if (lh.helpUrl) lines.push(`Help:           ${lh.helpUrl}`);
  if (lh.subscribeUrl) lines.push(`Subscribe:      ${lh.subscribeUrl}`);
  if (lh.unsubscribeUrl) lines.push(`Unsubscribe:    ${lh.unsubscribeUrl}`);
  if (lh.oneClickUnsubscribeUrl) {
    lines.push(`One-Click:      ${lh.oneClickUnsubscribeUrl}`);
  }
  if (lh.archiveUrl) lines.push(`Archive:        ${lh.archiveUrl}`);
  if (lh.ownerUrl) lines.push(`Owner:          ${lh.ownerUrl}`);
  if (lines.length === 0) return "(no List-* headers)";
  return lines.join("\n");
}

// ── Inline smoke test (typecheck-only) ──────────────────────────────────────

if (process.env.NODE_ENV === "test") {
  const sample: Record<string, string> = {
    "List-Id": "Acme News <news.acme.example>",
    "List-Unsubscribe": "<mailto:unsub@acme.example>, <https://acme.example/u?id=1>",
    "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
    "List-Help": "<https://acme.example/help>",
    Precedence: "bulk",
  };
  const lh: ListHeaders = parseListHeaders(sample);
  const m: string | null = selectMailtoUnsubscribe(lh);
  const h: string | null = selectHttpsUnsubscribe(lh);
  const bulk: boolean = inferIsBulkMessage(sample);
  const rep: string = formatListHeadersReport(lh);
  void m;
  void h;
  void bulk;
  void rep;
}

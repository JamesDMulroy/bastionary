// apps/web/src/lib/mail/searchQuery.ts
//
// Advanced search query parser + JMAP filter compiler.
//
// References:
//  - Conventional webmail search operators (widely documented).
//  - RFC 8620 §4 — JMAP Filter operator/condition trees.
//  - RFC 8621 §4.4 — Email/query EmailQueryFilter conditions
//    (from/to/cc/bcc/subject/body/text, hasAttachment, after/before,
//    minSize/maxSize, hasKeyword/notKeyword).
//
// Created 2026-05-03 to back the [BUILT] claim in FEATURES.md for the
// advanced-search Q-action surface (search bar → JMAP filter).
//
// Pure TypeScript, no new deps, no DOM access. Round-trips:
//   parse(serialize(q))  ≈ q
//   serialize(parse(t))  ≈ t   (for canonicalised t)

import { labelToKeyword } from "./labels.js";

// ── Types ─────────────────────────────────────────────────────────────────────

export type SizeOp = "larger" | "smaller";

export interface SearchQuery {
  from?: string;
  to?: string;
  cc?: string;
  bcc?: string;
  subject?: string;
  /** Free-text words / quoted phrases that aren't tied to an operator. */
  hasWords?: string;
  /** Words that must NOT appear (`-word` and `-"phrase"`). */
  doesntHave?: string;
  label?: string;
  hasAttachment?: boolean;
  sizeOp?: SizeOp;
  sizeBytes?: number;
  /** ISO-8601 date string (yyyy-mm-dd). */
  dateBefore?: string;
  /** ISO-8601 date string (yyyy-mm-dd). */
  dateAfter?: string;
  isUnread?: boolean;
  isStarred?: boolean;
  isImportant?: boolean;
}

// ── Parser ────────────────────────────────────────────────────────────────────

/** Tokenize respecting double-quoted phrases. Quotes are preserved on tokens
 *  so the operator handler can decide how to treat them (it strips them). */
function tokenize(text: string): string[] {
  const out: string[] = [];
  let buf = "";
  let inQuote = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (ch === '"') {
      buf += ch;
      inQuote = !inQuote;
      continue;
    }
    if (!inQuote && /\s/.test(ch)) {
      if (buf) {
        out.push(buf);
        buf = "";
      }
      continue;
    }
    buf += ch;
  }
  if (buf) out.push(buf);
  return out;
}

function unquote(v: string): string {
  if (v.length >= 2 && v.startsWith('"') && v.endsWith('"')) return v.slice(1, -1);
  return v;
}

/** Parse `5M`, `1G`, `200K`, `1024` → bytes. K/M/G use a 1024 base. */
function parseSize(v: string): number | null {
  const m = /^(\d+(?:\.\d+)?)\s*([kmgKMG]?)$/.exec(v);
  if (!m) return null;
  const n = Number.parseFloat(m[1]);
  if (!Number.isFinite(n)) return null;
  const mult = { "": 1, k: 1024, m: 1024 * 1024, g: 1024 * 1024 * 1024 }[m[2].toLowerCase()] ?? 1;
  return Math.round(n * mult);
}

/** Normalise `yyyy/mm/dd` to ISO `yyyy-mm-dd`. Leaves ISO untouched. */
function normaliseDate(v: string): string | null {
  const slash = /^(\d{4})\/(\d{1,2})\/(\d{1,2})$/.exec(v);
  if (slash) {
    const [, y, mo, d] = slash;
    return `${y}-${mo.padStart(2, "0")}-${d.padStart(2, "0")}`;
  }
  const iso = /^(\d{4})-(\d{2})-(\d{2})$/.exec(v);
  if (iso) return v;
  return null;
}

export function parseSearchQuery(text: string): SearchQuery {
  const q: SearchQuery = {};
  const wordsHave: string[] = [];
  const wordsNot: string[] = [];

  for (const tokRaw of tokenize(text.trim())) {
    let tok = tokRaw;
    let negate = false;
    if (tok.startsWith("-")) {
      negate = true;
      tok = tok.slice(1);
    }
    const colon = tok.indexOf(":");
    if (colon > 0 && !tok.startsWith('"')) {
      const op = tok.slice(0, colon).toLowerCase();
      const val = unquote(tok.slice(colon + 1));
      switch (op) {
        case "from":
          q.from = val;
          continue;
        case "to":
          q.to = val;
          continue;
        case "cc":
          q.cc = val;
          continue;
        case "bcc":
          q.bcc = val;
          continue;
        case "subject":
          q.subject = val;
          continue;
        case "label":
          q.label = val;
          continue;
        case "has":
          if (val.toLowerCase() === "attachment") q.hasAttachment = true;
          continue;
        case "is":
          switch (val.toLowerCase()) {
            case "unread":
              q.isUnread = true;
              break;
            case "read":
              q.isUnread = false;
              break;
            case "starred":
              q.isStarred = true;
              break;
            case "important":
              q.isImportant = true;
              break;
          }
          continue;
        case "larger": {
          const b = parseSize(val);
          if (b !== null) {
            q.sizeOp = "larger";
            q.sizeBytes = b;
          }
          continue;
        }
        case "smaller": {
          const b = parseSize(val);
          if (b !== null) {
            q.sizeOp = "smaller";
            q.sizeBytes = b;
          }
          continue;
        }
        case "before": {
          const d = normaliseDate(val);
          if (d) q.dateBefore = d;
          continue;
        }
        case "after": {
          const d = normaliseDate(val);
          if (d) q.dateAfter = d;
          continue;
        }
      }
    }
    // Free-form word / phrase
    const word = unquote(tok);
    if (!word) continue;
    (negate ? wordsNot : wordsHave).push(/\s/.test(word) ? `"${word}"` : word);
  }

  if (wordsHave.length) q.hasWords = wordsHave.join(" ");
  if (wordsNot.length) q.doesntHave = wordsNot.join(" ");
  return q;
}

// ── Serializer ────────────────────────────────────────────────────────────────

function quoteIfNeeded(v: string): string {
  return /\s/.test(v) && !(v.startsWith('"') && v.endsWith('"')) ? `"${v}"` : v;
}

export function serializeSearchQuery(q: SearchQuery): string {
  const parts: string[] = [];
  if (q.from) parts.push(`from:${quoteIfNeeded(q.from)}`);
  if (q.to) parts.push(`to:${quoteIfNeeded(q.to)}`);
  if (q.cc) parts.push(`cc:${quoteIfNeeded(q.cc)}`);
  if (q.bcc) parts.push(`bcc:${quoteIfNeeded(q.bcc)}`);
  if (q.subject) parts.push(`subject:${quoteIfNeeded(q.subject)}`);
  if (q.label) parts.push(`label:${quoteIfNeeded(q.label)}`);
  if (q.hasAttachment) parts.push("has:attachment");
  if (q.isUnread === true) parts.push("is:unread");
  if (q.isUnread === false) parts.push("is:read");
  if (q.isStarred) parts.push("is:starred");
  if (q.isImportant) parts.push("is:important");
  if (q.sizeOp && typeof q.sizeBytes === "number") {
    parts.push(`${q.sizeOp}:${formatBytes(q.sizeBytes)}`);
  }
  if (q.dateAfter) parts.push(`after:${q.dateAfter.replace(/-/g, "/")}`);
  if (q.dateBefore) parts.push(`before:${q.dateBefore.replace(/-/g, "/")}`);
  if (q.hasWords) parts.push(q.hasWords);
  if (q.doesntHave) {
    for (const w of splitWords(q.doesntHave)) parts.push(`-${w}`);
  }
  return parts.join(" ");
}

/** Split a `hasWords`/`doesntHave` blob back into tokens (preserving quotes). */
function splitWords(blob: string): string[] {
  return tokenize(blob);
}

function formatBytes(n: number): string {
  const G = 1024 * 1024 * 1024;
  const M = 1024 * 1024;
  const K = 1024;
  if (n >= G && n % G === 0) return `${n / G}G`;
  if (n >= M && n % M === 0) return `${n / M}M`;
  if (n >= K && n % K === 0) return `${n / K}K`;
  return `${n}`;
}

// ── JMAP filter compiler ──────────────────────────────────────────────────────

/** Convert a `SearchQuery` into a JMAP `Filter` (RFC 8620 §4 / RFC 8621 §4.4).
 *
 *  Returns either a single `FilterCondition` or a `FilterOperator { operator:
 *  "AND", conditions: [...] }` tree. We use a typed Record return to avoid
 *  forcing the caller to import EmailQueryFilter from `@bastionarymail/core`
 *  at every call site — the shape is identical.
 */
export function searchToJmapFilter(q: SearchQuery): Record<string, unknown> {
  const conds: Record<string, unknown>[] = [];
  if (q.from) conds.push({ from: q.from });
  if (q.to) conds.push({ to: q.to });
  if (q.cc) conds.push({ cc: q.cc });
  if (q.bcc) conds.push({ bcc: q.bcc });
  if (q.subject) conds.push({ subject: q.subject });
  if (q.hasWords) conds.push({ body: stripQuotesForBody(q.hasWords) });
  if (q.doesntHave) {
    conds.push({
      operator: "NOT",
      conditions: [{ body: stripQuotesForBody(q.doesntHave) }],
    });
  }
  if (q.label) conds.push({ hasKeyword: labelToKeyword(q.label) });
  if (q.hasAttachment) conds.push({ hasAttachment: true });
  if (q.isUnread === true) conds.push({ notKeyword: "$seen" });
  if (q.isUnread === false) conds.push({ hasKeyword: "$seen" });
  if (q.isStarred) conds.push({ hasKeyword: "$flagged" });
  if (q.isImportant) conds.push({ hasKeyword: "$important" });
  if (q.sizeOp === "larger" && typeof q.sizeBytes === "number")
    conds.push({ minSize: q.sizeBytes });
  if (q.sizeOp === "smaller" && typeof q.sizeBytes === "number")
    conds.push({ maxSize: q.sizeBytes });
  if (q.dateAfter) conds.push({ after: toUtcDate(q.dateAfter, "start") });
  if (q.dateBefore) conds.push({ before: toUtcDate(q.dateBefore, "end") });

  if (conds.length === 0) return {};
  if (conds.length === 1) return conds[0];
  return { operator: "AND", conditions: conds };
}

/** RFC 3339 UTC instant for a yyyy-mm-dd day boundary. */
function toUtcDate(iso: string, edge: "start" | "end"): string {
  return `${iso}T${edge === "start" ? "00:00:00" : "23:59:59"}Z`;
}

/** JMAP `body:` matches a phrase already; strip surrounding quotes if the
 *  whole blob is one quoted phrase, otherwise pass through verbatim. */
function stripQuotesForBody(s: string): string {
  const t = s.trim();
  if (t.startsWith('"') && t.endsWith('"') && t.length >= 2) return t.slice(1, -1);
  return t;
}

// ── Human summary ─────────────────────────────────────────────────────────────

export function formatSearchSummary(q: SearchQuery): string {
  const parts: string[] = [];
  if (q.from) parts.push(`from ${q.from}`);
  if (q.to) parts.push(`to ${q.to}`);
  if (q.cc) parts.push(`cc ${q.cc}`);
  if (q.bcc) parts.push(`bcc ${q.bcc}`);
  if (q.subject) parts.push(`subject "${q.subject}"`);
  if (q.label) parts.push(`labelled "${q.label}"`);
  if (q.hasAttachment) parts.push("with attachment");
  if (q.isUnread === true) parts.push("unread");
  if (q.isUnread === false) parts.push("read");
  if (q.isStarred) parts.push("starred");
  if (q.isImportant) parts.push("important");
  if (q.sizeOp && typeof q.sizeBytes === "number") {
    parts.push(`${q.sizeOp} than ${formatBytes(q.sizeBytes)}`);
  }
  if (q.dateAfter) parts.push(`after ${q.dateAfter}`);
  if (q.dateBefore) parts.push(`before ${q.dateBefore}`);
  if (q.hasWords) parts.push(`containing ${q.hasWords}`);
  if (q.doesntHave) parts.push(`excluding ${q.doesntHave}`);
  if (parts.length === 0) return "All mail";
  return parts.join(", ");
}

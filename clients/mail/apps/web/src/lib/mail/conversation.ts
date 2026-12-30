// apps/web/src/lib/mail/conversation.ts
//
// Conversation-view helpers — webmail-style thread aggregation. A "thread" in
// JMAP (RFC 8621) is a flat list of email IDs grouped by RFC 5322
// `References`/`In-Reply-To` chains. The UI never renders that list raw;
// it renders a *conversation*: a single subject row with collapsed
// participants, the most-recent snippet, an unread/attachment/importance
// badge set, and a date bucket (Today / Yesterday / This Week / Older).
//
// This module is the pure-TS projection layer that takes a JMAP `Thread`
// + a map of its constituent `Email` records and returns a
// `ConversationView`. No network, no deps, no React — just typed
// transforms that the inbox list view consumes.
//
// References:
//   - RFC 5322 §3.6.4 — Identification fields (Message-ID, In-Reply-To,
//     References) — the basis for thread grouping.
//   - RFC 8621 §4 — JMAP `Thread` object: { id, emailIds[] }.
//   - Conversation grouping convention — collapsed participants ("Alice, Bob,
//     +2 more"), unread bolding, importance markers.
//
// Created 2026-05-03.

import type { Email, EmailAddress, Thread } from "@bastionarymail/core";

// ── Public types ─────────────────────────────────────────────────────────────

export interface ConversationParticipant {
  email: string;
  displayName?: string;
  isYou?: boolean;
}

export interface ConversationView {
  threadId: string;
  subject: string;
  participants: ConversationParticipant[];
  messageCount: number;
  /** ISO timestamp of the most recent message in the thread. */
  lastMessageDate: string;
  hasAttachments: boolean;
  isUnread: boolean;
  /** First non-system label encountered on any message in the thread. */
  primaryLabel?: string;
  importance: "low" | "normal" | "high";
}

export interface ConversationDateGroups {
  today: ConversationView[];
  yesterday: ConversationView[];
  thisWeek: ConversationView[];
  older: ConversationView[];
}

// ── Helpers ──────────────────────────────────────────────────────────────────

const _SEEN_KW = "$seen";
const _IMPORTANT_KW = "$important";
const _FLAGGED_KW = "$flagged";

const _IMPORTANT_KEYWORDS = [
  "urgent",
  "asap",
  "important",
  "action required",
  "critical",
  "deadline",
  "time sensitive",
];

const _LOW_KEYWORDS = [
  "newsletter",
  "unsubscribe",
  "promotional",
  "no-reply",
  "noreply",
  "do not reply",
];

function _addrKey(addr: EmailAddress): string {
  return addr.email.trim().toLowerCase();
}

function _domainOf(email: string): string {
  const at = email.lastIndexOf("@");
  return at < 0 ? "" : email.slice(at + 1).toLowerCase();
}

function _allAddresses(msg: Email): EmailAddress[] {
  const out: EmailAddress[] = [];
  for (const list of [msg.from, msg.to, msg.cc, msg.bcc, msg.replyTo, msg.sender]) {
    if (!list) continue;
    for (const a of list) {
      if (a && typeof a.email === "string" && a.email.length > 0) {
        out.push(a);
      }
    }
  }
  return out;
}

function _compareReceivedAsc(a: Email, b: Email): number {
  // ISO-8601 strings compare lexicographically as timestamps.
  if (a.receivedAt < b.receivedAt) return -1;
  if (a.receivedAt > b.receivedAt) return 1;
  return 0;
}

// ── Participants ─────────────────────────────────────────────────────────────

/**
 * Return the set of unique email addresses (lower-cased) that appear as
 * either sender or recipient across the supplied messages.
 */
export function expandConversationParticipants(emails: Iterable<Email>): Set<string> {
  const set = new Set<string>();
  for (const msg of emails) {
    for (const a of _allAddresses(msg)) {
      const k = _addrKey(a);
      if (k) set.add(k);
    }
  }
  return set;
}

/**
 * Format a webmail-style participant strip. Up to `maxNames` names are
 * shown; any remainder is collapsed to `+N more`. Display name is
 * preferred when present, otherwise the local-part of the email.
 */
export function formatParticipantList(
  participants: ConversationParticipant[],
  maxNames = 3,
): string {
  if (participants.length === 0) return "";
  const labels = participants.map((p) => {
    if (p.isYou) return "me";
    if (p.displayName && p.displayName.trim().length > 0) return p.displayName.trim();
    const at = p.email.indexOf("@");
    return at > 0 ? p.email.slice(0, at) : p.email;
  });

  if (labels.length <= maxNames) return labels.join(", ");
  const head = labels.slice(0, maxNames).join(", ");
  const remainder = labels.length - maxNames;
  return `${head}, +${remainder} more`;
}

// ── Snippets ─────────────────────────────────────────────────────────────────

/**
 * Return the JMAP `preview` of the most-recent message in a list, or an
 * empty string if no messages have a usable preview.
 */
export function extractMostRecentSnippet(emails: Email[]): string {
  if (emails.length === 0) return "";
  const sorted = [...emails].sort(_compareReceivedAsc);
  for (let i = sorted.length - 1; i >= 0; i--) {
    const p = sorted[i]!.preview;
    if (p && p.length > 0) return p.trim();
  }
  return "";
}

// ── Importance ───────────────────────────────────────────────────────────────

/**
 * Heuristic conversation importance:
 *   - high   if any message is `$important`/`$flagged` (starred), OR a
 *            subject/preview matches a known urgency phrase.
 *   - low    if every from-address looks like a bulk/no-reply sender or
 *            the subject/preview matches a low-priority phrase
 *            (newsletter, unsubscribe, …).
 *   - normal otherwise.
 */
export function inferImportance(emails: Email[]): "low" | "normal" | "high" {
  if (emails.length === 0) return "normal";

  // High-priority signals.
  for (const msg of emails) {
    const kw = msg.keywords ?? {};
    if (kw[_IMPORTANT_KW] || kw[_FLAGGED_KW]) return "high";
  }

  const blob = emails
    .map((m) => `${m.subject ?? ""} ${m.preview ?? ""}`.toLowerCase())
    .join(" \n ");

  for (const phrase of _IMPORTANT_KEYWORDS) {
    if (blob.includes(phrase)) return "high";
  }

  // Low-priority signals.
  let allBulk = true;
  for (const msg of emails) {
    const senders = msg.from ?? [];
    if (senders.length === 0) {
      allBulk = false;
      break;
    }
    const bulk = senders.every((a) => {
      const local = a.email.split("@")[0]?.toLowerCase() ?? "";
      return (
        local.includes("noreply") ||
        local.includes("no-reply") ||
        local.includes("donotreply") ||
        local.includes("newsletter") ||
        local.includes("notifications")
      );
    });
    if (!bulk) {
      allBulk = false;
      break;
    }
  }
  if (allBulk) return "low";

  for (const phrase of _LOW_KEYWORDS) {
    if (blob.includes(phrase)) return "low";
  }

  return "normal";
}

// ── ConversationView builder ─────────────────────────────────────────────────

/**
 * Project a JMAP thread + the email map containing its constituent
 * messages into the typed `ConversationView` shape consumed by the
 * inbox list. Missing email IDs are tolerated (caller may have a
 * partial cache); the resulting view reflects only what was found.
 *
 * `youEmails` (optional) is the set of identities the current user
 * owns; participants matching it are flagged `isYou: true` so the
 * UI can render "me" badges per common webmail convention.
 */
export function buildConversationView(
  thread: Thread | { id: string; emailIds: string[] },
  emails: Map<string, Email>,
  youEmails: ReadonlySet<string> = new Set<string>(),
): ConversationView {
  const messages: Email[] = [];
  for (const id of thread.emailIds) {
    const m = emails.get(id);
    if (m) messages.push(m);
  }
  messages.sort(_compareReceivedAsc);

  const last = messages[messages.length - 1] ?? null;

  // Participants — preserve first-seen order; senders before pure recipients.
  const seen = new Map<string, ConversationParticipant>();
  const youLower = new Set<string>();
  for (const e of youEmails) youLower.add(e.trim().toLowerCase());

  const pushAddr = (a: EmailAddress) => {
    const key = _addrKey(a);
    if (!key || seen.has(key)) return;
    const p: ConversationParticipant = { email: key };
    if (a.name && a.name.trim().length > 0) p.displayName = a.name.trim();
    if (youLower.has(key)) p.isYou = true;
    seen.set(key, p);
  };

  for (const msg of messages) {
    for (const a of msg.from ?? []) pushAddr(a);
  }
  for (const msg of messages) {
    for (const list of [msg.to, msg.cc, msg.bcc, msg.replyTo]) {
      if (!list) continue;
      for (const a of list) pushAddr(a);
    }
  }

  // Subject — first non-empty subject wins; strip leading Re:/Fwd: chains.
  let subject = "";
  for (const msg of messages) {
    const s = (msg.subject ?? "").trim();
    if (s.length > 0) {
      subject = s.replace(/^(?:\s*(?:re|fwd|fw)\s*:\s*)+/i, "").trim() || s;
      break;
    }
  }

  // Aggregated flags.
  let hasAttachments = false;
  let isUnread = false;
  let primaryLabel: string | undefined;
  for (const msg of messages) {
    if (msg.hasAttachment) hasAttachments = true;
    const kw = msg.keywords ?? {};
    if (!kw[_SEEN_KW]) isUnread = true;
    if (!primaryLabel) {
      for (const k of Object.keys(kw)) {
        if (
          kw[k] &&
          k.startsWith("$") &&
          k !== _SEEN_KW &&
          k !== _FLAGGED_KW &&
          k !== _IMPORTANT_KW
        ) {
          primaryLabel = k.slice(1);
          break;
        }
      }
    }
  }

  const view: ConversationView = {
    threadId: thread.id,
    subject,
    participants: Array.from(seen.values()),
    messageCount: messages.length,
    lastMessageDate: last ? last.receivedAt : "",
    hasAttachments,
    isUnread,
    importance: inferImportance(messages),
  };
  if (primaryLabel) view.primaryLabel = primaryLabel;
  return view;
}

// ── Date bucketing ───────────────────────────────────────────────────────────

function _startOfDay(d: Date): Date {
  return new Date(d.getFullYear(), d.getMonth(), d.getDate());
}

/**
 * Bucket conversation views into webmail-style date groups using the
 * supplied `now` (defaults to wall-clock). Buckets are mutually
 * exclusive; ordering within each bucket is preserved from the input.
 *
 *   today      — `lastMessageDate` falls on today (local time).
 *   yesterday  — falls on yesterday.
 *   thisWeek   — earlier than yesterday but within the last 7 days.
 *   older      — anything before that, plus views with empty/invalid dates.
 */
export function groupConversationsByDate(
  views: ConversationView[],
  now: Date = new Date(),
): ConversationDateGroups {
  const today = _startOfDay(now);
  const yesterday = new Date(today.getTime() - 24 * 60 * 60 * 1000);
  const weekStart = new Date(today.getTime() - 7 * 24 * 60 * 60 * 1000);

  const buckets: ConversationDateGroups = {
    today: [],
    yesterday: [],
    thisWeek: [],
    older: [],
  };

  for (const v of views) {
    if (!v.lastMessageDate) {
      buckets.older.push(v);
      continue;
    }
    const t = Date.parse(v.lastMessageDate);
    if (Number.isNaN(t)) {
      buckets.older.push(v);
      continue;
    }
    const day = _startOfDay(new Date(t)).getTime();
    if (day === today.getTime()) buckets.today.push(v);
    else if (day === yesterday.getTime()) buckets.yesterday.push(v);
    else if (day >= weekStart.getTime()) buckets.thisWeek.push(v);
    else buckets.older.push(v);
  }

  return buckets;
}

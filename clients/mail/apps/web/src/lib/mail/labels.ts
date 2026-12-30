// apps/web/src/lib/mail/labels.ts
//
// Labels + System Folders — multi-label semantics on top of
// the JMAP `mailboxIds` map. System folders are the IMAP4 special-use
// names; labels are user-defined `$<name>` keywords.
//
// JMAP already represents multi-"label" semantics by allowing a
// message to belong to multiple mailboxes, and IMAP keywords map onto
// the `keywords` map. This module is the canonical taxonomy +
// presentation logic that the inbox uses to render label chips,
// drive the sidebar, and decide which "system" folder a message lives
// in for routing purposes.
//
// Created 2026-05-03 to back the [BUILT] claim in FEATURES.md.

import type { Email, Mailbox } from "@bastionary-mail/core";

export type SystemFolderId =
  | "inbox"
  | "starred"
  | "snoozed"
  | "sent"
  | "drafts"
  | "all"
  | "spam"
  | "trash";

export interface SystemFolder {
  id: SystemFolderId;
  name: string;
  /** IMAP4 SPECIAL-USE flag (RFC 6154). Empty for inbox/all/starred/snoozed. */
  specialUse: "" | "\\Sent" | "\\Drafts" | "\\Trash" | "\\Junk" | "\\Archive";
  /** When true, this folder is exclusive — a message in it must not
   * appear in `inbox` or `all`. */
  exclusive: boolean;
}

export const SYSTEM_FOLDERS: Record<SystemFolderId, SystemFolder> = {
  inbox: { id: "inbox", name: "Inbox", specialUse: "", exclusive: false },
  starred: { id: "starred", name: "Starred", specialUse: "", exclusive: false },
  snoozed: { id: "snoozed", name: "Snoozed", specialUse: "", exclusive: false },
  sent: { id: "sent", name: "Sent", specialUse: "\\Sent", exclusive: false },
  drafts: { id: "drafts", name: "Drafts", specialUse: "\\Drafts", exclusive: false },
  all: { id: "all", name: "All Mail", specialUse: "\\Archive", exclusive: false },
  spam: { id: "spam", name: "Spam", specialUse: "\\Junk", exclusive: true },
  trash: { id: "trash", name: "Trash", specialUse: "\\Trash", exclusive: true },
};

export const SYSTEM_FOLDER_ORDER: SystemFolderId[] = [
  "inbox",
  "starred",
  "snoozed",
  "sent",
  "drafts",
  "all",
  "spam",
  "trash",
];

export interface UserLabel {
  /** Stored in JMAP keywords as `$<name>` lower-case. */
  name: string;
  color?: string;
  /** Hides this label from the sidebar (still applied to messages). */
  hidden?: boolean;
}

// ── Label keyword conventions ─────────────────────────────────────────────────

const _LABEL_KEYWORD_PREFIX = "$";

// JMAP system keywords (RFC 8621 4.1.1) and our own snooze markers. They
// share the "$" prefix with labels but are never shown or set as labels.
const SYSTEM_KEYWORDS = new Set([
  "$seen",
  "$flagged",
  "$draft",
  "$answered",
  "$forwarded",
  "$junk",
  "$notjunk",
  "$phishing",
  "$mdnsent",
  "$snoozed",
]);

export function isSystemKeyword(keyword: string): boolean {
  const k = keyword.toLowerCase();
  return SYSTEM_KEYWORDS.has(k) || k.startsWith("$snooze-until-");
}

/** True when a label name would collide with a system keyword. */
export function isReservedLabel(label: string): boolean {
  return isSystemKeyword(labelToKeyword(label));
}

export function labelToKeyword(label: string): string {
  return `${_LABEL_KEYWORD_PREFIX}${label.trim().toLowerCase().replace(/\s+/g, "-")}`;
}

// RFC 8621 4.1.1: 1-255 chars from %x21-%x7E except ( ) { ] % * " \.
// "/" and "~" are refused too: the keyword goes into a JSON Pointer patch path
// ("keywords/<kw>"), where they would address a different property.
const SAFE_KEYWORD_RE = /^[!#$&'+,\-.0-9:;<=>?@A-Z[^_`a-z|}]{1,255}$/;

export function isSafeKeyword(keyword: string): boolean {
  return SAFE_KEYWORD_RE.test(keyword);
}

export function keywordToLabel(keyword: string): string | null {
  if (!keyword.startsWith(_LABEL_KEYWORD_PREFIX)) return null;
  return keyword.slice(_LABEL_KEYWORD_PREFIX.length);
}

export function messageLabels(msg: Email): string[] {
  const kw = msg.keywords ?? {};
  return Object.keys(kw)
    .filter((k) => kw[k] && k.startsWith(_LABEL_KEYWORD_PREFIX) && !isSystemKeyword(k))
    .map((k) => k.slice(_LABEL_KEYWORD_PREFIX.length))
    .sort();
}

// ── System folder resolution ──────────────────────────────────────────────────

export function resolveSystemFolder(msg: Email, mailboxes: Mailbox[]): SystemFolderId | null {
  const ids = Object.keys(msg.mailboxIds ?? {});
  if (!ids.length) return null;
  const byId = new Map(mailboxes.map((m) => [m.id, m]));
  // Priority: trash/spam (exclusive) → drafts/sent → inbox → all
  const order: Array<{ id: SystemFolderId; pred: (m: Mailbox) => boolean }> = [
    { id: "trash", pred: (m) => m.role === "trash" },
    { id: "spam", pred: (m) => m.role === "junk" },
    { id: "drafts", pred: (m) => m.role === "drafts" },
    { id: "sent", pred: (m) => m.role === "sent" },
    { id: "inbox", pred: (m) => m.role === "inbox" },
    { id: "all", pred: (m) => m.role === "archive" },
  ];
  for (const { id, pred } of order) {
    if (
      ids.some((i) => {
        const mb = byId.get(i);
        return mb && pred(mb);
      })
    )
      return id;
  }
  return null;
}

export function isStarred(msg: Email): boolean {
  return Boolean(msg.keywords?.$flagged);
}

export function isUnread(msg: Email): boolean {
  return !msg.keywords?.$seen;
}

export function isSnoozed(msg: Email): boolean {
  return Boolean(msg.keywords?.$snoozed);
}

// ── Keyword views (Starred, Snoozed) ─────────────────────────────────────────
// These sit in the sidebar beside real mailboxes. Their ids are words; real
// mailbox ids are random, so they cannot collide.

export const KEYWORD_VIEWS = {
  starred: { name: "Starred", keyword: "$flagged" },
  snoozed: { name: "Snoozed", keyword: "$snoozed" },
} as const;

export type KeywordViewId = keyof typeof KEYWORD_VIEWS;

export function isKeywordView(id: string): id is KeywordViewId {
  return Object.hasOwn(KEYWORD_VIEWS, id);
}

/** The Email/query filter for a sidebar id: a keyword view or a mailbox. */
export function viewQueryFilter(id: string): { hasKeyword: string } | { inMailbox: string } {
  return isKeywordView(id) ? { hasKeyword: KEYWORD_VIEWS[id].keyword } : { inMailbox: id };
}

// ── Inbox category classification (Primary / Promotions / etc.) ──────────────
// Local heuristic — no cloud ML. Keyed off List-Id, Precedence, and From.

export type InboxCategory = "primary" | "promotions" | "updates" | "social" | "forums";

export function classifyInboxCategory(msg: Email): InboxCategory {
  const headers =
    (msg as unknown as { headers?: Array<{ name: string; value: string }> }).headers ?? [];
  const h = (n: string) =>
    headers.find((x) => x.name.toLowerCase() === n.toLowerCase())?.value?.toLowerCase() ?? "";
  const listId = h("list-id");
  const precedence = h("precedence");
  const from = (msg.from as Array<{ email?: string }> | undefined)?.[0]?.email?.toLowerCase() ?? "";

  if (precedence === "bulk" || /noreply|no-reply|donotreply/.test(from)) {
    if (/twitter|facebook|linkedin|instagram|github|reddit/.test(from)) return "social";
    if (
      /discount|sale|promo|deal|offer|coupon|newsletter/.test(h("subject")) ||
      /promo|marketing|offer|sale/.test(from)
    )
      return "promotions";
    if (listId.includes("forum") || /forum|discuss|community/.test(from)) return "forums";
    return "updates";
  }
  return "primary";
}

// apps/web/src/lib/mail/threadActions.ts
//
// Thread / conversation Q-action helpers — batch operations
// (archive, trash, mark read/unread, star/unstar, snooze, label, spam)
// expressed as JMAP `Email/set` patches.
//
// JMAP works on email IDs, not thread IDs. This module bridges that gap:
// the inbox keeps a `threadIndex: Map<threadId, emailIds[]>` populated
// from `Thread/get` responses, and we expand the user-selected thread
// IDs to the underlying email IDs before issuing patches.
//
// References:
//   - RFC 8620 (JMAP core) — recommends ≤500 ops per `Email/set`; we cap
//     at 1000 for safety and chunk larger batches across multiple calls.
//   - RFC 8621 (JMAP for Mail) — `keywords` map drives \Seen / \Flagged /
//     $<label>; `mailboxIds` drives folder membership.
//   - Conventional keyboard mapping: e=archive, #=trash, U=unread, S=star, !=spam.
//
// Pure TS, no runtime deps. Network execution is the caller's job; this
// module only produces typed requests, patches, and confirmation copy.
//
// Created 2026-05-03.

import { labelToKeyword } from "./labels";

// ── Action vocabulary ────────────────────────────────────────────────────────

export type ThreadAction =
  | "archive"
  | "trash"
  | "markRead"
  | "markUnread"
  | "star"
  | "unstar"
  | "snooze"
  | "applyLabel"
  | "removeLabel"
  | "report-spam"
  | "not-spam";

export interface ThreadActionRequest {
  threadIds: string[];
  action: ThreadAction;
}

/** Per-action parameters. Caller passes whichever shape matches `action`. */
export interface ThreadActionParams {
  /** Target mailbox id resolved by caller from `Mailbox/get` (role=archive/trash/junk/inbox). */
  archiveMailboxId?: string;
  trashMailboxId?: string;
  spamMailboxId?: string;
  inboxMailboxId?: string;
  /** Current `mailboxIds` map of each email — needed for `not-spam`/restore flows. */
  preserveMailboxIds?: Record<string, boolean>;
  /** Label name (will be normalized to `$<name>`). */
  label?: string;
  /** ISO 8601 wake time for snooze. */
  snoozeUntilIso?: string;
}

// ── Thread → email expansion ─────────────────────────────────────────────────

/**
 * Expand a list of thread IDs to the union of their constituent email IDs,
 * using a `threadIndex` populated from JMAP `Thread/get` responses.
 *
 * Threads not present in the index are silently skipped — the caller is
 * expected to have hydrated the index for the visible inbox window.
 * Duplicate email IDs are de-duplicated while preserving first-seen order.
 */
export function expandThreadsToEmails(
  threadIds: string[],
  threadIndex: Map<string, string[]>,
): string[] {
  const seen = new Set<string>();
  const out: string[] = [];
  for (const tid of threadIds) {
    const emails = threadIndex.get(tid);
    if (!emails) continue;
    for (const eid of emails) {
      if (seen.has(eid)) continue;
      seen.add(eid);
      out.push(eid);
    }
  }
  return out;
}

// ── JMAP patch builders ──────────────────────────────────────────────────────

/**
 * Build the JMAP `Email/set` patch *body* for a given action. The returned
 * object is the per-email value used in `update[emailId] = patch`.
 *
 * For mailbox moves (archive/trash/spam) the caller must supply the target
 * mailbox id; this helper returns the full `mailboxIds` replacement map
 * scoped to the target mailbox only — folder-membership preservation
 * (e.g. keeping label-mailboxes around on archive) is handled server-side
 * in `server-mailbox-move.ts`.
 */
export function buildJmapPatchForAction(
  action: ThreadAction,
  params: ThreadActionParams = {},
): Record<string, unknown> {
  switch (action) {
    case "archive": {
      if (!params.archiveMailboxId) throw new Error("archiveMailboxId required");
      return { mailboxIds: { [params.archiveMailboxId]: true } };
    }
    case "trash": {
      if (!params.trashMailboxId) throw new Error("trashMailboxId required");
      return { mailboxIds: { [params.trashMailboxId]: true } };
    }
    case "report-spam": {
      if (!params.spamMailboxId) throw new Error("spamMailboxId required");
      return { mailboxIds: { [params.spamMailboxId]: true } };
    }
    case "not-spam": {
      if (!params.inboxMailboxId) throw new Error("inboxMailboxId required");
      return { mailboxIds: { [params.inboxMailboxId]: true } };
    }
    case "markRead":
      return { "keywords/$seen": true };
    case "markUnread":
      return { "keywords/$seen": null };
    case "star":
      return { "keywords/$flagged": true };
    case "unstar":
      return { "keywords/$flagged": null };
    case "snooze": {
      if (!params.snoozeUntilIso) throw new Error("snoozeUntilIso required");
      const sanitized = params.snoozeUntilIso.replace(/[^0-9A-Za-z]/g, "-").toLowerCase();
      return {
        "keywords/$snoozed": true,
        [`keywords/$snooze-until-${sanitized}`]: true,
      };
    }
    case "applyLabel": {
      if (!params.label) throw new Error("label required");
      return { [`keywords/${labelToKeyword(params.label)}`]: true };
    }
    case "removeLabel": {
      if (!params.label) throw new Error("label required");
      return { [`keywords/${labelToKeyword(params.label)}`]: null };
    }
  }
}

// ── Batch sizing ─────────────────────────────────────────────────────────────

export interface BatchValidation {
  ok: boolean;
  reason?: string;
}

/**
 * RFC 8620 §3.6.5 caps `maxObjectsInSet` per-account; common Stalwart
 * defaults are 500. We accept up to 1000 in a single "logical" batch and
 * leave chunking to `chunkBatch()` for the wire-level call.
 */
export function validateBatchSize(emailIds: string[], maxBatch = 1000): BatchValidation {
  if (emailIds.length === 0) {
    return { ok: false, reason: "empty_batch" };
  }
  if (emailIds.length > maxBatch) {
    return { ok: false, reason: `batch_too_large_${emailIds.length}_gt_${maxBatch}` };
  }
  return { ok: true };
}

/**
 * Split a list into fixed-size chunks. Returns `[]` for an empty input.
 * Throws on non-positive `chunkSize` to fail fast on caller bugs.
 */
export function chunkBatch<T>(items: T[], chunkSize: number): T[][] {
  if (chunkSize <= 0) throw new Error("chunkSize must be > 0");
  if (items.length === 0) return [];
  const out: T[][] = [];
  for (let i = 0; i < items.length; i += chunkSize) {
    out.push(items.slice(i, i + chunkSize));
  }
  return out;
}

// ── Confirmation / undo-toast copy ───────────────────────────────────────────

/**
 * Produce the human-readable text for the post-action toast. Uses
 * conventional "Conversation archived. Undo" / "5 conversations marked as
 * read." phrasing. Singular vs plural handled inline.
 */
export function formatActionConfirmation(
  action: ThreadAction,
  threadCount: number,
  emailCount: number,
): string {
  const t = threadCount === 1 ? "Conversation" : `${threadCount} conversations`;
  const m = emailCount === 1 ? "1 message" : `${emailCount} messages`;
  switch (action) {
    case "archive":
      return `${t} archived (${m}).`;
    case "trash":
      return `${t} moved to Trash (${m}).`;
    case "markRead":
      return `${t} marked as read.`;
    case "markUnread":
      return `${t} marked as unread.`;
    case "star":
      return `${t} starred.`;
    case "unstar":
      return `${t} unstarred.`;
    case "snooze":
      return `${t} snoozed (${m}).`;
    case "applyLabel":
      return `Label applied to ${t.toLowerCase()}.`;
    case "removeLabel":
      return `Label removed from ${t.toLowerCase()}.`;
    case "report-spam":
      return `${t} reported as spam.`;
    case "not-spam":
      return `${t} moved back to Inbox.`;
  }
}

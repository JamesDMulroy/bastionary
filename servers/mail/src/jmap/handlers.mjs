// JMAP method handlers (RFC 8621) over the store contract — the method set
// the real Bastionary Mail client speaks. Pure w.r.t. I/O beyond the injected store;
// each returns a JMAP result object for the dispatch envelope. ctx.accountId is the
// authenticated account (resolved from the OIDC token by the server); args.accountId
// is honored when present.
//
// The output model is aligned to what packages/core's JMAPClient expects (see
// packages/core/src/jmap/types.ts): ISO-8601 UTC date strings, keywords/mailboxIds as
// {id:true} maps, RFC 8621 body parts (textBody/htmlBody/bodyValues), Mailbox counts +
// myRights, full Identity. Internal store dates are epoch ms; the ISO boundary lives
// here so the pure query/state cores stay numeric.

import { setErrorFor, acctOf, toIso } from "./common.mjs";
import { toJmapEmail } from "./emailView.mjs";
import { createMailboxHandlers } from "./methods/mailbox.mjs";
import { createMailboxSetHandler } from "./methods/mailboxSet.mjs";
import { createIdentityHandlers } from "./methods/identity.mjs";
import { createVacationResponseHandlers } from "./methods/vacationResponse.mjs";
import { createForwardingHandlers } from "./methods/forwarding.mjs";
import { createEmailHandlers } from "./methods/email.mjs";
import { createSendGate, createSubmissionHandlers } from "./methods/submission.mjs";
import { randomUUID } from "node:crypto";
import { createCalendarHandlers } from "./methods/calendar.mjs";
import { createCalendarEventHandlers } from "./methods/calendarEvent.mjs";
import { applyEmailPatch, contentFromProps, hasContent, normalizeFilter } from "./emailPatch.mjs";

const MAILBOX_RIGHTS = {
  mayReadItems: true, mayAddItems: true, mayRemoveItems: true, maySetSeen: true,
  maySetKeywords: true, mayCreateChild: true, mayRename: true, mayDelete: true, maySubmit: true,
};

// RFC 4865 future-release param the web client stamps on envelope mailFrom.
const HOLD_UNTIL_PARAM = "HOLDUNTIL";

export function createHandlers(store, deps = {}) {
  // Injected so create timestamps + message-ids stay testable/deterministic.
  const now = deps.now ?? (() => Date.now());
  let mid = 0;
  const messageIdDomain = deps.messageIdDomain ?? "localhost";
  const newMessageId = deps.newMessageId ?? (() => `<${now().toString(36)}.${(++mid).toString(36)}@${messageIdDomain}>`);
  // Outbound transport (send({mailFrom,rcptTo,raw})->{code,text}). Absent = the
  // server is not yet wired to a relay (honest failure, not a fake success).
  const transport = deps.transport ?? null;

  // Apply an Email/set-style patch (keyword/mailbox flags + optional full-body
  // content) to one email. Shared by Email/set update + EmailSubmission's
  // onSuccessUpdateEmail. Returns true if the email existed.
  // Stored-blob lookup for attachment validation (null when the store keeps no blobs).
  const blobLookup = (accountId) =>
    typeof store.getBlob === "function" ? (blobId) => store.getBlob(accountId, blobId) : null;

  const applyEmailUpdate = (accountId, id, patch) => {
    const cur = store.getEmails(accountId, [id])[0];
    if (!cur) return false;
    // Resolve content first so a bad attachment changes nothing.
    const content = hasContent(patch) ? contentFromProps(patch, blobLookup(accountId)) : null;
    const next = applyEmailPatch(cur, patch);
    store.setEmailKeywords(accountId, id, next.keywords);
    store.setEmailMailboxes(accountId, id, next.mailboxIds);
    if (content) store.updateEmailContent(accountId, id, content);
    return true;
  };

  // Per-mailbox email/thread counts, computed from the account's live emails.
  const mailboxCounts = (accountId) => {
    const ids = store.queryEmailIds(accountId, {}).ids;
    const emails = store.getEmails(accountId, ids);
    const counts = new Map(); // mbId -> {total, unread, threads:Set, unreadThreads:Set}
    const bump = (mb) => {
      if (!counts.has(mb)) counts.set(mb, { total: 0, unread: 0, threads: new Set(), unreadThreads: new Set() });
      return counts.get(mb);
    };
    for (const e of emails) {
      const seen = (e.keywords ?? []).includes("$seen");
      for (const mb of e.mailboxIds ?? []) {
        const c = bump(mb);
        c.total += 1;
        c.threads.add(e.threadId);
        if (!seen) { c.unread += 1; c.unreadThreads.add(e.threadId); }
      }
    }
    return counts;
  };

  const calendarShared = { newUid: deps.newUid ?? (() => randomUUID()) };
  // Only event writes mail people (iMIP); calendar writes never do.
  // One outbound budget for sent mail and calendar invitations alike.
  const sendGate = createSendGate(deps.sendLimits ?? null, () => (now ? now() : Date.now()));
  const calendarEventShared = { ...calendarShared, transport, now, sendGate };

  return {
    "Core/echo": (args) => args,

    ...createMailboxHandlers(store, { mailboxCounts, MAILBOX_RIGHTS }),

    ...createMailboxSetHandler(store, { MAILBOX_RIGHTS }),

    ...createIdentityHandlers(store, { now }),

    ...createVacationResponseHandlers(store),

    ...createForwardingHandlers(store, { transport, now }),

    ...createEmailHandlers(store, { applyEmailUpdate, blobLookup, newMessageId, now, quotaBytes: deps.quotaBytes ?? 0 }),

    ...createSubmissionHandlers(store, { transport, applyEmailUpdate, newMessageId, now, HOLD_UNTIL_PARAM, sendLimits: deps.sendLimits ?? null, sendGate }),

    ...createCalendarHandlers(store, calendarShared),

    ...createCalendarEventHandlers(store, calendarEventShared),
  };
}

export { toJmapEmail, normalizeFilter };

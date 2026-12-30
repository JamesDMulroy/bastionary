// JMAP Email/get, Email/query, Email/changes, Email/set + Thread/get (RFC 8621 §4, §3).

import { jmapError } from "../dispatch.mjs";
import { acctOf } from "../common.mjs";
import { toJmapEmail } from "../emailView.mjs";
import { applyEmailPatch, contentFromProps, normalizeFilter, InvalidAttachmentError } from "../emailPatch.mjs";
import { wouldExceedQuota, noteUsage } from "../../store/quota.mjs";

export function createEmailHandlers(store, shared) {
  const { applyEmailUpdate, blobLookup = () => null, newMessageId, now, quotaBytes = 0 } = shared;
  const setError = (err) => {
    if (err instanceof InvalidAttachmentError) return { type: "invalidProperties", properties: err.properties, description: err.message };
    if (err?.overQuota) return { type: "overQuota", description: "The account is over its storage quota." };
    return { type: "serverFail" };
  };
  // RFC 8620 §5.3 SetError overQuota: a new draft may not take the account past its quota.
  const assertRoom = (accountId, props) => {
    if (!quotaBytes) return;
    const incoming = Buffer.byteLength(JSON.stringify(props ?? {}), "utf8");
    if (wouldExceedQuota(store, accountId, quotaBytes, incoming)) {
      throw Object.assign(new Error("over quota"), { overQuota: true });
    }
    noteUsage(store, accountId, incoming);
  };
  return {
    "Email/get": (args, ctx) => {
      const accountId = acctOf(args, ctx);
      const ids = Array.isArray(args.ids) ? args.ids : [];
      const recs = store.getEmails(accountId, ids);
      const found = new Set(recs.map((e) => e.id));
      const opts = {
        properties: args.properties,
        fetchTextBodyValues: args.fetchTextBodyValues,
        fetchHTMLBodyValues: args.fetchHTMLBodyValues,
      };
      return {
        accountId,
        state: store.stateOf(accountId, "Email"),
        list: recs.map((e) => toJmapEmail(e, opts)),
        notFound: ids.filter((id) => !found.has(id)),
      };
    },

    "Email/query": (args, ctx) => {
      const accountId = acctOf(args, ctx);
      const { ids, total, position } = store.queryEmailIds(accountId, {
        filter: normalizeFilter(args.filter),
        sort: args.sort,
        position: args.position,
        limit: args.limit,
      });
      return {
        accountId,
        queryState: store.stateOf(accountId, "Email"),
        canCalculateChanges: false,
        position,
        total,
        ids,
      };
    },

    "Email/changes": (args, ctx) => {
      const accountId = acctOf(args, ctx);
      const oldState = args.sinceState;
      const delta = store.changesSince(accountId, "Email", oldState, args.maxChanges);
      if (delta === null) throw jmapError("cannotCalculateChanges");
      return {
        accountId,
        oldState,
        newState: delta.newState,
        hasMoreChanges: delta.hasMoreChanges,
        created: delta.created,
        updated: delta.updated,
        destroyed: delta.destroyed,
      };
    },

    "Email/set": (args, ctx) => {
      const accountId = acctOf(args, ctx);
      const oldState = store.stateOf(accountId, "Email");
      if (args.ifInState != null && args.ifInState !== oldState) throw jmapError("stateMismatch");

      const created = {};
      const notCreated = {};
      const updated = {};
      const notUpdated = {};
      const destroyed = [];
      const notDestroyed = {};

      // create — compose a new message (draft) from an EmailSetCreate.
      for (const [creationId, props] of Object.entries(args.create ?? {})) {
        try {
          assertRoom(accountId, props);
          const patch = applyEmailPatch({ keywords: [], mailboxIds: [] }, props);
          const content = contentFromProps(props, blobLookup(accountId));
          const ts = now();
          const rec = store.createEmail(accountId, {
            mailboxIds: patch.mailboxIds,
            keywords: patch.keywords,
            ...content,
            messageId: content.messageId ?? newMessageId(),
            receivedAt: content.receivedAt ?? ts,
            sentAt: content.sentAt ?? ts,
          });
          created[creationId] = { id: rec.id, blobId: rec.blobId ?? `${rec.id}-raw`, threadId: rec.threadId, size: rec.size ?? 0 };
        } catch (err) {
          notCreated[creationId] = setError(err);
        }
      }

      // update — keyword/mailbox flag change and/or full-body edit (draft autosave).
      for (const [id, patch] of Object.entries(args.update ?? {})) {
        try {
          if (applyEmailUpdate(accountId, id, patch)) updated[id] = null;
          else notUpdated[id] = { type: "notFound" };
        } catch (err) {
          notUpdated[id] = setError(err);
        }
      }

      for (const id of args.destroy ?? []) {
        if (store.destroyEmail(accountId, id)) destroyed.push(id);
        else notDestroyed[id] = { type: "notFound" };
      }

      return {
        accountId,
        oldState,
        newState: store.stateOf(accountId, "Email"),
        created: Object.keys(created).length ? created : null,
        updated,
        destroyed,
        notCreated: Object.keys(notCreated).length ? notCreated : null,
        notUpdated,
        notDestroyed,
      };
    },

    "Thread/get": (args, ctx) => {
      const accountId = acctOf(args, ctx);
      const ids = Array.isArray(args.ids) ? args.ids : [];
      const all = store.getEmails(accountId, store.queryEmailIds(accountId, {}).ids);
      const byThread = new Map();
      for (const e of all) {
        if (!byThread.has(e.threadId)) byThread.set(e.threadId, []);
        byThread.get(e.threadId).push(e);
      }
      const list = [];
      const found = new Set();
      for (const tid of ids) {
        const emails = byThread.get(tid);
        if (!emails) continue;
        found.add(tid);
        emails.sort((a, b) => a.receivedAt - b.receivedAt || (a.id < b.id ? -1 : 1));
        list.push({ id: tid, emailIds: emails.map((e) => e.id) });
      }
      return {
        accountId,
        state: store.stateOf(accountId, "Thread"),
        list,
        notFound: ids.filter((id) => !found.has(id)),
      };
    },
  };
}

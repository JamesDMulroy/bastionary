// JMAP Mailbox/set (RFC 8621 §2.5).

import { jmapError } from "../dispatch.mjs";
import { setErrorFor, acctOf } from "../common.mjs";

export function createMailboxSetHandler(store, { MAILBOX_RIGHTS }) {
  return {
    // Create / rename / re-parent / destroy user folders (RFC 8621 §2.5). Role
    // mailboxes (inbox/sent/drafts/trash/archive/junk) are system-owned: they may
    // not be renamed, re-parented, or destroyed. Destroy fails-closed unless the
    // mailbox is childless AND either empty or onDestroyRemoveEmails:true. With
    // that flag the store removes the destroyed mailbox id from every holding
    // email (destroying any email thereby left in no mailbox) so nothing dangles.
    "Mailbox/set": (args, ctx) => {
      const accountId = acctOf(args, ctx);
      const oldState = store.stateOf(accountId, "Mailbox");
      if (args.ifInState != null && args.ifInState !== oldState) throw jmapError("stateMismatch");

      const created = {};
      const notCreated = {};
      const updated = {};
      const notUpdated = {};
      const destroyed = [];
      const notDestroyed = {};

      const nameTaken = (name, parentId, exceptId = null) =>
        store
          .listMailboxes(accountId)
          .some(
            (m) =>
              m.id !== exceptId &&
              (m.parentId ?? null) === (parentId ?? null) &&
              typeof m.name === "string" &&
              m.name.toLowerCase() === name.toLowerCase(),
          );

      for (const [creationId, props] of Object.entries(args.create ?? {})) {
        const name = typeof props?.name === "string" ? props.name.trim() : "";
        if (!name) { notCreated[creationId] = { type: "invalidProperties", properties: ["name"] }; continue; }
        // Clients may not mint role mailboxes; roles are provisioned by the server.
        if (props.role != null) { notCreated[creationId] = { type: "invalidProperties", properties: ["role"] }; continue; }
        const parentId = typeof props.parentId === "string" && props.parentId.length ? props.parentId : null;
        if (parentId && !store.getMailbox(accountId, parentId)) {
          notCreated[creationId] = { type: "invalidProperties", properties: ["parentId"], detail: "parent not found" };
          continue;
        }
        if (nameTaken(name, parentId)) {
          notCreated[creationId] = { type: "invalidProperties", properties: ["name"], detail: "a sibling mailbox already has this name" };
          continue;
        }
        const mb = store.createMailbox(accountId, { name, role: null, parentId });
        created[creationId] = {
          id: mb.id,
          totalEmails: 0, unreadEmails: 0, totalThreads: 0, unreadThreads: 0,
          isSubscribed: true, myRights: { ...MAILBOX_RIGHTS },
        };
      }

      for (const [id, patch] of Object.entries(args.update ?? {})) {
        const mb = store.getMailbox(accountId, id);
        if (!mb) { notUpdated[id] = { type: "notFound" }; continue; }
        if (mb.role != null) { notUpdated[id] = { type: "forbidden", detail: "system mailbox" }; continue; }
        const next = {};
        if (patch.role !== undefined) { notUpdated[id] = { type: "invalidProperties", properties: ["role"] }; continue; }
        if (patch.name !== undefined) {
          const name = typeof patch.name === "string" ? patch.name.trim() : "";
          if (!name) { notUpdated[id] = { type: "invalidProperties", properties: ["name"] }; continue; }
          next.name = name;
        }
        let parentForCheck = mb.parentId ?? null;
        if (patch.parentId !== undefined) {
          const parentId = patch.parentId === null ? null : (typeof patch.parentId === "string" && patch.parentId.length ? patch.parentId : undefined);
          if (parentId === undefined) { notUpdated[id] = { type: "invalidProperties", properties: ["parentId"] }; continue; }
          if (parentId === id) { notUpdated[id] = { type: "invalidProperties", properties: ["parentId"], detail: "cannot parent a mailbox to itself" }; continue; }
          if (parentId && !store.getMailbox(accountId, parentId)) { notUpdated[id] = { type: "invalidProperties", properties: ["parentId"], detail: "parent not found" }; continue; }
          // Reject cycles: the new parent must not be a descendant of this mailbox.
          let cursor = parentId;
          let cyclic = false;
          const guard = new Set();
          while (cursor) {
            if (cursor === id) { cyclic = true; break; }
            if (guard.has(cursor)) break;
            guard.add(cursor);
            cursor = store.getMailbox(accountId, cursor)?.parentId ?? null;
          }
          if (cyclic) { notUpdated[id] = { type: "invalidProperties", properties: ["parentId"], detail: "would create a cycle" }; continue; }
          next.parentId = parentId;
          parentForCheck = parentId;
        }
        const nameForCheck = next.name ?? mb.name;
        if (nameTaken(nameForCheck, parentForCheck, id)) { notUpdated[id] = { type: "invalidProperties", properties: ["name"], detail: "a sibling mailbox already has this name" }; continue; }
        try {
          if (store.updateMailbox(accountId, id, next)) updated[id] = null;
          else notUpdated[id] = { type: "notFound" };
        } catch (err) {
          const se = setErrorFor(err);
          if (!se) throw err;
          notUpdated[id] = se;
        }
      }

      const removeEmails = args.onDestroyRemoveEmails === true;
      for (const id of args.destroy ?? []) {
        const mb = store.getMailbox(accountId, id);
        if (!mb) { notDestroyed[id] = { type: "notFound" }; continue; }
        if (mb.role != null) { notDestroyed[id] = { type: "forbidden", detail: "system mailbox" }; continue; }
        const usage = store.mailboxUsage(accountId, id);
        if (usage.children > 0) { notDestroyed[id] = { type: "mailboxHasChild" }; continue; }
        if (usage.emails > 0 && !removeEmails) { notDestroyed[id] = { type: "mailboxHasEmail" }; continue; }
        // The store applies the RFC 8621 §2.5 email handling atomically when
        // removeEmails is true (removes the id from every holding email, and
        // destroys any email left in no mailbox) so no email dangles.
        try {
          if (store.destroyMailbox(accountId, id, { removeEmails })) destroyed.push(id);
          else notDestroyed[id] = { type: "notFound" };
        } catch (err) {
          const se = setErrorFor(err);
          if (!se) throw err;
          notDestroyed[id] = se;
        }
      }

      return {
        accountId,
        oldState,
        newState: store.stateOf(accountId, "Mailbox"),
        created: Object.keys(created).length ? created : null,
        updated: Object.keys(updated).length ? updated : null,
        destroyed: destroyed.length ? destroyed : null,
        notCreated: Object.keys(notCreated).length ? notCreated : null,
        notUpdated: Object.keys(notUpdated).length ? notUpdated : null,
        notDestroyed: Object.keys(notDestroyed).length ? notDestroyed : null,
      };
    },
  };
}

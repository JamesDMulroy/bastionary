// JMAP Identity/get + Identity/set (RFC 8621 §6).

import { jmapError } from "../dispatch.mjs";
import { acctOf } from "../common.mjs";

export function createIdentityHandlers(store, shared = {}) {
  return {
    "Identity/get": (args, ctx) => {
      const accountId = acctOf(args, ctx);
      const all = store.listIdentities(accountId);
      const wanted = args.ids == null ? all : all.filter((i) => args.ids.includes(i.id));
      const found = new Set(wanted.map((i) => i.id));
      const list = wanted.map((i) => ({
        id: i.id,
        name: i.name ?? "",
        email: i.email,
        replyTo: i.replyTo ?? null,
        bcc: i.bcc ?? null,
        textSignature: i.textSignature ?? "",
        htmlSignature: i.htmlSignature ?? "",
        mayDelete: i.mayDelete ?? true,
      }));
      const notFound = args.ids == null ? [] : args.ids.filter((id) => !found.has(id));
      return { accountId, state: store.stateOf(accountId, "Identity"), list, notFound };
    },

    // Update mutable Identity fields (RFC 8621 §6) — the web client uses this to
    // persist per-identity text/html signatures server-side (cross-device source
    // of truth). Account-scoped via acctOf; an identity id not owned by the token's
    // account lands in notUpdated:{notFound} (never touches another account).
    // create/destroy: the server provisions identities from account addresses, so
    // client-driven create is rejected (invalidProperties) and only mayDelete:true
    // identities may be destroyed. Fail-closed: unknown ids never mutate anything.
    "Identity/set": (args, ctx) => {
      const accountId = acctOf(args, ctx);
      const oldState = store.stateOf(accountId, "Identity");
      if (args.ifInState != null && args.ifInState !== oldState) throw jmapError("stateMismatch");

      // Immutable per RFC 8621 §6.1: id, email, mayDelete. name/replyTo/bcc/
      // textSignature/htmlSignature are the writable set.
      const IMMUTABLE = ["id", "email", "mayDelete"];
      const created = {};
      const notCreated = {};
      const updated = {};
      const notUpdated = {};
      const destroyed = [];
      const notDestroyed = {};

      // Clients may not mint identities; addresses are provisioned by the server.
      for (const creationId of Object.keys(args.create ?? {})) {
        notCreated[creationId] = { type: "forbidden", detail: "identities are provisioned by the server" };
      }

      for (const [id, patch] of Object.entries(args.update ?? {})) {
        const cur = store.getIdentity(accountId, id);
        if (!cur) { notUpdated[id] = { type: "notFound" }; continue; }
        const badProp = Object.keys(patch ?? {}).find((k) => IMMUTABLE.includes(k));
        if (badProp) { notUpdated[id] = { type: "invalidProperties", properties: [badProp] }; continue; }
        if (store.updateIdentity(accountId, id, patch ?? {})) updated[id] = null;
        else notUpdated[id] = { type: "notFound" };
      }

      for (const id of args.destroy ?? []) {
        const cur = store.getIdentity(accountId, id);
        if (!cur) { notDestroyed[id] = { type: "notFound" }; continue; }
        // No store destroy for identities yet (they mirror account addresses);
        // fail-closed rather than silently succeed.
        notDestroyed[id] = { type: "forbidden", detail: "identity cannot be destroyed" };
      }

      return {
        accountId,
        oldState,
        newState: store.stateOf(accountId, "Identity"),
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

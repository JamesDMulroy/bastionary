// JMAP VacationResponse/get + VacationResponse/set (RFC 8621 §8): the account's
// out-of-office reply. There is exactly one object, id "singleton"; it can be
// read and updated but never created or destroyed.

import { jmapError } from "../dispatch.mjs";
import { acctOf } from "../common.mjs";

const ID = "singleton";
const UTC_DATE = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,3})?Z$/;
const MAX_SUBJECT = 998;
const MAX_BODY = 256 * 1024;

const isDate = (v) => v === null || (typeof v === "string" && UTC_DATE.test(v) && Number.isFinite(Date.parse(v)));
const isText = (max) => (v) => v === null || (typeof v === "string" && v.length <= max);

const WRITABLE = {
  isEnabled: (v) => typeof v === "boolean",
  fromDate: isDate,
  toDate: isDate,
  subject: isText(MAX_SUBJECT),
  textBody: isText(MAX_BODY),
  htmlBody: isText(MAX_BODY),
};

function invalidProps(patch) {
  const bad = [];
  for (const [key, value] of Object.entries(patch ?? {})) {
    if (key === "id") { if (value !== ID) bad.push(key); continue; }
    const check = WRITABLE[key];
    if (!check || !check(value)) bad.push(key);
  }
  return bad;
}

export function createVacationResponseHandlers(store) {
  return {
    "VacationResponse/get": (args, ctx) => {
      const accountId = acctOf(args, ctx);
      const full = { id: ID, ...store.getVacationResponse(accountId) };
      const wanted = args.ids == null || args.ids.includes(ID);
      let item = full;
      if (Array.isArray(args.properties)) {
        item = { id: ID };
        for (const p of args.properties) if (p in full) item[p] = full[p];
      }
      return {
        accountId,
        state: store.stateOf(accountId, "VacationResponse"),
        list: wanted ? [item] : [],
        notFound: args.ids == null ? [] : args.ids.filter((id) => id !== ID),
      };
    },

    "VacationResponse/set": (args, ctx) => {
      const accountId = acctOf(args, ctx);
      const oldState = store.stateOf(accountId, "VacationResponse");
      if (args.ifInState != null && args.ifInState !== oldState) throw jmapError("stateMismatch");

      const notCreated = {};
      for (const creationId of Object.keys(args.create ?? {})) {
        notCreated[creationId] = { type: "singleton", description: "the vacation response always exists; update it" };
      }
      const notDestroyed = {};
      for (const id of args.destroy ?? []) {
        notDestroyed[id] = { type: "singleton", description: "the vacation response cannot be destroyed" };
      }

      const updated = {};
      const notUpdated = {};
      for (const [id, patch] of Object.entries(args.update ?? {})) {
        if (id !== ID) { notUpdated[id] = { type: "notFound" }; continue; }
        const bad = invalidProps(patch);
        if (bad.length) { notUpdated[id] = { type: "invalidProperties", properties: bad }; continue; }
        const { id: _ignored, ...changes } = patch ?? {};
        store.setVacationResponse(accountId, { ...store.getVacationResponse(accountId), ...changes });
        updated[id] = null;
      }

      return {
        accountId,
        oldState,
        newState: store.stateOf(accountId, "VacationResponse"),
        created: {},
        notCreated,
        updated,
        notUpdated,
        destroyed: [],
        notDestroyed,
      };
    },
  };
}

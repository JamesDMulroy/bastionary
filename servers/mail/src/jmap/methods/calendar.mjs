// JMAP Calendar methods: Calendar/get, Calendar/changes, Calendar/set.

import { jmapError } from "../dispatch.mjs";
import { acctOf } from "../common.mjs";
import { toJmapCalendar } from "../calendarView.mjs";

const WRITABLE = ["name", "color", "isDefault", "timeZone"];

function validFields(obj, requireName) {
  if (!obj || typeof obj !== "object" || Array.isArray(obj)) return false;
  if (requireName && typeof obj.name !== "string") return false;
  if (obj.name !== undefined && typeof obj.name !== "string") return false;
  if (obj.color != null && typeof obj.color !== "string") return false;
  if (obj.timeZone != null && typeof obj.timeZone !== "string") return false;
  if (obj.isDefault !== undefined && typeof obj.isDefault !== "boolean") return false;
  return true;
}

function pickWritable(obj) {
  const out = {};
  for (const k of WRITABLE) if (obj[k] !== undefined) out[k] = obj[k];
  return out;
}

export function createCalendarHandlers(store, shared) {
  return {
    "Calendar/get": (args, ctx) => {
      const accountId = acctOf(args, ctx);
      const all = store.listCalendars(accountId);
      const wanted = args.ids == null ? all : all.filter((c) => args.ids.includes(c.id));
      const found = new Set(wanted.map((c) => c.id));
      return {
        accountId,
        state: store.stateOf(accountId, "Calendar"),
        list: wanted.map(toJmapCalendar),
        notFound: args.ids == null ? [] : args.ids.filter((id) => !found.has(id)),
      };
    },

    "Calendar/changes": (args, ctx) => {
      const accountId = acctOf(args, ctx);
      const oldState = args.sinceState;
      const delta = store.changesSince(accountId, "Calendar", oldState, args.maxChanges);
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

    "Calendar/set": (args, ctx) => {
      const accountId = acctOf(args, ctx);
      const oldState = store.stateOf(accountId, "Calendar");
      if (args.ifInState != null && args.ifInState !== oldState) throw jmapError("stateMismatch");

      const created = {};
      const notCreated = {};
      const updated = {};
      const notUpdated = {};
      const destroyed = [];
      const notDestroyed = {};

      for (const [cid, obj] of Object.entries(args.create ?? {})) {
        if (!validFields(obj, true)) {
          notCreated[cid] = { type: "invalidProperties" };
          continue;
        }
        const cal = store.createCalendar(accountId, pickWritable(obj));
        created[cid] = toJmapCalendar(cal);
      }

      for (const [id, patch] of Object.entries(args.update ?? {})) {
        if (!store.getCalendar(accountId, id)) {
          notUpdated[id] = { type: "notFound" };
          continue;
        }
        if (!validFields(patch, false)) {
          notUpdated[id] = { type: "invalidProperties" };
          continue;
        }
        store.updateCalendar(accountId, id, pickWritable(patch));
        updated[id] = null;
      }

      for (const id of args.destroy ?? []) {
        if (store.destroyCalendar(accountId, id)) destroyed.push(id);
        else notDestroyed[id] = { type: "notFound" };
      }

      return {
        accountId,
        oldState,
        newState: store.stateOf(accountId, "Calendar"),
        created,
        notCreated,
        updated,
        notUpdated,
        destroyed,
        notDestroyed,
      };
    },
  };
}

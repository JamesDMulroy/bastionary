// JMAP CalendarEvent/get, /query, /set, /changes (JMAP Calendars).

import { jmapError } from "../dispatch.mjs";
import { acctOf, toIso } from "../common.mjs";
import { normalizeEventFilter } from "../calendarFilter.mjs";
import { eventFromCreate, toJmapEvent } from "../calendarView.mjs";

const TYPE = "CalendarEvent";
const nonEmpty = (o) => (Object.keys(o).length ? o : null);

function queryFilter(raw) {
  let f;
  try {
    f = normalizeEventFilter(raw);
  } catch (err) {
    throw jmapError(String(err.message).startsWith("unsupportedFilter") ? "unsupportedFilter" : "invalidArguments");
  }
  // The store parses ISO strings, normalizeEventFilter yields epoch ms.
  return { calendarIds: f.calendarIds, after: toIso(f.after) ?? undefined, before: toIso(f.before) ?? undefined };
}

function createOne(store, accountId, props, shared) {
  try {
    const rec = store.createEvent(accountId, eventFromCreate(props ?? {}, shared));
    return { ok: { id: rec.id } };
  } catch (err) {
    const msg = String(err.message);
    const prop = msg.startsWith("invalidProperties:") ? msg.split(":")[1].trim() : "calendarId";
    return { err: { type: "invalidProperties", properties: [prop] } };
  }
}

export function createCalendarEventHandlers(store, shared) {
  return {
    "CalendarEvent/get": (args, ctx) => {
      const accountId = acctOf(args, ctx);
      const ids = Array.isArray(args.ids) ? args.ids : [];
      const recs = store.getEvents(accountId, ids);
      const found = new Set(recs.map((e) => e.id));
      return {
        accountId,
        state: store.stateOf(accountId, TYPE),
        list: recs.map((e) => toJmapEvent(e, args.properties)),
        notFound: ids.filter((id) => !found.has(id)),
      };
    },

    "CalendarEvent/query": (args, ctx) => {
      const accountId = acctOf(args, ctx);
      const all = store.queryEventIds(accountId, queryFilter(args.filter)).ids;
      const position = Math.max(0, Number.isInteger(args.position) ? args.position : 0);
      const end = Number.isInteger(args.limit) && args.limit >= 0 ? position + args.limit : undefined;
      const res = {
        accountId,
        queryState: store.stateOf(accountId, TYPE),
        canCalculateChanges: false,
        position,
        ids: all.slice(position, end),
      };
      if (args.calculateTotal) res.total = all.length;
      return res;
    },

    "CalendarEvent/changes": (args, ctx) => {
      const accountId = acctOf(args, ctx);
      const delta = store.changesSince(accountId, TYPE, args.sinceState, args.maxChanges);
      if (delta === null) throw jmapError("cannotCalculateChanges");
      return { accountId, oldState: args.sinceState, ...delta };
    },

    "CalendarEvent/set": (args, ctx) => {
      const accountId = acctOf(args, ctx);
      const oldState = store.stateOf(accountId, TYPE);
      if (args.ifInState != null && args.ifInState !== oldState) throw jmapError("stateMismatch");
      const created = {};
      const notCreated = {};
      const updated = {};
      const notUpdated = {};
      const destroyed = [];
      const notDestroyed = {};
      for (const [cid, props] of Object.entries(args.create ?? {})) {
        const r = createOne(store, accountId, props, shared);
        if (r.ok) created[cid] = r.ok;
        else notCreated[cid] = r.err;
      }
      for (const [id, patch] of Object.entries(args.update ?? {})) {
        if (store.updateEvent(accountId, id, patch)) updated[id] = null;
        else notUpdated[id] = { type: "notFound" };
      }
      for (const id of args.destroy ?? []) {
        if (store.destroyEvent(accountId, id)) destroyed.push(id);
        else notDestroyed[id] = { type: "notFound" };
      }
      return {
        accountId,
        oldState,
        newState: store.stateOf(accountId, TYPE),
        created: nonEmpty(created),
        updated,
        destroyed,
        notCreated: nonEmpty(notCreated),
        notUpdated,
        notDestroyed,
      };
    },
  };
}

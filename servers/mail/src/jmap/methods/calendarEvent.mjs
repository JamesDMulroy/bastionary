// JMAP CalendarEvent/get, /query, /set, /changes (JMAP Calendars).

import { jmapError } from "../dispatch.mjs";
import { acctOf, toIso } from "../common.mjs";
import { normalizeEventFilter } from "../calendarFilter.mjs";
import { eventFromCreate, toJmapEvent } from "../calendarView.mjs";
import { buildSchedulingMail, schedulingPlan } from "../../calendar/schedule.mjs";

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

// The account's own addresses: its login address and every sending identity.
function ownAddresses(store, accountId) {
  const account = store.getAccount?.(accountId);
  const identities = store.listIdentities?.(accountId) ?? [];
  return new Set([account?.email, ...identities.map((i) => i.email)].filter(Boolean).map((a) => String(a).trim().toLowerCase()));
}

/**
 * shared: { newUid, transport?, now?, sendGate? }. sendGate is the same outbound
 * budget EmailSubmission uses, so invitations cannot bypass the send limits. With a transport, a set call that passes
 * sendSchedulingMessages: true mails invitations, updates, cancellations and
 * replies to the other people on the event (JMAP Calendars, iMIP). The event is
 * saved even when a mail is not sent; the set response then lists it under
 * notScheduled: { [id]: { type: "rateLimit" | "sendFailed", method, description } }.
 */
export function createCalendarEventHandlers(store, shared) {
  const now = shared.now ?? (() => Date.now());
  const schedule = async (accountId, before, after, id) => {
    if (!shared.transport) return null;
    const plan = schedulingPlan(before, after, ownAddresses(store, accountId));
    if (plan.sequence != null && after) store.updateEvent(accountId, id, { sequence: plan.sequence });
    let unsent = null;
    for (const m of plan.messages) {
      const refusal = shared.sendGate?.(accountId, m.to.length);
      if (refusal) {
        console.error(`[calendar] ${m.method} for ${id} not sent: ${refusal}`);
        unsent ??= { type: "rateLimit", method: m.method, description: String(refusal) };
        continue;
      }
      try {
        await shared.transport.send(buildSchedulingMail(m, { now: now() }));
      } catch (err) {
        // The event is saved either way; a failed send must not undo it.
        console.error(`[calendar] ${m.method} for ${id} not sent: ${err?.message ?? err}`);
        // The detail (relay host, address) stays in the server log.
        unsent ??= { type: "sendFailed", method: m.method, description: "The mail server could not send the invitation." };
      }
    }
    return unsent;
  };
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

    "CalendarEvent/set": async (args, ctx) => {
      const accountId = acctOf(args, ctx);
      const oldState = store.stateOf(accountId, TYPE);
      if (args.ifInState != null && args.ifInState !== oldState) throw jmapError("stateMismatch");
      const created = {};
      const notCreated = {};
      const updated = {};
      const notUpdated = {};
      const destroyed = [];
      const notDestroyed = {};
      const sends = []; // [before, after, id] for scheduling, after the writes
      const mail = args.sendSchedulingMessages === true && !!shared.transport;
      const one = (id) => store.getEvents(accountId, [id])[0] ?? null;
      for (const [cid, props] of Object.entries(args.create ?? {})) {
        const r = createOne(store, accountId, props, shared);
        if (r.ok) {
          created[cid] = r.ok;
          if (mail) sends.push([null, one(r.ok.id), r.ok.id]);
        } else notCreated[cid] = r.err;
      }
      for (const [id, patch] of Object.entries(args.update ?? {})) {
        // A JMAP edit makes the saved CalDAV text stale: drop it so it is rebuilt.
        const { ics: _ignored, davName: _name, ...fields } = patch ?? {};
        const before = mail ? one(id) : null;
        if (store.updateEvent(accountId, id, { ...fields, ics: null })) {
          updated[id] = null;
          if (before) sends.push([before, one(id), id]);
        } else notUpdated[id] = { type: "notFound" };
      }
      for (const id of args.destroy ?? []) {
        const before = mail ? one(id) : null;
        if (store.destroyEvent(accountId, id)) {
          destroyed.push(id);
          if (before) sends.push([before, null, id]);
        } else notDestroyed[id] = { type: "notFound" };
      }
      const notScheduled = {};
      for (const [before, after, id] of sends) {
        const unsent = await schedule(accountId, before, after, id);
        if (unsent) notScheduled[id] = unsent;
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
        ...(Object.keys(notScheduled).length ? { notScheduled } : {}),
      };
    },
  };
}

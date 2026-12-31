// iMIP (RFC 6047): apply a calendar object that arrived by mail to the
// recipient's calendar. REQUEST / PUBLISH create or update, CANCEL cancels,
// REPLY records an attendee's answer. A VEVENT with RECURRENCE-ID changes one
// occurrence of a series and never replaces the series itself.
//
// Who may change what (anyone can put any ORGANIZER in an attachment):
// - a new event is taken only from its own organizer (sender = ORGANIZER);
// - an update or cancel only from the organizer stored on the event;
// - a REPLY changes only the replying attendee's own answer.
// The sender is the message's From address; delivery skips junk and DMARC fails.

import { eventFieldsFromParsed, groupByUid, overridePatch, sequenceOf, validAttendees } from "./eventFields.mjs";

const IGNORED = Object.freeze({ action: "ignored" });

function findByUid(store, accountId, uid) {
  const { ids } = store.queryEventIds(accountId, {});
  return store.getEvents(accountId, ids).find((e) => e && e.uid === uid);
}

function defaultCalendarId(store, accountId) {
  const calendars = store.listCalendars(accountId);
  const chosen = calendars.find((c) => c.isDefault) ?? calendars[0];
  if (chosen) return chosen.id;
  return store.createCalendar(accountId, { name: "Personal", isDefault: true }).id;
}

const lower = (v) => (typeof v === "string" ? v.trim().toLowerCase() : "");

function storedOrganizer(existing) {
  const owner = Object.values(existing.participants ?? {}).find((p) => p?.roles?.owner);
  return lower(owner?.email);
}

function applyReply(store, accountId, existing, ev, sender) {
  const participants = { ...existing.participants };
  let changed = false;
  for (const a of validAttendees(ev)) {
    const email = a.email.toLowerCase();
    if (email !== sender) continue;
    const key = Object.keys(participants).find((k) => String(participants[k]?.email).toLowerCase() === email);
    if (!key || typeof a.partstat !== "string") continue;
    participants[key] = { ...participants[key], participationStatus: a.partstat.toLowerCase() };
    changed = true;
  }
  if (!changed) return IGNORED;
  store.updateEvent(accountId, existing.id, { participants });
  return { action: "replied", eventId: existing.id };
}

const validStart = (ev) => typeof ev.start === "string" && !Number.isNaN(Date.parse(ev.start));

// One occurrence of a series changed or was cancelled (a VEVENT with
// RECURRENCE-ID and no master in this message).
function applyInstance(store, accountId, method, existing, inst) {
  const patch = method === "CANCEL" ? { excluded: true } : overridePatch(inst);
  const overrides = { ...(existing.recurrenceOverrides ?? {}), [inst.recurrenceId]: patch };
  const sequence = Math.max(sequenceOf(inst), existing.sequence ?? 0);
  store.updateEvent(accountId, existing.id, { recurrenceOverrides: overrides, sequence, ics: null });
  return { action: method === "CANCEL" ? "cancelled-occurrence" : "updated-occurrence", eventId: existing.id };
}

function applyGroup(store, accountId, method, uid, { master, instances }, sender) {
  const existing = findByUid(store, accountId, uid);
  const ev = master ?? instances[0];
  if (method === "REPLY") return existing ? applyReply(store, accountId, existing, ev, sender) : IGNORED;
  if (method !== "CANCEL" && method !== "REQUEST" && method !== "PUBLISH") return IGNORED;
  const organizer = existing ? storedOrganizer(existing) : lower(ev.organizer?.email);
  if (!organizer || organizer !== sender) return IGNORED;

  if (!master) {
    // Only RECURRENCE-ID instances arrived.
    if (existing && existing.recurrenceRules) {
      let result = IGNORED;
      for (const inst of instances) {
        result = applyInstance(store, accountId, method, findByUid(store, accountId, uid), inst);
      }
      return result;
    }
    // No series known here: treat the instance as a plain event below.
  }

  const sequence = sequenceOf(ev);
  if (method === "CANCEL") {
    if (!existing) return IGNORED;
    const next = Math.max(sequence, existing.sequence ?? 0);
    store.updateEvent(accountId, existing.id, { status: "cancelled", sequence: next });
    return { action: "cancelled", eventId: existing.id };
  }
  if (!validStart(ev)) return IGNORED;
  const fields = master ? eventFieldsFromParsed(master, instances) : eventFieldsFromParsed({ ...ev, recurrenceId: null });
  if (!existing) {
    const created = store.createEvent(accountId, {
      ...fields, uid, calendarId: defaultCalendarId(store, accountId), status: "tentative",
    });
    return { action: "created", eventId: created.id };
  }
  if (sequence <= (existing.sequence ?? 0)) return IGNORED;
  store.updateEvent(accountId, existing.id, { ...fields, ics: null });
  return { action: "updated", eventId: existing.id };
}

export function applyInvitation(store, accountId, parsed, from) {
  const sender = lower(from);
  if (!sender) return IGNORED;
  const method = typeof parsed?.method === "string" ? parsed.method.toUpperCase() : "PUBLISH";
  const groups = groupByUid(parsed?.events);
  const results = [...groups].map(([uid, g]) => applyGroup(store, accountId, method, uid, g, sender));
  if (results.length === 0) return IGNORED;
  return results.length === 1 ? results[0] : results;
}

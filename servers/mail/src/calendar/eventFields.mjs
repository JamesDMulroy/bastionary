// Map a parsed iCalendar VEVENT (calendar/ics.mjs) to stored event fields
// (store/events.mjs, JSCalendar names). Shared by iMIP (mail invitations) and
// CalDAV (calendar sync), so both read an invitation the same way.

import { isMailAddress, MAX_GUESTS } from "./schedule.mjs";

/** ISO8601 duration between two parsed dates; date-only spans give whole days. */
export function durationOf(start, end) {
  const ms = Date.parse(end) - Date.parse(start);
  if (!(ms > 0)) return "PT0S";
  if (!String(start).includes("T") && ms % 86400000 === 0) return `P${ms / 86400000}D`;
  let sec = Math.round(ms / 1000);
  const d = Math.floor(sec / 86400); sec -= d * 86400;
  const h = Math.floor(sec / 3600); sec -= h * 3600;
  const m = Math.floor(sec / 60); sec -= m * 60;
  const time = (h ? `${h}H` : "") + (m ? `${m}M` : "") + (sec ? `${sec}S` : "");
  return `P${d ? `${d}D` : ""}${time ? `T${time}` : ""}`;
}

export function validAttendees(ev) {
  return Array.isArray(ev.attendees)
    ? ev.attendees.filter((a) => a && typeof a === "object" && isMailAddress(a.email)).slice(0, MAX_GUESTS)
    : [];
}

/** JSCalendar participants: p0 is the organizer, p1.. the attendees. */
export function toParticipants(ev) {
  const out = {};
  const org = ev.organizer;
  if (org && typeof org.email === "string" && org.email) {
    out.p0 = { email: org.email, name: org.name ?? null, roles: { owner: true }, participationStatus: "accepted" };
  }
  validAttendees(ev).forEach((a, i) => {
    out[`p${i + 1}`] = {
      email: a.email,
      name: a.name ?? null,
      roles: { attendee: true },
      participationStatus: typeof a.partstat === "string" ? a.partstat.toLowerCase() : "needs-action",
    };
  });
  return out;
}

export const sequenceOf = (ev) => (Number.isFinite(ev.sequence) ? ev.sequence : 0);

function eventDuration(ev) {
  if (ev.end) return durationOf(ev.start, ev.end);
  if (typeof ev.duration === "string" && ev.duration) return ev.duration;
  return ev.allDay ? "P1D" : "PT0S"; // RFC 5545 3.6.1: a DATE start with no end lasts one day
}

/** The JSCalendar patch one RECURRENCE-ID instance applies to its series. */
export function overridePatch(instance) {
  if (String(instance.status ?? "").toUpperCase() === "CANCELLED") return { excluded: true };
  const patch = {};
  if (instance.start) patch.start = instance.start;
  if (instance.start && (instance.end || instance.duration)) patch.duration = eventDuration(instance);
  if (instance.title != null) patch.title = instance.title;
  if (instance.location != null) patch.location = instance.location;
  if (instance.description != null) patch.description = instance.description;
  return patch;
}

/**
 * Stored fields for a series master, with its EXDATEs and any RECURRENCE-ID
 * instances (from the same calendar object) folded into recurrenceOverrides.
 */
export function eventFieldsFromParsed(master, instances = []) {
  const overrides = {};
  for (const d of Array.isArray(master.excluded) ? master.excluded : []) overrides[d] = { excluded: true };
  for (const inst of instances) if (inst?.recurrenceId) overrides[inst.recurrenceId] = overridePatch(inst);
  const rules = Array.isArray(master.recurrenceRules) && master.recurrenceRules.length ? master.recurrenceRules : null;
  return {
    title: master.title ?? null,
    start: master.start,
    duration: eventDuration(master),
    timeZone: master.timeZone ?? null,
    isAllDay: !!master.allDay,
    location: master.location ?? null,
    description: master.description ?? null,
    participants: toParticipants(master),
    sequence: sequenceOf(master),
    recurrenceRules: rules,
    recurrenceOverrides: Object.keys(overrides).length ? overrides : null,
  };
}

/** Split a parsed object's VEVENTs into { uid -> { master, instances } }. */
export function groupByUid(events) {
  const groups = new Map();
  for (const ev of Array.isArray(events) ? events : []) {
    if (!ev || typeof ev !== "object" || typeof ev.uid !== "string" || !ev.uid) continue;
    const g = groups.get(ev.uid) ?? { master: null, instances: [] };
    if (ev.recurrenceId) g.instances.push(ev);
    else if (!g.master) g.master = ev;
    groups.set(ev.uid, g);
  }
  return groups;
}

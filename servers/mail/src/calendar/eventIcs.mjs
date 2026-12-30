// Stored event (store/events.mjs, JSCalendar names) -> iCalendar (RFC 5545)
// VCALENDAR text, for CalDAV clients and feeds. An event that came in by CalDAV
// keeps the exact text it was sent with (ev.ics); this is used for the rest.

import { esc, fold, paramValue } from "./buildIcs.mjs";

const oneLine = (v) => String(v ?? "").replace(/[\r\n]+/g, " ");

const DAY = { su: "SU", mo: "MO", tu: "TU", we: "WE", th: "TH", fr: "FR", sa: "SA" };
const FREQ = new Set(["yearly", "monthly", "weekly", "daily", "hourly", "minutely", "secondly"]);

/** "2026-12-07T09:00:00[Z]" -> "20261207T090000[Z]"; "2026-12-25" -> "20261225". */
export function icsStamp(iso) {
  const m = /^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2})(?::(\d{2}))?(?:\.\d+)?(Z)?)?$/.exec(String(iso ?? ""));
  if (!m) return null;
  const date = `${m[1]}${m[2]}${m[3]}`;
  if (m[4] === undefined) return date;
  return `${date}T${m[4]}${m[5]}${m[6] ?? "00"}${m[7] ?? ""}`;
}

/** A DTSTART-like property line for a date or date-time. */
function dateLine(name, iso, { timeZone, allDay }) {
  const stamp = icsStamp(iso);
  if (!stamp) return null;
  if (allDay || !stamp.includes("T")) return `${name};VALUE=DATE:${stamp.slice(0, 8)}`;
  if (stamp.endsWith("Z") || !timeZone) return `${name}:${stamp}`;
  return `${name};TZID=${paramValue(oneLine(timeZone))}:${stamp}`;
}

export function rruleText(rule) {
  if (!rule || !FREQ.has(rule.frequency)) return null;
  const parts = [`FREQ=${rule.frequency.toUpperCase()}`];
  if (Number.isInteger(rule.interval) && rule.interval > 1) parts.push(`INTERVAL=${rule.interval}`);
  if (Number.isInteger(rule.count) && rule.count > 0) parts.push(`COUNT=${rule.count}`);
  if (typeof rule.until === "string") {
    const u = icsStamp(rule.until);
    if (u) parts.push(`UNTIL=${u}`);
  }
  if (Array.isArray(rule.byDay)) {
    const days = rule.byDay
      .filter((d) => d && DAY[d.day])
      .map((d) => `${Number.isInteger(d.nthOfPeriod) && d.nthOfPeriod !== 0 ? d.nthOfPeriod : ""}${DAY[d.day]}`);
    if (days.length) parts.push(`BYDAY=${days.join(",")}`);
  }
  const ints = (a) => (Array.isArray(a) ? a.filter((n) => Number.isInteger(Number(n))).map((n) => Math.trunc(Number(n))) : []);
  for (const [k, name] of [["byMonthDay", "BYMONTHDAY"], ["byMonth", "BYMONTH"], ["bySetPosition", "BYSETPOS"]]) {
    const v = ints(rule[k]);
    if (v.length) parts.push(`${name}=${v.join(",")}`);
  }
  if (DAY[rule.firstDayOfWeek]) parts.push(`WKST=${DAY[rule.firstDayOfWeek]}`);
  return `RRULE:${parts.join(";")}`;
}

// DTSTAMP is fixed unless given, so the same event always gives the same text
// (and the same CalDAV ETag); a changing stamp would make clients re-sync.
const STABLE_STAMP = "20000101T000000Z";

const STATUS = { tentative: "TENTATIVE", confirmed: "CONFIRMED", cancelled: "CANCELLED" };
const PARTSTAT = { "needs-action": "NEEDS-ACTION", accepted: "ACCEPTED", declined: "DECLINED", tentative: "TENTATIVE", delegated: "DELEGATED" };

function personLine(name, p, opts = {}) {
  const email = oneLine(p.email).replace(/^mailto:/i, "");
  if (!email.includes("@")) return null;
  let line = name;
  if (p.name) line += `;CN=${paramValue(oneLine(p.name))}`;
  if (name === "ATTENDEE") {
    const ps = PARTSTAT[p.participationStatus] ?? "NEEDS-ACTION";
    line += `;CUTYPE=INDIVIDUAL;ROLE=REQ-PARTICIPANT;PARTSTAT=${ps}`;
    if (opts.method === "REQUEST") line += ";RSVP=TRUE";
  }
  return `${line}:mailto:${email}`;
}

function veventLines(ev, extra, opts) {
  const out = ["BEGIN:VEVENT", `UID:${oneLine(ev.uid ?? ev.id)}`, `DTSTAMP:${opts.stamp ?? STABLE_STAMP}`];
  if (extra.recurrenceId) {
    const rid = dateLine("RECURRENCE-ID", extra.recurrenceId, { timeZone: ev.timeZone, allDay: ev.isAllDay });
    if (rid) out.push(rid);
  }
  const start = dateLine("DTSTART", extra.start ?? ev.start, { timeZone: ev.timeZone, allDay: ev.isAllDay });
  if (start) out.push(start);
  const duration = extra.duration ?? ev.duration;
  if (typeof duration === "string" && /^P/.test(duration) && duration !== "PT0S") out.push(`DURATION:${oneLine(duration)}`);
  const title = extra.title ?? ev.title;
  if (title != null) out.push(`SUMMARY:${esc(title)}`);
  const location = extra.location ?? ev.location;
  if (location != null) out.push(`LOCATION:${esc(location)}`);
  const description = extra.description ?? ev.description;
  if (description != null) out.push(`DESCRIPTION:${esc(description)}`);
  if (STATUS[ev.status]) out.push(`STATUS:${STATUS[ev.status]}`);
  out.push(`SEQUENCE:${Math.max(0, Math.trunc(Number(ev.sequence) || 0))}`);
  if (!extra.recurrenceId) {
    for (const r of Array.isArray(ev.recurrenceRules) ? ev.recurrenceRules : []) {
      const line = rruleText(r);
      if (line) out.push(line);
    }
    for (const [date, patch] of Object.entries(ev.recurrenceOverrides ?? {})) {
      if (patch && patch.excluded) {
        const line = dateLine("EXDATE", date, { timeZone: ev.timeZone, allDay: ev.isAllDay });
        if (line) out.push(line);
      }
    }
  }
  const people = Object.values(ev.participants ?? {}).filter((p) => p && typeof p.email === "string");
  const organizer = people.find((p) => p.roles?.owner);
  if (organizer && people.length > 1) {
    const line = personLine("ORGANIZER", organizer);
    if (line) out.push(line);
    for (const p of people) {
      if (p === organizer) continue;
      const a = personLine("ATTENDEE", p, opts);
      if (a) out.push(a);
    }
  }
  out.push("END:VEVENT");
  return out;
}

/**
 * The full VCALENDAR text for one stored event, with its changed occurrences.
 * opts: { stamp: DTSTAMP text, method: iTIP method (REQUEST adds RSVP=TRUE) }.
 */
export function eventToIcs(ev, opts = {}) {
  const lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Bastionary//Mail//EN", "CALSCALE:GREGORIAN"];
  // opts.method makes it an iTIP message (RFC 5546) for sending by mail.
  if (opts.method) lines.push(`METHOD:${String(opts.method).toUpperCase().replace(/[^A-Z]/g, "")}`);
  lines.push(...veventLines(ev, {}, opts));
  for (const [date, patch] of Object.entries(ev.recurrenceOverrides ?? {})) {
    if (!patch || patch.excluded) continue;
    lines.push(...veventLines(ev, { ...patch, recurrenceId: date }, opts));
  }
  lines.push("END:VCALENDAR");
  return lines.map(fold).join("\r\n") + "\r\n";
}

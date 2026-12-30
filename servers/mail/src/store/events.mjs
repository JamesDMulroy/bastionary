// The stored calendar-event shape, shared by the memory and SQLite stores so
// both keep exactly the same fields.
//
// Fields follow JSCalendar (RFC 8984) names. `ics` keeps the exact iCalendar
// text a CalDAV client uploaded, so details this server does not model (alarms,
// per-occurrence changes, X- properties) come back unchanged; any JMAP edit
// clears it and the text is generated again from the fields. `davName` is the
// file name a CalDAV client stored the event under (often "<uid>.ics").

export const EVENT_MUTABLE = Object.freeze([
  "uid", "title", "start", "duration", "timeZone", "isAllDay", "participants", "status",
  "location", "description", "sequence", "recurrenceRules", "recurrenceOverrides", "ics", "davName",
]);

// ISO8601 duration (P[nW][nD][T[nH][nM][nS]]) -> milliseconds; unparsable -> 0.
export function durationMs(d) {
  const m = /^P(?:(\d+(?:\.\d+)?)W)?(?:(\d+(?:\.\d+)?)D)?(?:T(?:(\d+(?:\.\d+)?)H)?(?:(\d+(?:\.\d+)?)M)?(?:(\d+(?:\.\d+)?)S)?)?$/.exec(
    d ?? "PT0S",
  );
  if (!m) return 0;
  const [w, dy, h, mi, s] = m.slice(1).map((x) => Number(x ?? 0));
  return (((w * 7 + dy) * 24 + h) * 60 + mi) * 60000 + s * 1000;
}

/** A new stored event from create fields. */
export function newEvent(id, fields) {
  return {
    id,
    calendarId: fields.calendarId,
    uid: fields.uid ?? null,
    title: fields.title ?? null,
    start: fields.start,
    duration: fields.duration ?? "PT0S",
    timeZone: fields.timeZone ?? null,
    isAllDay: fields.isAllDay ?? false,
    participants: fields.participants ?? {},
    status: fields.status ?? null,
    location: fields.location ?? null,
    description: fields.description ?? null,
    sequence: fields.sequence ?? 0,
    recurrenceRules: fields.recurrenceRules ?? null,
    recurrenceOverrides: fields.recurrenceOverrides ?? null,
    ics: fields.ics ?? null,
    davName: fields.davName ?? null, // the CalDAV resource name a client chose
  };
}

/** Apply an update in place; only known fields change. */
export function patchEvent(ev, fields) {
  for (const k of EVENT_MUTABLE) if (fields[k] !== undefined) ev[k] = fields[k];
  return ev;
}

const FAR_FUTURE = 8.64e15; // the largest Date

/**
 * The time span a range search must treat the event as covering. A repeating
 * event covers everything up to its last `until`, or forever when a rule has
 * none (a COUNT rule is treated as open-ended: safe, never misses one).
 */
export function eventRange(ev) {
  const startMs = Date.parse(ev.start) || 0;
  let endMs = startMs + durationMs(ev.duration);
  const rules = Array.isArray(ev.recurrenceRules) ? ev.recurrenceRules : [];
  if (rules.length) {
    let last = 0;
    for (const r of rules) {
      const until = r && typeof r.until === "string" ? Date.parse(r.until) : NaN;
      last = Number.isFinite(until) ? Math.max(last, until + durationMs(ev.duration)) : FAR_FUTURE;
    }
    endMs = Math.max(endMs, last);
  }
  return { startMs, endMs };
}

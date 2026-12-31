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
const DAY = 86400000;
const STEP_MS = { secondly: 1000, minutely: 60000, hourly: 3600000, daily: DAY, weekly: 7 * DAY };
// Worst-case spacing of occurrences for a rule with no BY* parts: a monthly
// rule on the 31st skips up to 5 months in 12; a yearly Feb 29 can wait 8 years.
const SPARSE_MS = { monthly: 2 * 31 * DAY, yearly: 8 * 366 * DAY };

/**
 * When a COUNT rule's last occurrence can start at the latest, or null when
 * the rule's shape (BYMONTHDAY, BYSETPOS, ...) gives no simple bound. The bound
 * is generous: a range search may still return a few extra, never miss one.
 */
function countEnd(startMs, r) {
  const parts = Object.keys(r).filter((k) => !["@type", "frequency", "interval", "count", "byDay"].includes(k));
  if (parts.length) return null;
  const every = (r.interval ?? 1) * r.count;
  if (r.byDay) {
    // Weekly by day: each week holds at least one occurrence.
    if (r.frequency !== "weekly" || r.byDay.some((d) => d.nthOfPeriod != null)) return null;
    return startMs + every * 7 * DAY;
  }
  const step = STEP_MS[r.frequency] ?? SPARSE_MS[r.frequency];
  return step ? startMs + every * step : null;
}

/**
 * The time span a range search must treat the event as covering. A repeating
 * event covers everything up to its last `until`, a safe bound on its last
 * COUNT occurrence, or forever when neither applies. A moved occurrence widens
 * the span to cover where it went.
 */
export function eventRange(ev) {
  const startMs = Date.parse(ev.start) || 0;
  const dur = durationMs(ev.duration);
  let endMs = startMs + dur;
  const rules = Array.isArray(ev.recurrenceRules) ? ev.recurrenceRules : [];
  if (rules.length) {
    let last = 0;
    for (const r of rules) {
      if (!r) continue;
      const until = typeof r.until === "string" ? Date.parse(r.until) : NaN;
      const counted = Number.isInteger(r.count) && r.count > 0 ? countEnd(startMs, r) : null;
      const ruleEnd = Number.isFinite(until) ? until : counted ?? FAR_FUTURE;
      last = Math.max(last, ruleEnd >= FAR_FUTURE ? FAR_FUTURE : ruleEnd + dur + DAY);
    }
    endMs = Math.max(endMs, last);
    const overrides = ev.recurrenceOverrides && typeof ev.recurrenceOverrides === "object" ? ev.recurrenceOverrides : {};
    for (const o of Object.values(overrides)) {
      const moved = o && typeof o.start === "string" ? Date.parse(o.start) : NaN;
      if (Number.isFinite(moved)) endMs = Math.max(endMs, moved + durationMs(o.duration ?? ev.duration) + DAY);
    }
  }
  return { startMs, endMs };
}

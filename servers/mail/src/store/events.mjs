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
const posInt = (n) => Number.isSafeInteger(n) && n >= 1;

/**
 * When a COUNT rule's last occurrence can start at the latest, or null when
 * the rule's shape gives no simple bound (BYMONTHDAY, BYSETPOS, a month day
 * some months lack, Feb 29, ...). Generous: a search may return a few extra,
 * never miss one.
 */
function countEnd(start, startMs, r) {
  const parts = Object.keys(r).filter((k) => !["@type", "frequency", "interval", "count", "byDay"].includes(k));
  const interval = r.interval ?? 1;
  if (parts.length || !posInt(interval) || !posInt(r.count)) return null;
  const every = interval * r.count;
  if (r.byDay) {
    // Weekly by plain weekday: each week holds at least one occurrence.
    if (r.frequency !== "weekly" || !Array.isArray(r.byDay) || r.byDay.some((d) => d?.nthOfPeriod != null)) return null;
    return startMs + every * 7 * DAY;
  }
  if (STEP_MS[r.frequency]) return startMs + every * STEP_MS[r.frequency];
  // Monthly and yearly repeat on the start's day, which every month has only up to the 28th.
  const m = /^\d{4}-(\d{2})-(\d{2})/.exec(String(start));
  if (!m) return null;
  if (r.frequency === "monthly" && Number(m[2]) <= 28) return startMs + every * 31 * DAY;
  if (r.frequency === "yearly" && !(m[1] === "02" && m[2] === "29")) return startMs + every * 366 * DAY;
  return null;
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
      const counted = Number.isInteger(r.count) && r.count > 0 ? countEnd(ev.start, startMs, r) : null;
      const ruleEnd = Number.isFinite(until) ? until : counted ?? FAR_FUTURE;
      last = Math.max(last, ruleEnd >= FAR_FUTURE ? FAR_FUTURE : ruleEnd + dur + DAY);
    }
    endMs = Math.max(endMs, last);
    const overrides = ev.recurrenceOverrides && typeof ev.recurrenceOverrides === "object" ? ev.recurrenceOverrides : {};
    for (const [key, o] of Object.entries(overrides)) {
      if (!o || (o.start == null && o.duration == null)) continue;
      const moved = Date.parse(typeof o.start === "string" ? o.start : key);
      if (Number.isFinite(moved)) endMs = Math.max(endMs, moved + durationMs(o.duration ?? ev.duration) + DAY);
    }
  }
  return { startMs, endMs };
}

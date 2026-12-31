import { parseContentLines } from "./icsLines.mjs";

const SKIPPED_BLOCKS = new Set(["VTIMEZONE", "VALARM"]);

function toIsoDate(value, params) {
  const m = /^(\d{4})(\d{2})(\d{2})(?:T(\d{2})(\d{2})(\d{2})(Z?))?$/i.exec(String(value).trim());
  if (!m) return null;
  const date = `${m[1]}-${m[2]}-${m[3]}`;
  if (m[4] === undefined || String(params?.VALUE).toUpperCase() === "DATE") return date;
  return `${date}T${m[4]}:${m[5]}:${m[6]}${m[7] ? "Z" : ""}`;
}

function parsePerson(line) {
  const email = line.value.replace(/^mailto:/i, "").trim();
  if (!email) return null;
  return { email, name: line.params.CN ?? null };
}

export const MAX_COUNT = 5000;
export const MAX_INTERVAL = 1000;

const RECURRENCE_FREQUENCIES = new Map([
  ["YEARLY", "yearly"], ["MONTHLY", "monthly"], ["WEEKLY", "weekly"],
  ["DAILY", "daily"], ["HOURLY", "hourly"], ["MINUTELY", "minutely"],
  ["SECONDLY", "secondly"],
]);

function parseRecurrenceRule(value) {
  const parts = new Map();
  for (const part of String(value).split(";")) {
    const separator = part.indexOf("=");
    if (separator < 0) continue;
    parts.set(part.slice(0, separator).trim().toUpperCase(), part.slice(separator + 1).trim());
  }
  const frequency = RECURRENCE_FREQUENCIES.get((parts.get("FREQ") ?? "").toUpperCase());
  if (!frequency) return null;
  const rule = { "@type": "RecurrenceRule", frequency };
  const interval = Number.parseInt(parts.get("INTERVAL"), 10);
  // Capped: a hostile file must not ask clients to expand millions of dates.
  if (Number.isInteger(interval) && interval > 1) rule.interval = Math.min(interval, MAX_INTERVAL);
  const count = Number.parseInt(parts.get("COUNT"), 10);
  if (Number.isInteger(count) && count > 0) rule.count = Math.min(count, MAX_COUNT);
  if (parts.has("UNTIL")) {
    const until = toIsoDate(parts.get("UNTIL"));
    if (until) rule.until = until;
  }
  if (parts.has("BYDAY")) {
    const byDay = [];
    for (const entry of parts.get("BYDAY").split(",")) {
      const match = /^([+-]?\d+)?(SU|MO|TU|WE|TH|FR|SA)$/i.exec(entry.trim());
      if (!match) continue;
      const day = { "@type": "NDay", day: match[2].toLowerCase() };
      if (match[1] !== undefined && Number.parseInt(match[1], 10) !== 0) {
        day.nthOfPeriod = Number.parseInt(match[1], 10);
      }
      byDay.push(day);
    }
    if (byDay.length) rule.byDay = byDay;
  }
  for (const [source, target] of [["BYMONTHDAY", "byMonthDay"], ["BYSETPOS", "bySetPosition"]]) {
    if (!parts.has(source)) continue;
    const values = parts.get(source).split(",").map((entry) => Number.parseInt(entry.trim(), 10))
      .filter((entry) => Number.isInteger(entry));
    if (values.length) rule[target] = values;
  }
  if (parts.has("BYMONTH")) {
    const values = parts.get("BYMONTH").split(",").filter((entry) => /^(?:[1-9]|1[0-2])$/.test(entry.trim()))
      .map((entry) => entry.trim());
    if (values.length) rule.byMonth = values;
  }
  if (parts.has("WKST") && /^(SU|MO|TU|WE|TH|FR|SA)$/i.test(parts.get("WKST"))) {
    rule.firstDayOfWeek = parts.get("WKST").toLowerCase();
  }
  return rule;
}

function applyLine(ev, line) {
  const { name, params, value } = line;
  switch (name) {
    case "UID": ev.uid = value; break;
    case "SUMMARY": ev.title = value; break;
    case "DESCRIPTION": ev.description = value; break;
    case "LOCATION": ev.location = value; break;
    case "STATUS": ev.status = value.trim().toLowerCase(); break;
    case "SEQUENCE": ev.sequence = Number.parseInt(value, 10) || 0; break;
    case "DTSTART":
      ev.start = toIsoDate(value, params);
      ev.allDay = ev.start !== null && !ev.start.includes("T");
      if (params.TZID) ev.timeZone = params.TZID;
      break;
    case "DTEND":
      ev.end = toIsoDate(value, params);
      if (params.TZID && !ev.timeZone) ev.timeZone = params.TZID;
      break;
    case "DURATION":
      if (/^[+]?P(\d+W)?(\d+D)?(T(\d+H)?(\d+M)?(\d+S)?)?$/i.test(value)
        && !/^\+?P(?:T)?$/i.test(value)) {
        ev.duration = value.toUpperCase().replace(/^\+/, "");
      }
      break;
    case "RRULE": {
      const rule = parseRecurrenceRule(value);
      if (rule) ev.recurrenceRules.push(rule);
      break;
    }
    case "EXDATE":
      for (const excluded of value.split(",")) {
        const date = toIsoDate(excluded, params);
        if (date) ev.excluded.push(date);
      }
      break;
    case "RECURRENCE-ID":
      ev.recurrenceId = toIsoDate(value, params);
      break;
    case "ORGANIZER": ev.organizer = parsePerson(line); break;
    case "ATTENDEE": {
      const person = parsePerson(line);
      if (person) {
        ev.attendees.push({
          ...person,
          partstat: (params.PARTSTAT ?? "NEEDS-ACTION").toLowerCase(),
          rsvp: String(params.RSVP).toUpperCase() === "TRUE",
        });
      }
      break;
    }
  }
}

function newEvent() {
  return {
    uid: null, title: null, description: null, location: null, status: null,
    sequence: 0, start: null, end: null, duration: null, allDay: false, timeZone: null,
    recurrenceRules: [], excluded: [], recurrenceId: null,
    organizer: null, attendees: [],
  };
}

export function parseIcs(text) {
  const out = { method: "PUBLISH", events: [] };
  let lines;
  try {
    lines = parseContentLines(text);
  } catch {
    return out;
  }
  let current = null;
  let skipDepth = 0;
  for (const line of lines) {
    if (line.name === "BEGIN" && SKIPPED_BLOCKS.has(line.value.toUpperCase())) {
      skipDepth++;
    } else if (line.name === "END" && SKIPPED_BLOCKS.has(line.value.toUpperCase())) {
      if (skipDepth > 0) skipDepth--;
    } else if (skipDepth > 0) {
      continue;
    } else if (line.name === "BEGIN" && line.value.toUpperCase() === "VEVENT") {
      current = newEvent();
    } else if (line.name === "END" && line.value.toUpperCase() === "VEVENT") {
      if (current) out.events.push(current);
      current = null;
    } else if (current) {
      applyLine(current, line);
    } else if (line.name === "METHOD") {
      out.method = line.value.trim().toUpperCase() || "PUBLISH";
    }
  }
  if (current) out.events.push(current);
  return out;
}

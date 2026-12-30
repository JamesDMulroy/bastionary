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
    sequence: 0, start: null, end: null, allDay: false, timeZone: null,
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

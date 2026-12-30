const MAX_OCTETS = 75;

export function fold(line) {
  const parts = [];
  let current = "";
  let size = 0;
  for (const ch of line) {
    const bytes = Buffer.byteLength(ch, "utf8");
    const limit = parts.length === 0 ? MAX_OCTETS : MAX_OCTETS - 1;
    if (size + bytes > limit) {
      parts.push(current);
      current = "";
      size = 0;
    }
    current += ch;
    size += bytes;
  }
  parts.push(current);
  return parts.join("\r\n ");
}

export function esc(text) {
  return String(text)
    .replace(/\\/g, "\\\\")
    .replace(/\r\n|\r|\n/g, "\\n")
    .replace(/;/g, "\\;")
    .replace(/,/g, "\\,");
}

const PARTSTATS = new Set(["NEEDS-ACTION", "ACCEPTED", "DECLINED", "TENTATIVE", "DELEGATED"]);

function oneLine(value) {
  return String(value ?? "").replace(/[\r\n]/g, "");
}

function icsDate(value) {
  return new Date(value).toISOString().replace(/[-:]/g, "").replace(/\.\d{3}/, "");
}

export function paramValue(text) {
  const clean = String(text).replace(/["\r\n]/g, " ");
  return /[,;:]/.test(clean) ? `"${clean}"` : clean;
}

export function buildReplyIcs(opts) {
  const { title, start, end, sequence, attendeeName, partstat, now } = opts;
  // These come from client input: a line break would start a new ICS property.
  const uid = oneLine(opts.uid);
  const organizerEmail = oneLine(opts.organizerEmail);
  const attendeeEmail = oneLine(opts.attendeeEmail);
  const status = String(partstat ?? "").toUpperCase();
  if (!PARTSTATS.has(status)) throw new Error(`unknown PARTSTAT ${JSON.stringify(partstat)}`);
  let attendee = `ATTENDEE;PARTSTAT=${status}`;
  if (attendeeName) attendee += `;CN=${paramValue(attendeeName)}`;
  attendee += `:mailto:${attendeeEmail}`;
  const lines = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//Bastionary//Mail//EN",
    "METHOD:REPLY",
    "BEGIN:VEVENT",
    `UID:${uid}`,
    `DTSTAMP:${icsDate(now ?? new Date())}`,
    `DTSTART:${icsDate(start)}`,
    `DTEND:${icsDate(end)}`,
    `SEQUENCE:${Math.max(0, Math.trunc(Number(sequence) || 0))}`,
    `SUMMARY:${esc(title ?? "")}`,
    `ORGANIZER:mailto:${organizerEmail}`,
    attendee,
    "END:VEVENT",
    "END:VCALENDAR",
  ];
  return lines.map(fold).join("\r\n") + "\r\n";
}

export function buildInviteIcs({
  method,
  uid,
  title,
  start,
  end,
  sequence = 0,
  organizerEmail,
  organizerName,
  attendees,
  location,
  description,
  now,
}) {
  const inviteMethod = String(method ?? "").toUpperCase();
  if (inviteMethod !== "REQUEST" && inviteMethod !== "CANCEL") {
    throw new Error(`unknown METHOD ${JSON.stringify(method)}`);
  }
  if (!Array.isArray(attendees) || attendees.length === 0) {
    throw new Error("attendees must be a non-empty array");
  }
  if (!Number.isInteger(sequence) || sequence < 0) {
    throw new Error("sequence must be an integer >= 0");
  }
  const startDate = new Date(start);
  const endDate = new Date(end);
  if (Number.isNaN(startDate.getTime()) || Number.isNaN(endDate.getTime())) {
    throw new Error("start and end must be valid dates");
  }

  const cleanUid = oneLine(uid);
  const cleanOrganizerEmail = oneLine(organizerEmail);
  if (!cleanOrganizerEmail.includes("@")) throw new Error("organizerEmail must contain @");

  const attendeeLines = attendees.map((attendee) => {
    const cleanEmail = oneLine(attendee?.email);
    if (!cleanEmail.includes("@")) throw new Error("attendee email must contain @");
    const partstat = String(attendee?.partstat ?? "NEEDS-ACTION").toUpperCase();
    if (!PARTSTATS.has(partstat)) throw new Error(`unknown PARTSTAT ${JSON.stringify(attendee?.partstat)}`);
    let line = `ATTENDEE;CUTYPE=INDIVIDUAL;ROLE=REQ-PARTICIPANT;PARTSTAT=${partstat}`;
    if (inviteMethod === "REQUEST") line += ";RSVP=TRUE";
    if (attendee?.name) line += `;CN=${paramValue(attendee.name)}`;
    return `${line}:mailto:${cleanEmail}`;
  });

  let organizer = "ORGANIZER";
  if (organizerName) organizer += `;CN=${paramValue(organizerName)}`;
  organizer += `:mailto:${cleanOrganizerEmail}`;
  const lines = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//Bastionary//Mail//EN",
    `METHOD:${inviteMethod}`,
    "BEGIN:VEVENT",
    `UID:${cleanUid}`,
    `DTSTAMP:${icsDate(now ?? new Date())}`,
    `DTSTART:${icsDate(startDate)}`,
    `DTEND:${icsDate(endDate)}`,
    `SEQUENCE:${sequence}`,
    `SUMMARY:${esc(title ?? "")}`,
  ];
  if (location) lines.push(`LOCATION:${esc(location)}`);
  if (description) lines.push(`DESCRIPTION:${esc(description)}`);
  lines.push(
    `STATUS:${inviteMethod === "REQUEST" ? "CONFIRMED" : "CANCELLED"}`,
    organizer,
    ...attendeeLines,
    "END:VEVENT",
    "END:VCALENDAR",
  );
  return lines.map(fold).join("\r\n") + "\r\n";
}

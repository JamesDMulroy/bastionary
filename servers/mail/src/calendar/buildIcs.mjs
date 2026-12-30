const MAX_OCTETS = 75;

function fold(line) {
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

function esc(text) {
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

function paramValue(text) {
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

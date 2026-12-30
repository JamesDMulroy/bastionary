import test from "node:test";
import assert from "node:assert/strict";
import { buildInviteIcs, buildReplyIcs } from "./buildIcs.mjs";
import { parseIcs } from "./ics.mjs";

function baseArgs(overrides = {}) {
  return {
    uid: "evt-1@example.com",
    title: "Planning",
    start: "2026-12-02T09:00:00Z",
    end: "2026-12-02T10:00:00Z",
    sequence: 2,
    organizerEmail: "olivia@example.com",
    attendeeEmail: "alice@example.com",
    attendeeName: "Alice",
    partstat: "accepted",
    now: new Date("2026-12-01T10:00:00Z"),
    ...overrides,
  };
}

function physicalLines(text) {
  return text.split("\r\n");
}

function logicalLines(text) {
  return text.replace(/\r\n[ \t]/g, "").split("\r\n").filter((l) => l !== "");
}

test("uses CRLF line endings only", () => {
  const text = buildReplyIcs(baseArgs());
  assert.ok(text.includes("\r\n"));
  assert.equal(text.replace(/\r\n/g, "").includes("\n"), false);
  assert.equal(text.replace(/\r\n/g, "").includes("\r"), false);
});

test("emits the expected calendar and event structure", () => {
  const lines = logicalLines(buildReplyIcs(baseArgs()));
  assert.deepEqual(lines, [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//Bastionary//Mail//EN",
    "METHOD:REPLY",
    "BEGIN:VEVENT",
    "UID:evt-1@example.com",
    "DTSTAMP:20261201T100000Z",
    "DTSTART:20261202T090000Z",
    "DTEND:20261202T100000Z",
    "SEQUENCE:2",
    "SUMMARY:Planning",
    "ORGANIZER:mailto:olivia@example.com",
    "ATTENDEE;PARTSTAT=ACCEPTED;CN=Alice:mailto:alice@example.com",
    "END:VEVENT",
    "END:VCALENDAR",
  ]);
});

test("contains exactly one VEVENT", () => {
  const lines = logicalLines(buildReplyIcs(baseArgs()));
  assert.equal(lines.filter((l) => l === "BEGIN:VEVENT").length, 1);
  assert.equal(lines.filter((l) => l === "END:VEVENT").length, 1);
});

test("DTSTAMP is derived from now", () => {
  const lines = logicalLines(buildReplyIcs(baseArgs({ now: new Date("2027-03-04T05:06:07Z") })));
  assert.ok(lines.includes("DTSTAMP:20270304T050607Z"));
});

test("partstat is upper-cased", () => {
  for (const partstat of ["declined", "Tentative", "ACCEPTED"]) {
    const lines = logicalLines(buildReplyIcs(baseArgs({ partstat })));
    const attendee = lines.find((l) => l.startsWith("ATTENDEE"));
    assert.ok(attendee.includes(`PARTSTAT=${partstat.toUpperCase()};`), attendee);
  }
});

test("escapes comma, semicolon and newline in SUMMARY", () => {
  const text = buildReplyIcs(baseArgs({ title: "a, b; c\nd" }));
  const summary = logicalLines(text).find((l) => l.startsWith("SUMMARY"));
  assert.equal(summary, "SUMMARY:a\\, b\\; c\\nd");
  assert.equal(text.includes("c\nd"), false);
});

test("folds lines longer than 75 octets with CRLF + space", () => {
  const title = "x".repeat(200);
  const text = buildReplyIcs(baseArgs({ title }));
  const lines = physicalLines(text);
  for (const line of lines) {
    assert.ok(Buffer.byteLength(line, "utf8") <= 75, `line too long: ${line.length}`);
  }
  assert.ok(text.includes("\r\n "));
  const summary = logicalLines(text).find((l) => l.startsWith("SUMMARY"));
  assert.equal(summary, `SUMMARY:${title}`);
});

test("does not fold lines of 75 octets or fewer", () => {
  const text = buildReplyIcs(baseArgs());
  assert.equal(text.includes("\r\n "), false);
});

test("round trip through parseIcs", () => {
  const text = buildReplyIcs(baseArgs({ title: "Q4, planning; kickoff" }));
  const { method, events } = parseIcs(text);
  assert.equal(method, "REPLY");
  assert.equal(events.length, 1);
  const [ev] = events;
  assert.equal(ev.uid, "evt-1@example.com");
  assert.equal(ev.title, "Q4, planning; kickoff");
  assert.equal(ev.sequence, 2);
  assert.equal(ev.start, "2026-12-02T09:00:00Z");
  assert.equal(ev.end, "2026-12-02T10:00:00Z");
  assert.deepEqual(ev.organizer, { email: "olivia@example.com", name: null });
  assert.equal(ev.attendees.length, 1);
  assert.equal(ev.attendees[0].email, "alice@example.com");
  assert.equal(ev.attendees[0].name, "Alice");
  assert.equal(ev.attendees[0].partstat, "accepted");
});

test("round trip survives folding of a long title", () => {
  const title = "Long meeting title ".repeat(12).trim();
  const { events } = parseIcs(buildReplyIcs(baseArgs({ title })));
  assert.equal(events.length, 1);
  assert.equal(events[0].title, title);
  assert.equal(events[0].uid, "evt-1@example.com");
});

test("line breaks in uid and addresses cannot inject ICS properties", () => {
  const text = buildReplyIcs(baseArgs({
    uid: "evt-1\r\nATTACH:http://bad.example",
    organizerEmail: "olivia@example.com\nX-EVIL:1",
    attendeeEmail: "alice@example.com\r\nX-EVIL:2",
  }));
  const lines = logicalLines(text);
  assert.equal(lines.some((l) => l.startsWith("ATTACH") || l.startsWith("X-EVIL")), false);
  assert.ok(lines.includes("UID:evt-1ATTACH:http://bad.example"));
});

test("only known PARTSTAT values and a whole-number SEQUENCE reach the reply", () => {
  assert.throws(() => buildReplyIcs(baseArgs({ partstat: "accepted\r\nX-EVIL:1" })), /unknown PARTSTAT/);
  const lines = logicalLines(buildReplyIcs(baseArgs({ sequence: "3\r\nX-EVIL:1" })));
  assert.ok(lines.includes("SEQUENCE:0"));
  assert.ok(logicalLines(buildReplyIcs(baseArgs({ sequence: 4 }))).includes("SEQUENCE:4"));
});

function inviteArgs(overrides = {}) {
  return {
    method: "request",
    uid: "invite-1@example.com",
    title: "Planning",
    start: "2026-12-02T09:00:00Z",
    end: "2026-12-02T10:00:00Z",
    organizerEmail: "olivia@example.com",
    organizerName: "Olivia",
    attendees: [{ email: "alice@example.com", name: "Alice" }],
    now: new Date("2026-12-01T10:00:00Z"),
    ...overrides,
  };
}

test("round trips REQUEST invites with attendee response fields", () => {
  const { method, events } = parseIcs(buildInviteIcs(inviteArgs({ location: "Room A", description: "Bring notes" })));
  assert.equal(method, "REQUEST");
  assert.equal(events[0].uid, "invite-1@example.com");
  assert.equal(events[0].title, "Planning");
  assert.deepEqual(events[0].organizer, { email: "olivia@example.com", name: "Olivia" });
  assert.deepEqual(events[0].attendees, [{ email: "alice@example.com", name: "Alice", partstat: "needs-action", rsvp: true }]);
});

test("CANCEL emits cancelled status without RSVP", () => {
  const text = buildInviteIcs(inviteArgs({ method: "cancel", attendees: [{ email: "alice@example.com", partstat: "accepted" }] }));
  const lines = logicalLines(text);
  assert.ok(lines.includes("METHOD:CANCEL"));
  assert.ok(lines.includes("STATUS:CANCELLED"));
  assert.equal(lines.some((line) => line.startsWith("ATTENDEE") && line.includes("RSVP=")), false);
});

test("guards address injection and folds long descriptions", () => {
  const text = buildInviteIcs(inviteArgs({
    uid: "invite-1\r\nX-EVIL:1",
    attendees: [{ email: "alice@example.com\nX-EVIL:2" }],
    description: "Long description ".repeat(20),
  }));
  const lines = logicalLines(text);
  assert.equal(lines.some((line) => line.startsWith("X-EVIL")), false);
  assert.ok(lines.some((line) => line.startsWith("UID:invite-1X-EVIL:1")));
  for (const line of physicalLines(text)) assert.ok(Buffer.byteLength(line, "utf8") <= 75);
});

test("rejects empty attendees, unknown methods and invalid dates", () => {
  assert.throws(() => buildInviteIcs(inviteArgs({ attendees: [] })), /non-empty array/);
  assert.throws(() => buildInviteIcs(inviteArgs({ method: "reply" })), /unknown METHOD/);
  assert.throws(() => buildInviteIcs(inviteArgs({ start: "not-a-date" })), /valid dates/);
});

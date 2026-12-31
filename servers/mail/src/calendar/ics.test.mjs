import test from "node:test";
import assert from "node:assert/strict";
import { MAX_COUNT, MAX_INTERVAL, parseIcs } from "./ics.mjs";
import { validAttendees } from "./eventFields.mjs";

function ics(...lines) {
  return lines.join("\r\n") + "\r\n";
}

test("REQUEST with one event and two attendees", () => {
  const text = ics(
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "METHOD:REQUEST",
    "BEGIN:VEVENT",
    "UID:evt-1@example.com",
    "SUMMARY:Planning",
    "DESCRIPTION:Quarterly\\nplanning",
    "LOCATION:Room 4",
    "DTSTART:20261202T090000Z",
    "DTEND:20261202T100000Z",
    "STATUS:CONFIRMED",
    "SEQUENCE:2",
    "ORGANIZER;CN=Olivia Org:mailto:olivia@example.com",
    "ATTENDEE;CN=Alice;PARTSTAT=ACCEPTED;RSVP=TRUE:mailto:alice@example.com",
    "ATTENDEE;CN=Bob;RSVP=FALSE:mailto:bob@example.com",
    "END:VEVENT",
    "END:VCALENDAR",
  );
  const { method, events } = parseIcs(text);
  assert.equal(method, "REQUEST");
  assert.equal(events.length, 1);
  const [ev] = events;
  assert.equal(ev.uid, "evt-1@example.com");
  assert.equal(ev.title, "Planning");
  assert.equal(ev.description, "Quarterly\nplanning");
  assert.equal(ev.location, "Room 4");
  assert.equal(ev.start, "2026-12-02T09:00:00Z");
  assert.equal(ev.end, "2026-12-02T10:00:00Z");
  assert.equal(ev.status, "confirmed");
  assert.equal(ev.sequence, 2);
  assert.deepEqual(ev.organizer, { email: "olivia@example.com", name: "Olivia Org" });
  assert.deepEqual(ev.attendees, [
    { email: "alice@example.com", name: "Alice", partstat: "accepted", rsvp: true },
    { email: "bob@example.com", name: "Bob", partstat: "needs-action", rsvp: false },
  ]);
});

test("CANCEL with STATUS:CANCELLED", () => {
  const text = ics(
    "BEGIN:VCALENDAR",
    "METHOD:CANCEL",
    "BEGIN:VEVENT",
    "UID:evt-2@example.com",
    "SUMMARY:Planning",
    "DTSTART:20261202T090000Z",
    "STATUS:CANCELLED",
    "SEQUENCE:3",
    "END:VEVENT",
    "END:VCALENDAR",
  );
  const { method, events } = parseIcs(text);
  assert.equal(method, "CANCEL");
  assert.equal(events.length, 1);
  assert.equal(events[0].uid, "evt-2@example.com");
  assert.equal(events[0].status, "cancelled");
  assert.equal(events[0].sequence, 3);
});

test("DTSTART with TZID keeps local time and sets timeZone", () => {
  const text = ics(
    "BEGIN:VCALENDAR",
    "BEGIN:VEVENT",
    "UID:evt-3@example.com",
    "SUMMARY:Lunch",
    "DTSTART;TZID=Europe/Berlin:20261202T090000",
    "DTEND;TZID=Europe/Berlin:20261202T100000",
    "END:VEVENT",
    "END:VCALENDAR",
  );
  const { events } = parseIcs(text);
  assert.equal(events.length, 1);
  assert.equal(events[0].start, "2026-12-02T09:00:00");
  assert.equal(events[0].end, "2026-12-02T10:00:00");
  assert.equal(events[0].timeZone, "Europe/Berlin");
});

test("all-day event with VALUE=DATE", () => {
  const text = ics(
    "BEGIN:VCALENDAR",
    "BEGIN:VEVENT",
    "UID:evt-4@example.com",
    "SUMMARY:Holiday",
    "DTSTART;VALUE=DATE:20261202",
    "END:VEVENT",
    "END:VCALENDAR",
  );
  const { events } = parseIcs(text);
  assert.equal(events.length, 1);
  assert.equal(events[0].start, "2026-12-02");
  assert.equal(events[0].allDay, true);
  assert.equal(events[0].end, null);
});

test("defaults: method PUBLISH, sequence 0, no organizer, no attendees", () => {
  const text = ics(
    "BEGIN:VCALENDAR",
    "BEGIN:VEVENT",
    "UID:evt-5@example.com",
    "SUMMARY:Bare",
    "DTSTART:20261202T090000Z",
    "END:VEVENT",
    "END:VCALENDAR",
  );
  const { method, events } = parseIcs(text);
  assert.equal(method, "PUBLISH");
  assert.equal(events[0].sequence, 0);
  assert.equal(events[0].organizer, null);
  assert.deepEqual(events[0].attendees, []);
});

test("text with no VEVENT returns events []", () => {
  const { events } = parseIcs(ics("BEGIN:VCALENDAR", "VERSION:2.0", "END:VCALENDAR"));
  assert.deepEqual(events, []);
});

test("weekly RRULE parses recurrence fields", () => {
  const { events } = parseIcs(ics("BEGIN:VCALENDAR", "BEGIN:VEVENT", "DTSTART:20261207T090000Z",
    "RRULE:FREQ=WEEKLY;INTERVAL=2;BYDAY=MO,WE;UNTIL=20270101T000000Z", "END:VEVENT", "END:VCALENDAR"));
  assert.deepEqual(events[0].recurrenceRules, [{
    "@type": "RecurrenceRule", frequency: "weekly", interval: 2,
    until: "2027-01-01T00:00:00Z",
    byDay: [{ "@type": "NDay", day: "mo" }, { "@type": "NDay", day: "we" }],
  }]);
});

test("monthly RRULE parses nth day and count", () => {
  const { events } = parseIcs(ics("BEGIN:VCALENDAR", "BEGIN:VEVENT", "RRULE:FREQ=MONTHLY;BYDAY=-1FR;COUNT=6",
    "END:VEVENT", "END:VCALENDAR"));
  assert.deepEqual(events[0].recurrenceRules, [{ "@type": "RecurrenceRule", frequency: "monthly", count: 6,
    byDay: [{ "@type": "NDay", day: "fr", nthOfPeriod: -1 }] }]);
});

test("unknown RRULE frequency is skipped", () => {
  const { events } = parseIcs(ics("BEGIN:VCALENDAR", "BEGIN:VEVENT", "RRULE:FREQ=FORTNIGHTLY", "END:VEVENT", "END:VCALENDAR"));
  assert.deepEqual(events[0].recurrenceRules, []);
});

test("EXDATE supports parameters and multiple values", () => {
  const { events } = parseIcs(ics("BEGIN:VCALENDAR", "BEGIN:VEVENT",
    "EXDATE;TZID=Europe/London:20261209T090000,20261210T090000", "EXDATE;VALUE=DATE:20261211", "END:VEVENT", "END:VCALENDAR"));
  assert.deepEqual(events[0].excluded, ["2026-12-09T09:00:00", "2026-12-10T09:00:00", "2026-12-11"]);
});

test("DURATION parses valid values and rejects bad values", () => {
  const { events } = parseIcs(ics("BEGIN:VCALENDAR", "BEGIN:VEVENT", "DURATION:PT1H30M", "END:VEVENT", "BEGIN:VEVENT",
    "DURATION:XYZ", "END:VEVENT", "END:VCALENDAR"));
  assert.equal(events[0].duration, "PT1H30M");
  assert.equal(events[0].end, null);
  assert.equal(events[1].duration, null);
});

test("RECURRENCE-ID parses with TZID", () => {
  const { events } = parseIcs(ics("BEGIN:VCALENDAR", "BEGIN:VEVENT",
    "RECURRENCE-ID;TZID=Europe/London:20261209T090000", "END:VEVENT", "END:VCALENDAR"));
  assert.equal(events[0].recurrenceId, "2026-12-09T09:00:00");
});

test("RRULE COUNT and INTERVAL are capped and junk attendees dropped", () => {
  const cal = parseIcs([
    "BEGIN:VCALENDAR", "BEGIN:VEVENT", "UID:cap@example.com", "DTSTART:20270101T090000Z",
    "RRULE:FREQ=DAILY;COUNT=99999999;INTERVAL=99999999",
    "ATTENDEE:mailto:ok@example.com", "ATTENDEE:mailto:not an address", "ATTENDEE:mailto:x@y",
    "END:VEVENT", "END:VCALENDAR", ""].join("\r\n"));
  const ev = cal.events[0];
  const rule = ev.recurrenceRules[0];
  assert.equal(rule.count, MAX_COUNT);
  assert.equal(rule.interval, MAX_INTERVAL);
  assert.deepEqual(validAttendees(ev).map((a) => a.email), ["ok@example.com"]);
});

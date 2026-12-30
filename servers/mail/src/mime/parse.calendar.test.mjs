import assert from "node:assert/strict";
import { test } from "node:test";
import { parseMime } from "./parse.mjs";

const CRLF = "\r\n";

const ICS = [
  "BEGIN:VCALENDAR",
  "VERSION:2.0",
  "PRODID:-//Example//EN",
  "METHOD:REQUEST",
  "BEGIN:VEVENT",
  "UID:evt-1@example.com",
  "DTSTART:20260710T090000Z",
  "SUMMARY:Planning",
  "END:VEVENT",
  "END:VCALENDAR",
].join(CRLF);

test("multipart/alternative keeps text and exposes the text/calendar part", () => {
  const boundary = "BNDCAL";
  const raw = [
    "From: Alice <alice@example.com>",
    "To: bob@mail.example.net",
    "Subject: Invitation: Planning",
    `Content-Type: multipart/alternative; boundary="${boundary}"`,
    "",
    `--${boundary}`,
    "Content-Type: text/plain; charset=utf-8",
    "",
    "You are invited to Planning",
    `--${boundary}`,
    "Content-Type: text/calendar; method=REQUEST; charset=utf-8",
    "",
    ICS,
    `--${boundary}--`,
    "",
  ].join(CRLF);
  const p = parseMime(raw);
  assert.equal(p.textBody, "You are invited to Planning");
  assert.deepEqual(p.calendar, { method: "REQUEST", ics: ICS });
});

test("single-part text/calendar with method=CANCEL reports CANCEL", () => {
  const raw = [
    "From: alice@example.com",
    "To: bob@mail.example.net",
    "Subject: Canceled: Planning",
    "Content-Type: text/calendar; method=CANCEL",
    "",
    ICS.replace("METHOD:REQUEST", "METHOD:CANCEL"),
  ].join(CRLF);
  const p = parseMime(raw);
  assert.equal(p.calendar.method, "CANCEL");
  assert.ok(p.calendar.ics.includes("METHOD:CANCEL"));
});

test("plain mail has calendar null", () => {
  const raw = [
    "From: alice@example.com",
    "To: bob@mail.example.net",
    "Subject: Hi",
    "Content-Type: text/plain; charset=utf-8",
    "",
    "just text",
  ].join(CRLF);
  const p = parseMime(raw);
  assert.equal(p.calendar, null);
  assert.equal(p.textBody, "just text");
});

test("base64-encoded text/calendar part is decoded into ics", () => {
  const boundary = "BNDB64";
  const encoded = Buffer.from(ICS, "utf8").toString("base64").replace(/(.{76})/g, `$1${CRLF}`);
  const raw = [
    "From: alice@example.com",
    "To: bob@mail.example.net",
    "Subject: Invitation: Planning",
    `Content-Type: multipart/alternative; boundary="${boundary}"`,
    "",
    `--${boundary}`,
    "Content-Type: text/plain; charset=utf-8",
    "",
    "You are invited",
    `--${boundary}`,
    "Content-Type: text/calendar; method=REQUEST; charset=utf-8",
    "Content-Transfer-Encoding: base64",
    "",
    encoded,
    `--${boundary}--`,
    "",
  ].join(CRLF);
  const p = parseMime(raw);
  assert.equal(p.calendar.method, "REQUEST");
  assert.equal(p.calendar.ics, ICS);
  assert.equal(p.textBody, "You are invited");
});

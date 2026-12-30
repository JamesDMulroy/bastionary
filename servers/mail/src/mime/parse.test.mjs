import assert from "node:assert/strict";
import { test } from "node:test";
import { parseMime, parseAddressList, decodeHeaderValue } from "./parse.mjs";
import { buildMime } from "./build.mjs";

const CRLF = "\r\n";

test("parses headers, addresses, and a base64 text/plain body", () => {
  const raw = [
    "From: Alice <alice@example.com>",
    "To: Bob <bob@mail.example.net>, carol@mail.example.net",
    "Subject: Hello",
    "Message-ID: <m1@example.com>",
    "Date: Mon, 06 Jul 2026 09:00:00 +0000",
    "Content-Type: text/plain; charset=utf-8",
    "Content-Transfer-Encoding: base64",
    "",
    Buffer.from("Hello body", "utf8").toString("base64"),
  ].join(CRLF);
  const p = parseMime(raw);
  assert.deepEqual(p.from, [{ name: "Alice", email: "alice@example.com" }]);
  assert.equal(p.to.length, 2);
  assert.equal(p.to[1].email, "carol@mail.example.net");
  assert.equal(p.subject, "Hello");
  assert.equal(p.messageId, "<m1@example.com>");
  assert.equal(p.sentAt, Date.parse("2026-07-06T09:00:00Z"));
  assert.equal(p.textBody, "Hello body");
});

test("decodes quoted-printable bodies + RFC 2047 encoded-word subjects", () => {
  const raw = [
    "From: x@y.com",
    "Subject: =?UTF-8?B?" + Buffer.from("Café ☕", "utf8").toString("base64") + "?=",
    "Content-Type: text/plain; charset=utf-8",
    "Content-Transfer-Encoding: quoted-printable",
    "",
    "caf=C3=A9 =E2=98=95 done",
  ].join(CRLF);
  const p = parseMime(raw);
  assert.equal(p.subject, "Café ☕");
  assert.equal(p.textBody, "café ☕ done");
});

test("multipart/alternative yields both text and html", () => {
  const boundary = "BND1";
  const raw = [
    "From: x@y.com",
    "Subject: multi",
    `Content-Type: multipart/alternative; boundary="${boundary}"`,
    "",
    `--${boundary}`,
    "Content-Type: text/plain; charset=utf-8",
    "",
    "plain part",
    `--${boundary}`,
    "Content-Type: text/html; charset=utf-8",
    "",
    "<p>html part</p>",
    `--${boundary}--`,
    "",
  ].join(CRLF);
  const p = parseMime(raw);
  assert.equal(p.textBody, "plain part");
  assert.equal(p.htmlBody, "<p>html part</p>");
});

test("parseAddressList handles quoted names containing commas", () => {
  const list = parseAddressList('"Doe, Jane" <jane@x.com>, bob@y.com');
  assert.equal(list.length, 2);
  assert.equal(list[0].name, "Doe, Jane");
  assert.equal(list[0].email, "jane@x.com");
});

test("decodeHeaderValue passes plain ASCII through untouched", () => {
  assert.equal(decodeHeaderValue("Just a subject"), "Just a subject");
});

// The strongest check: build → parse is identity on the fields we model.
test("round-trips buildMime -> parseMime (text-only)", () => {
  const email = {
    from: [{ name: "Me", email: "me@mail.example.net" }],
    to: [{ name: "You", email: "you@example.com" }],
    subject: "Round trip ✓",
    textBody: "Body with unicode ☕ and a leading dot line.",
    messageId: "<rt@mail.example.net>",
    sentAt: Date.parse("2026-07-06T09:00:00Z"),
  };
  const p = parseMime(buildMime(email));
  assert.deepEqual(p.from, email.from);
  assert.deepEqual(p.to, email.to);
  assert.equal(p.subject, email.subject);
  assert.equal(p.messageId, email.messageId);
  assert.equal(p.sentAt, email.sentAt);
  assert.equal(p.textBody, email.textBody);
});

test("round-trips buildMime -> parseMime (multipart text+html)", () => {
  const email = {
    from: [{ email: "me@mail.example.net" }],
    to: [{ email: "you@example.com" }],
    subject: "Rich round trip",
    textBody: "plain fallback",
    htmlBody: "<p>rich <b>body</b></p>",
    messageId: "<rt2@mail.example.net>",
    inReplyTo: "<prev@example.com>",
    references: ["<prev@example.com>"],
    sentAt: 0,
  };
  const p = parseMime(buildMime(email));
  assert.equal(p.textBody, "plain fallback");
  assert.equal(p.htmlBody, "<p>rich <b>body</b></p>");
  assert.equal(p.inReplyTo, "<prev@example.com>");
  assert.deepEqual(p.references, ["<prev@example.com>"]);
});

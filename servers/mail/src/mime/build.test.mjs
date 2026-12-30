import assert from "node:assert/strict";
import { test } from "node:test";
import { buildMime, formatAddress, formatDate } from "./build.mjs";

const decodeB64 = (s) => Buffer.from(s.replace(/\r\n/g, ""), "base64").toString("utf8");

test("formatAddress renders name + email, encodes non-ASCII names", () => {
  assert.equal(formatAddress({ name: "Me", email: "me@x.com" }), "Me <me@x.com>");
  assert.equal(formatAddress({ name: null, email: "me@x.com" }), "me@x.com");
  assert.equal(formatAddress({ name: "José", email: "j@x.com" }), "=?UTF-8?B?Sm9zw6k=?= <j@x.com>");
});

test("formatDate is a deterministic RFC 5322 UTC date", () => {
  assert.equal(formatDate(Date.parse("2026-07-06T09:05:07Z")), "Mon, 06 Jul 2026 09:05:07 +0000");
});

test("text-only message: headers + base64 text/plain body", () => {
  const raw = buildMime({
    from: [{ name: "Me", email: "me@mail.example.net" }],
    to: [{ name: "You", email: "you@example.com" }],
    subject: "Hi",
    textBody: "Hello world",
    messageId: "<a@mail.example.net>",
    sentAt: Date.parse("2026-07-06T09:00:00Z"),
  });
  assert.match(raw, /^From: Me <me@mail\.example\.net>\r\n/);
  assert.match(raw, /\r\nTo: You <you@example\.com>\r\n/);
  assert.match(raw, /\r\nSubject: Hi\r\n/);
  assert.match(raw, /\r\nMessage-ID: <a@mail\.example\.net>\r\n/);
  assert.match(raw, /\r\nContent-Type: text\/plain; charset=utf-8\r\n/);
  const body = raw.split("\r\n\r\n").slice(1).join("\r\n\r\n");
  assert.equal(decodeB64(body), "Hello world");
});

test("multipart/alternative when both text and html present", () => {
  const raw = buildMime({
    from: [{ email: "me@mail.example.net" }],
    to: [{ email: "you@example.com" }],
    subject: "Rich",
    textBody: "plain fallback",
    htmlBody: "<p>rich</p>",
    messageId: "<multi@mail.example.net>",
    sentAt: 0,
  });
  const m = raw.match(/multipart\/alternative; boundary="([^"]+)"/);
  assert.ok(m, "has multipart boundary");
  const boundary = m[1];
  assert.ok(raw.includes(`--${boundary}\r\n`), "opens parts");
  assert.ok(raw.trimEnd().endsWith(`--${boundary}--`), "closes with terminal boundary");
  assert.ok(raw.includes("Content-Type: text/plain; charset=utf-8"));
  assert.ok(raw.includes("Content-Type: text/html; charset=utf-8"));
});

test("UTF-8 subject is RFC 2047 encoded; body round-trips through base64", () => {
  const raw = buildMime({
    from: [{ email: "me@mail.example.net" }],
    to: [{ email: "you@example.com" }],
    subject: "Café ☕",
    textBody: "unicode ☕ body",
    messageId: "<u@mail.example.net>",
    sentAt: 0,
  });
  assert.match(raw, /\r\nSubject: =\?UTF-8\?B\?[A-Za-z0-9+/=]+\?=\r\n/);
  const body = raw.split("\r\n\r\n").slice(1).join("\r\n\r\n");
  assert.equal(decodeB64(body), "unicode ☕ body");
});

test("In-Reply-To + References headers emitted for replies", () => {
  const raw = buildMime({
    from: [{ email: "me@mail.example.net" }],
    to: [{ email: "you@example.com" }],
    subject: "Re: x",
    textBody: "reply",
    messageId: "<r2@mail.example.net>",
    inReplyTo: "<r1@example.com>",
    references: ["<r1@example.com>"],
    sentAt: 0,
  });
  assert.match(raw, /\r\nIn-Reply-To: <r1@example\.com>\r\n/);
  assert.match(raw, /\r\nReferences: <r1@example\.com>\r\n/);
});

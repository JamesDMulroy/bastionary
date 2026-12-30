import test from "node:test";
import assert from "node:assert/strict";
import { buildReceived, countReceived, isLoop } from "./receivedHeader.mjs";

const base = {
  fromHelo: "mail.example.org",
  fromIp: "203.0.113.5",
  byHost: "mx.example.net",
  id: "abc123",
  forAddress: "user@example.net",
  date: "Tue, 01 Dec 2026 10:00:00 +0000",
};

test("output starts with the from clause and IPv4 literal", () => {
  const out = buildReceived(base);
  assert.ok(out.startsWith("Received: from mail.example.org ([203.0.113.5])"));
  assert.equal(
    out,
    "Received: from mail.example.org ([203.0.113.5])\r\n\tby mx.example.net\r\n\twith ESMTPS\r\n\tid abc123\r\n\tfor <user@example.net>;\r\n\tTue, 01 Dec 2026 10:00:00 +0000",
  );
});

test("IPv6 address is written as [IPv6:addr]", () => {
  const out = buildReceived({ ...base, fromIp: "2001:db8::1" });
  assert.ok(out.includes("([IPv6:2001:db8::1])"));
});

test("no forAddress means no for line", () => {
  const out = buildReceived({ ...base, forAddress: undefined });
  assert.ok(!out.includes("for <"));
  assert.ok(out.includes("id abc123;"));
});

test("a helo with a newline throws RangeError", () => {
  assert.throws(
    () => buildReceived({ ...base, fromHelo: "evil\r\nBcc: x" }),
    RangeError,
  );
  assert.throws(() => buildReceived({ ...base, fromHelo: "a\nb" }), RangeError);
});

test("angle brackets are rejected except in forAddress rules", () => {
  assert.throws(() => buildReceived({ ...base, byHost: "a<b" }), RangeError);
  assert.throws(() => buildReceived({ ...base, id: "a>b" }), RangeError);
  assert.throws(
    () => buildReceived({ ...base, forAddress: "a\r\nb@example.net" }),
    RangeError,
  );
  assert.doesNotThrow(() =>
    buildReceived({ ...base, forAddress: "a<b@example.net" }),
  );
});

test("countReceived counts folded headers once", () => {
  const text =
    "Received: from a ([192.0.2.1])\r\n\tby b\r\n\twith ESMTPS\r\n" +
    "Received: from c ([192.0.2.2])\r\n\tby d\r\n" +
    "Subject: Received: not a header\r\n" +
    "\r\nReceived: in body\r\n";
  assert.equal(countReceived(text), 2);
});

test("isLoop is true at 26 headers", () => {
  const one = buildReceived(base) + "\r\n";
  assert.equal(isLoop(one.repeat(25)), false);
  assert.equal(isLoop(one.repeat(26)), true);
  assert.equal(isLoop(one.repeat(3), 2), true);
});

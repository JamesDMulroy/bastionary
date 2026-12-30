import assert from "node:assert/strict";
import { test } from "node:test";
import { validateForwardAddress } from "./address.mjs";

const OWN = "me@mail.example.net";

function addressOfLength(total) {
  const local = "a".repeat(64);
  const remaining = total - local.length - 1;
  const lastLabel = remaining - (60 + 1 + 60 + 1) - ".com".length;
  const address = `${local}@${"b".repeat(60)}.${"c".repeat(60)}.${"d".repeat(lastLabel)}.com`;
  assert.equal(address.length, total);
  return address;
}

function assertRejected(address, reason, own = OWN) {
  assert.deepEqual(validateForwardAddress(address, own), { ok: false, reason });
}

test("a plain address is accepted unchanged", () => {
  assert.deepEqual(validateForwardAddress("alice@example.com", OWN), {
    ok: true,
    address: "alice@example.com",
  });
});

test("the address is lower-cased", () => {
  assert.deepEqual(validateForwardAddress("A@B.com", OWN), { ok: true, address: "a@b.com" });
});

test("surrounding whitespace is trimmed", () => {
  assert.deepEqual(validateForwardAddress("  Alice@Example.COM \t", OWN), {
    ok: true,
    address: "alice@example.com",
  });
});

test("plus-tagged and dotted local parts and subdomains are accepted", () => {
  assert.deepEqual(validateForwardAddress("first.last+tag@mail.example.co.uk", OWN), {
    ok: true,
    address: "first.last+tag@mail.example.co.uk",
  });
});

test("empty and whitespace-only input is rejected as empty", () => {
  assertRejected("", "empty");
  assertRejected("   ", "empty");
  assertRejected(" \t ", "empty");
});

test("an address of exactly 254 characters is accepted", () => {
  const address = addressOfLength(254);
  assert.deepEqual(validateForwardAddress(address, OWN), { ok: true, address });
});

test("an address over 254 characters is rejected as too_long", () => {
  assertRejected(addressOfLength(255), "too_long");
});

test("a missing, repeated, or dangling @ is bad_syntax", () => {
  assertRejected("alice.example.com", "bad_syntax");
  assertRejected("a@b@example.com", "bad_syntax");
  assertRejected("@example.com", "bad_syntax");
  assertRejected("alice@", "bad_syntax");
  assertRejected("@", "bad_syntax");
});

test("a domain without a dot is bad_syntax", () => {
  assertRejected("alice@localhost", "bad_syntax");
});

test("internal whitespace is bad_syntax", () => {
  assertRejected("al ice@example.com", "bad_syntax");
  assertRejected("alice@exa mple.com", "bad_syntax");
  assertRejected("alice\t@example.com", "bad_syntax");
});

test("commas and semicolons (address lists) are bad_syntax", () => {
  assertRejected("a@example.com,b@example.com", "bad_syntax");
  assertRejected("a@example.com;b@example.com", "bad_syntax");
  assertRejected("a,b@example.com", "bad_syntax");
  assertRejected("a@example.com,", "bad_syntax");
});

test("angle brackets are bad_syntax", () => {
  assertRejected("<a@example.com>", "bad_syntax");
  assertRejected("Alice <a@example.com>", "bad_syntax");
  assertRejected("a<b@example.com", "bad_syntax");
  assertRejected("a@example.com>", "bad_syntax");
});

test("control characters CR, LF, and NUL are bad_syntax", () => {
  assertRejected("a\r@example.com", "bad_syntax");
  assertRejected("a\n@example.com", "bad_syntax");
  assertRejected("a\0@example.com", "bad_syntax");
  assertRejected("a@exam\0ple.com", "bad_syntax");
});

test("a header-injection attempt is bad_syntax", () => {
  assertRejected("a@b.com\r\nBcc: x@y.com", "bad_syntax");
  assertRejected("a@b.com\nBcc: x@y.com", "bad_syntax");
  assertRejected("a@b.com\rBcc: x@y.com", "bad_syntax");
});

test("the user's own address is rejected as self, case-insensitively", () => {
  assertRejected("me@mail.example.net", "self");
  assertRejected("ME@Mail.Example.NET", "self");
  assertRejected("  Me@mail.example.net ", "self");
});

test("self comparison ignores the case of ownEmail", () => {
  assertRejected("me@mail.example.net", "self", "Me@Mail.Example.net");
});

test("a different address on the same domain is not self", () => {
  assert.deepEqual(validateForwardAddress("you@mail.example.net", OWN), {
    ok: true,
    address: "you@mail.example.net",
  });
});

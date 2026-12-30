import test from "node:test";
import assert from "node:assert/strict";
import {
  makeMessageId,
  isValidMessageId,
  domainOfMessageId,
} from "./messageId.mjs";

test("makeMessageId builds a valid id ending with the domain", () => {
  const id = makeMessageId("mail.example.com", 1700000000000, () => 0.5);
  assert.equal(isValidMessageId(id), true);
  assert.ok(id.endsWith("@mail.example.com>"));
  assert.ok(id.startsWith("<" + (1700000000000).toString(36) + "."));
});

test("makeMessageId random part is 12 base36 chars", () => {
  const id = makeMessageId("x.test", 1, () => 0.5);
  const random = id.slice(1, id.indexOf("@")).split(".")[1];
  assert.match(random, /^[0-9a-z]{12}$/);
});

test("different rand values give different ids", () => {
  const a = makeMessageId("mail.example.com", 1700000000000, () => 0.25);
  const b = makeMessageId("mail.example.com", 1700000000000, () => 0.75);
  assert.notEqual(a, b);
});

test("empty or non-string domain throws TypeError", () => {
  assert.throws(() => makeMessageId(""), TypeError);
  assert.throws(() => makeMessageId(42), TypeError);
});

test("domain with illegal characters throws RangeError", () => {
  assert.throws(() => makeMessageId("a b"), RangeError);
  assert.throws(() => makeMessageId("a@b"), RangeError);
});

test("isValidMessageId rejects spaces, extra @ and brackets", () => {
  assert.equal(isValidMessageId("<a b@x>"), false);
  assert.equal(isValidMessageId("<a@b@x>"), false);
  assert.equal(isValidMessageId("<a<b@x>"), false);
  assert.equal(isValidMessageId("a@x"), false);
  assert.equal(isValidMessageId("<@x>"), false);
  assert.equal(isValidMessageId(`<${"a".repeat(65)}@x>`), false);
  assert.equal(isValidMessageId(`<${"a".repeat(64)}@x>`), true);
  assert.equal(isValidMessageId(null), false);
});

test("domainOfMessageId returns lower-cased domain or null", () => {
  assert.equal(domainOfMessageId("<x@Example.COM>"), "example.com");
  assert.equal(domainOfMessageId("<x y@z>"), null);
});

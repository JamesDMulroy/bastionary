import test from "node:test";
import assert from "node:assert/strict";
import { sameMailbox } from "./address.mjs";

test("sameMailbox ignores case and surrounding whitespace", () => {
  assert.equal(sameMailbox("A@X.test", " a@x.TEST "), true);
});

test("sameMailbox is false for different addresses", () => {
  assert.equal(sameMailbox("a@x.test", "b@x.test"), false);
});

test("sameMailbox is false for empty strings", () => {
  assert.equal(sameMailbox("", ""), false);
});

test("sameMailbox is false for non-strings", () => {
  assert.equal(sameMailbox(null, "a@x.test"), false);
});

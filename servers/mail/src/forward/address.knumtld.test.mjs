import test from "node:test";
import assert from "node:assert/strict";
import { validateForwardAddress } from "./address.mjs";

const own = "me@mine.test";

test("numeric last domain label is bad_syntax", () => {
  const expected = validateForwardAddress("nodomain", own);
  assert.deepEqual(validateForwardAddress("a@x.123", own), expected);
  assert.deepEqual(validateForwardAddress("a@10.0.0.1", own), expected);
});

test("alphabetic last domain label is still accepted", () => {
  assert.deepEqual(validateForwardAddress("a@x.test", own), { ok: true, address: "a@x.test" });
  assert.deepEqual(validateForwardAddress("b@x.test", own), { ok: true, address: "b@x.test" });
});

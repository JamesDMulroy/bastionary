import test from "node:test";
import assert from "node:assert/strict";
import { validateForwardAddress } from "./address.mjs";

const own = "me@mine.test";

test("dot misuse in the local part gives the same result as bad syntax", () => {
  const bad = validateForwardAddress("nodomain", own);
  assert.deepEqual(bad, { ok: false, reason: "bad_syntax" });
  assert.deepEqual(validateForwardAddress("a..b@x.test", own), bad);
  assert.deepEqual(validateForwardAddress(".ab@x.test", own), bad);
  assert.deepEqual(validateForwardAddress("ab.@x.test", own), bad);
});

test("a single inner dot in the local part stays valid", () => {
  const dotted = validateForwardAddress("a.b@x.test", own);
  const plain = validateForwardAddress("ab@x.test", own);
  assert.equal(dotted.ok, plain.ok);
  assert.deepEqual(dotted, { ok: true, address: "a.b@x.test" });
  assert.deepEqual(plain, { ok: true, address: "ab@x.test" });
});

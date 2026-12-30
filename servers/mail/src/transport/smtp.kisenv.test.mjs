import test from "node:test";
import assert from "node:assert/strict";
import { isEnvelopeAddress } from "./smtp.mjs";

test("isEnvelopeAddress accepts a plain address", () => {
  assert.equal(isEnvelopeAddress("a@x.test"), true);
});

test("isEnvelopeAddress rejects malformed addresses without throwing", () => {
  for (const bad of ["", "a", "a@@x.test", "a b@x.test", "a@x.test\n", 5, "a@" + "x".repeat(260)]) {
    assert.equal(isEnvelopeAddress(bad), false);
  }
});

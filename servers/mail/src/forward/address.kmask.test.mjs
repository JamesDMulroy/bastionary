import test from "node:test";
import assert from "node:assert/strict";
import { maskAddress } from "./address.mjs";

test("maskAddress keeps the first local character and the domain", () => {
  assert.equal(maskAddress("alice@x.test"), "a***@x.test");
});

test("maskAddress hides a one character local part", () => {
  assert.equal(maskAddress("a@x.test"), "*@x.test");
});

test("maskAddress hides anything without a single usable @", () => {
  assert.equal(maskAddress("nodomain"), "***");
  assert.equal(maskAddress(5), "***");
  assert.equal(maskAddress("a@b@x.test"), "***");
  assert.equal(maskAddress("@x.test"), "***");
  assert.equal(maskAddress("alice@"), "***");
});

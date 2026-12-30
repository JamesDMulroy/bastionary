import test from "node:test";
import assert from "node:assert/strict";
import { normalizeForwardAddress } from "./address.mjs";

test("normalizeForwardAddress trims and lower-cases only the domain", () => {
  assert.equal(normalizeForwardAddress("  Bob@EXAMPLE.Com "), "Bob@example.com");
});

test("normalizeForwardAddress leaves an address without a domain unchanged", () => {
  assert.equal(normalizeForwardAddress("nodomain"), "nodomain");
});

test("normalizeForwardAddress returns an empty string for a non-string", () => {
  assert.equal(normalizeForwardAddress(null), "");
});

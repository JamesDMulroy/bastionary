import test from "node:test";
import assert from "node:assert/strict";
import { forwardDomain } from "./address.mjs";

test("forwardDomain lower-cases the text after the last @", () => {
  assert.equal(forwardDomain("A@Example.COM"), "example.com");
  assert.equal(forwardDomain("a@b@c.test"), "c.test");
});

test("forwardDomain returns empty string for no @ or non-string input", () => {
  assert.equal(forwardDomain("nodomain"), "");
  assert.equal(forwardDomain(42), "");
});

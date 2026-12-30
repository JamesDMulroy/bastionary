import test from "node:test";
import assert from "node:assert/strict";
import { assertEnvelopeAddress } from "./smtp.mjs";

test("assertEnvelopeAddress accepts a plain address", () => {
  assert.doesNotThrow(() => assertEnvelopeAddress("a@x.test", "from"));
});

test("assertEnvelopeAddress rejects empty, spaced and injected addresses", () => {
  assert.throws(() => assertEnvelopeAddress("", "from"));
  assert.throws(() => assertEnvelopeAddress("a b@x.test", "from"));
  assert.throws(() => assertEnvelopeAddress("a@x.test\r\nRCPT TO:<z@x.test>", "from"));
});

test("assertEnvelopeAddress error message names the role", () => {
  assert.throws(() => assertEnvelopeAddress("", "from"), (err) => {
    assert.ok(err instanceof Error);
    assert.ok(err.message.includes("from"));
    return true;
  });
});

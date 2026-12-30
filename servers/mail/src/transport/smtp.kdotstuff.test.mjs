import test from "node:test";
import assert from "node:assert/strict";
import { dotStuff } from "./smtp.mjs";

test("dotStuff still stuffs a leading dot after CRLF", () => {
  assert.equal(dotStuff("a\r\n.b"), "a\r\n..b\r\n.\r\n");
});

test("dotStuff rejects non-string input with TypeError", () => {
  const expected = { name: "TypeError", message: "dotStuff needs a string" };
  assert.throws(() => dotStuff(5), TypeError);
  assert.throws(() => dotStuff(null), TypeError);
  assert.throws(() => dotStuff(undefined), TypeError);
  assert.throws(() => dotStuff(5), expected);
  assert.throws(() => dotStuff(null), expected);
  assert.throws(() => dotStuff(undefined), expected);
});

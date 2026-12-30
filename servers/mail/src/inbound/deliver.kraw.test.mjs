import test from "node:test";
import assert from "node:assert/strict";
import { forwardedRaw } from "./deliver.mjs";

test("forwardedRaw prepends the loop marker line", () => {
  assert.equal(
    forwardedRaw("Subject: a\r\n\r\nb"),
    "X-Bastionary-Forwarded: 1\r\nSubject: a\r\n\r\nb",
  );
});

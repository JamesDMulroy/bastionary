import test from "node:test";
import assert from "node:assert/strict";
import { hasForwardedMarker } from "./deliver.mjs";

test("hasForwardedMarker is true for the marker in the header block", () => {
  assert.equal(hasForwardedMarker("X-Bastionary-Forwarded: 1\r\nSubject: a\r\n\r\nbody"), true);
});

test("hasForwardedMarker ignores header name case", () => {
  assert.equal(hasForwardedMarker("x-bastionary-forwarded: 1\r\nSubject: a\r\n\r\nbody"), true);
});

test("hasForwardedMarker is false when the marker is only in the body", () => {
  assert.equal(hasForwardedMarker("Subject: a\r\n\r\nX-Bastionary-Forwarded: 1"), false);
});

test("hasForwardedMarker is false for an empty message", () => {
  assert.equal(hasForwardedMarker(""), false);
});

test("hasForwardedMarker works with bare LF line ends", () => {
  assert.equal(hasForwardedMarker("Subject: a\nX-Bastionary-Forwarded: 1\n\nbody"), true);
  assert.equal(hasForwardedMarker("Subject: a\n\nX-Bastionary-Forwarded: 1\n"), false);
});

import test from "node:test";
import assert from "node:assert/strict";
import { formatDate, parseDate } from "./dateHeader.mjs";

test("formatDate formats UTC by default", () => {
  const d = new Date(Date.UTC(2023, 10, 14, 22, 13, 20));
  assert.equal(formatDate(d), "Tue, 14 Nov 2023 22:13:20 +0000");
});

test("formatDate applies a fixed offset", () => {
  const d = new Date(Date.UTC(2023, 10, 14, 22, 13, 20));
  assert.equal(formatDate(d, 330), "Wed, 15 Nov 2023 03:43:20 +0530");
  assert.equal(formatDate(d, -90), "Tue, 14 Nov 2023 20:43:20 -0130");
});

test("parseDate handles numeric zones", () => {
  const d = parseDate("Tue, 14 Nov 2023 22:13:20 +0100");
  assert.ok(d instanceof Date);
  assert.equal(d.toISOString(), "2023-11-14T21:13:20.000Z");
});

test("parseDate handles GMT and UT", () => {
  assert.equal(
    parseDate("Tue, 14 Nov 2023 22:13:20 GMT").toISOString(),
    "2023-11-14T22:13:20.000Z",
  );
  assert.equal(
    parseDate("Tue, 14 Nov 2023 22:13:20 UT").toISOString(),
    "2023-11-14T22:13:20.000Z",
  );
});

test("parseDate rejects invalid input", () => {
  assert.equal(parseDate("not a date"), null);
  assert.equal(parseDate("32 Jan 2023 00:00:00 +0000"), null);
  assert.equal(parseDate("30 Feb 2023 00:00:00 +0000"), null);
  assert.equal(parseDate("14 Nov 2023 24:00:00 +0000"), null);
  assert.equal(parseDate("14 Nov 2023 22:60:00 +0000"), null);
  assert.equal(parseDate(42), null);
});

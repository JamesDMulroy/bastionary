import test from "node:test";
import assert from "node:assert/strict";
import { normalizeEventFilter } from "./calendarFilter.mjs";

test("undefined filter yields an empty query", () => {
  assert.deepEqual(normalizeEventFilter(undefined), {});
});

test("inCalendar becomes a single calendarIds entry", () => {
  assert.deepEqual(normalizeEventFilter({ inCalendar: "c1" }), {
    calendarIds: ["c1"],
  });
});

test("inCalendars is passed through as calendarIds", () => {
  assert.deepEqual(normalizeEventFilter({ inCalendars: ["c1", "c2"] }), {
    calendarIds: ["c1", "c2"],
  });
});

test("inCalendar and inCalendars merge and de-duplicate", () => {
  const result = normalizeEventFilter({
    inCalendar: "c1",
    inCalendars: ["c2", "c1", "c2"],
  });
  assert.deepEqual(result, { calendarIds: ["c1", "c2"] });
});

test("after and before ISO strings become epoch milliseconds", () => {
  const after = "2026-01-01T00:00:00Z";
  const before = "2026-02-01T12:30:00Z";
  assert.deepEqual(normalizeEventFilter({ after, before }), {
    after: Date.parse(after),
    before: Date.parse(before),
  });
});

test("AND node merges the output of its children", () => {
  const after = "2026-03-01T00:00:00Z";
  const before = "2026-04-01T00:00:00Z";
  const result = normalizeEventFilter({
    operator: "AND",
    conditions: [
      { inCalendar: "c1" },
      { inCalendars: ["c2", "c1"] },
      { after },
      { before },
    ],
  });
  assert.deepEqual(result, {
    calendarIds: ["c1", "c2"],
    after: Date.parse(after),
    before: Date.parse(before),
  });
});

test("invalid after date throws invalidArguments", () => {
  assert.throws(
    () => normalizeEventFilter({ after: "not-a-date" }),
    (err) => err instanceof Error && err.message.startsWith("invalidArguments"),
  );
});

test("invalid before date throws invalidArguments", () => {
  assert.throws(
    () => normalizeEventFilter({ before: "yesterday-ish" }),
    (err) => err instanceof Error && err.message.startsWith("invalidArguments"),
  );
});

test("invalid date nested in an AND node throws invalidArguments", () => {
  assert.throws(
    () =>
      normalizeEventFilter({
        operator: "AND",
        conditions: [{ inCalendar: "c1" }, { after: "garbage" }],
      }),
    (err) => err instanceof Error && err.message.startsWith("invalidArguments"),
  );
});

test("OR node throws unsupportedFilter", () => {
  assert.throws(
    () =>
      normalizeEventFilter({
        operator: "OR",
        conditions: [{ inCalendar: "c1" }, { inCalendar: "c2" }],
      }),
    (err) => err instanceof Error && err.message.startsWith("unsupportedFilter"),
  );
});

test("NOT node throws unsupportedFilter", () => {
  assert.throws(
    () =>
      normalizeEventFilter({
        operator: "NOT",
        conditions: [{ inCalendar: "c1" }],
      }),
    (err) => err instanceof Error && err.message.startsWith("unsupportedFilter"),
  );
});

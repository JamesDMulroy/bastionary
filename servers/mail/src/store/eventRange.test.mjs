import assert from "node:assert/strict";
import { test } from "node:test";
import { eventRange } from "./events.mjs";

const at = (iso) => Date.parse(iso);
const weekly = (extra = {}) => ({
  start: "2027-01-05T10:00:00Z", duration: "PT1H",
  recurrenceRules: [{ "@type": "RecurrenceRule", frequency: "weekly", count: 3, ...extra }],
});

test("a COUNT rule ends near its last occurrence, not forever", () => {
  const { startMs, endMs } = eventRange(weekly());
  assert.equal(startMs, at("2027-01-05T10:00:00Z"));
  assert.ok(endMs >= at("2027-01-19T11:00:00Z"), "covers the third week");
  assert.ok(endMs < at("2027-02-01T00:00:00Z"), "stops before February");
});

test("weekly by plain weekday is bounded; nth weekday and other parts stay open", () => {
  const byDay = [{ "@type": "NDay", day: "tu" }, { "@type": "NDay", day: "th" }];
  assert.ok(eventRange(weekly({ byDay })).endMs < at("2027-02-01T00:00:00Z"));
  assert.equal(eventRange(weekly({ byDay: [{ "@type": "NDay", day: "tu", nthOfPeriod: 1 }] })).endMs, 8.64e15);
  assert.equal(eventRange(weekly({ byMonthDay: [5] })).endMs, 8.64e15);
});

test("monthly COUNT is bounded generously, open rules stay open, UNTIL still wins", () => {
  const monthly = { ...weekly(), recurrenceRules: [{ frequency: "monthly", count: 2 }] };
  const m = eventRange(monthly).endMs;
  assert.ok(m >= at("2027-02-05T11:00:00Z") && m < at("2027-06-01T00:00:00Z"));
  const open = { ...weekly(), recurrenceRules: [{ frequency: "daily" }] };
  assert.equal(eventRange(open).endMs, 8.64e15);
  const until = eventRange(weekly({ count: undefined, until: "2027-01-12T10:00:00Z" })).endMs;
  assert.ok(until >= at("2027-01-12T11:00:00Z") && until < at("2027-01-20T00:00:00Z"));
});

test("a moved occurrence widens the span to where it went", () => {
  const ev = { ...weekly(), recurrenceOverrides: { "2027-01-19T10:00:00Z": { start: "2027-03-02T10:00:00Z" } } };
  assert.ok(eventRange(ev).endMs >= at("2027-03-02T11:00:00Z"));
});

test("a single event spans its own duration", () => {
  const { startMs, endMs } = eventRange({ start: "2027-01-05T10:00:00Z", duration: "PT30M" });
  assert.equal(endMs - startMs, 30 * 60000);
});

test("months some years lack, Feb 29 and bad numbers stay open-ended", () => {
  const rule = (start, r) => eventRange({ start, duration: "PT1H", recurrenceRules: [{ count: 3, ...r }] }).endMs;
  assert.equal(rule("2028-02-29T10:00:00Z", { frequency: "monthly", interval: 12 }), 8.64e15);
  assert.equal(rule("2027-01-31T10:00:00Z", { frequency: "monthly", interval: 2 }), 8.64e15);
  assert.equal(rule("2028-02-29T10:00:00Z", { frequency: "yearly" }), 8.64e15);
  assert.ok(rule("2027-03-01T10:00:00Z", { frequency: "yearly" }) < at("2031-01-01T00:00:00Z"));
  assert.equal(rule("2027-01-05T10:00:00Z", { frequency: "daily", interval: "x" }), 8.64e15);
  assert.equal(rule("2027-01-05T10:00:00Z", { frequency: "daily", interval: 1e300 }), 8.64e15);
  assert.equal(eventRange({ ...weekly(), recurrenceRules: ["junk"] }).endMs, 8.64e15);
});

test("an override that only lengthens an occurrence widens the span", () => {
  const ev = { ...weekly(), recurrenceOverrides: { "2027-01-19T10:00:00Z": { duration: "P3D" } } };
  assert.ok(eventRange(ev).endMs >= at("2027-01-22T10:00:00Z"));
});

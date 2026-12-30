import test from "node:test";
import assert from "node:assert/strict";
import {
  RETRY_MINUTES,
  nextRetryAt,
  bounceDeadline,
  isPermanentFailure,
} from "./retrySchedule.mjs";

const MIN = 60 * 1000;
const DAY = 24 * 60 * MIN;

test("after attempt 0 the retry is now + 5 minutes", () => {
  const queued = 1_000_000;
  const now = queued + 1000;
  assert.equal(nextRetryAt(queued, 0, now), now + 5 * MIN);
});

test("attempt 10 gives null", () => {
  assert.equal(RETRY_MINUTES.length, 10);
  assert.equal(nextRetryAt(0, 10, 1000), null);
});

test("a retry past the 5 day deadline gives null", () => {
  const queued = 0;
  const now = 5 * DAY - 10 * MIN;
  assert.equal(nextRetryAt(queued, 0, now), now + 5 * MIN);
  assert.equal(nextRetryAt(queued, 0, now + 6 * MIN), null);
});

test("isPermanentFailure classifies SMTP codes", () => {
  assert.equal(isPermanentFailure(550), true);
  assert.equal(isPermanentFailure(552), true);
  assert.equal(isPermanentFailure(500), true);
  assert.equal(isPermanentFailure(599), true);
  assert.equal(isPermanentFailure(451), false);
  assert.equal(isPermanentFailure(600), false);
  assert.equal(isPermanentFailure("x"), false);
});

test("bounceDeadline adds exactly 5 days", () => {
  assert.equal(bounceDeadline(1000), 1000 + 5 * DAY);
  assert.equal(bounceDeadline(1000, 2), 1000 + 2 * DAY);
});

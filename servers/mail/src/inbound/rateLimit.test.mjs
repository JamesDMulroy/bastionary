import test from "node:test";
import assert from "node:assert/strict";
import { createRateLimiter } from "./rateLimit.mjs";

function makeClock(start = 1_000_000) {
  let t = start;
  return {
    now: () => t,
    advance: (ms) => {
      t += ms;
    },
  };
}

test("three takes succeed, fourth fails with retryAfterMs 1000", () => {
  const clock = makeClock();
  const rl = createRateLimiter({ capacity: 3, refillPerSecond: 1, now: clock.now });
  assert.deepEqual(rl.take("a"), { ok: true, remaining: 2 });
  assert.deepEqual(rl.take("a"), { ok: true, remaining: 1 });
  assert.deepEqual(rl.take("a"), { ok: true, remaining: 0 });
  assert.deepEqual(rl.take("a"), { ok: false, retryAfterMs: 1000 });
});

test("after one second one take succeeds", () => {
  const clock = makeClock();
  const rl = createRateLimiter({ capacity: 3, refillPerSecond: 1, now: clock.now });
  for (let i = 0; i < 3; i++) rl.take("a");
  assert.equal(rl.take("a").ok, false);
  clock.advance(1000);
  assert.deepEqual(rl.take("a"), { ok: true, remaining: 0 });
  assert.equal(rl.take("a").ok, false);
});

test("retryAfterMs is rounded up to whole milliseconds", () => {
  const clock = makeClock();
  const rl = createRateLimiter({ capacity: 3, refillPerSecond: 1, now: clock.now });
  for (let i = 0; i < 3; i++) rl.take("a");
  clock.advance(400);
  assert.deepEqual(rl.take("a"), { ok: false, retryAfterMs: 600 });
  const fast = createRateLimiter({ capacity: 1, refillPerSecond: 3, now: clock.now });
  fast.take("k");
  assert.deepEqual(fast.take("k"), { ok: false, retryAfterMs: 334 });
});

test("keys are independent", () => {
  const clock = makeClock();
  const rl = createRateLimiter({ capacity: 3, refillPerSecond: 1, now: clock.now });
  for (let i = 0; i < 3; i++) rl.take("a");
  assert.equal(rl.take("a").ok, false);
  assert.deepEqual(rl.take("b"), { ok: true, remaining: 2 });
});

test("peek does not consume", () => {
  const clock = makeClock();
  const rl = createRateLimiter({ capacity: 3, refillPerSecond: 1, now: clock.now });
  assert.equal(rl.peek("a").remaining, 3);
  assert.equal(rl.peek("a").remaining, 3);
  rl.take("a");
  assert.equal(rl.peek("a").remaining, 2);
  assert.equal(rl.peek("a").remaining, 2);
  assert.deepEqual(rl.take("a"), { ok: true, remaining: 1 });
});

test("tokens refill up to capacity only", () => {
  const clock = makeClock();
  const rl = createRateLimiter({ capacity: 3, refillPerSecond: 1, now: clock.now });
  rl.take("a");
  clock.advance(60_000);
  assert.equal(rl.peek("a").remaining, 3);
});

test("cost above capacity fails", () => {
  const clock = makeClock();
  const rl = createRateLimiter({ capacity: 3, refillPerSecond: 1, now: clock.now });
  const res = rl.take("a", 5);
  assert.equal(res.ok, false);
  assert.equal(rl.peek("a").remaining, 3);
});

test("size drops idle full buckets", () => {
  const clock = makeClock();
  const rl = createRateLimiter({ capacity: 3, refillPerSecond: 1, now: clock.now });
  rl.take("a");
  rl.take("b");
  assert.equal(rl.size(), 2);
  clock.advance(1000);
  assert.equal(rl.size(), 0);
});

test("RangeError on bad config", () => {
  assert.throws(() => createRateLimiter({ capacity: 0, refillPerSecond: 1 }), RangeError);
  assert.throws(() => createRateLimiter({ capacity: 3, refillPerSecond: 0 }), RangeError);
  assert.throws(() => createRateLimiter({ capacity: 3, refillPerSecond: -1 }), RangeError);
});

import test from "node:test";
import assert from "node:assert/strict";
import { createGreylist } from "./greylist.mjs";

const MIN = 60 * 1000;

function setup(options = {}) {
  const clock = { t: 1_000_000 };
  const greylist = createGreylist({ ...options, now: () => clock.t });
  return { clock, greylist };
}

test("first contact defers", () => {
  const { greylist } = setup();
  assert.deepEqual(greylist.check("192.0.2.10", "a@example.org", "b@example.net"), {
    action: "defer",
    retryAfterMs: 300000,
  });
});

test("a retry after 6 minutes accepts", () => {
  const { clock, greylist } = setup();
  greylist.check("192.0.2.10", "a@example.org", "b@example.net");
  clock.t += 6 * MIN;
  assert.deepEqual(greylist.check("192.0.2.10", "a@example.org", "b@example.net"), {
    action: "accept",
  });
});

test("a retry after 2 minutes defers with remaining about 3 minutes", () => {
  const { clock, greylist } = setup();
  greylist.check("192.0.2.10", "a@example.org", "b@example.net");
  clock.t += 2 * MIN;
  assert.deepEqual(greylist.check("192.0.2.10", "a@example.org", "b@example.net"), {
    action: "defer",
    retryAfterMs: 3 * MIN,
  });
});

test("a retry exactly at delayMs accepts", () => {
  const { clock, greylist } = setup({ delayMs: 1000 });
  greylist.check("192.0.2.10", "a@example.org", "b@example.net");
  clock.t += 1000;
  assert.equal(greylist.check("192.0.2.10", "a@example.org", "b@example.net").action, "accept");
});

test("another host in the same /24 shares the triple", () => {
  const { clock, greylist } = setup();
  greylist.check("192.0.2.10", "a@example.org", "b@example.net");
  clock.t += 6 * MIN;
  assert.equal(greylist.check("192.0.2.200", "a@example.org", "b@example.net").action, "accept");
  assert.equal(greylist.check("192.0.3.10", "a@example.org", "b@example.net").action, "defer");
});

test("sender and recipient are case-insensitive", () => {
  const { clock, greylist } = setup();
  greylist.check("192.0.2.10", "A@Example.org", "B@Example.net");
  clock.t += 6 * MIN;
  assert.equal(greylist.check("192.0.2.10", "a@example.org", "b@example.net").action, "accept");
});

test("empty sender always accepts", () => {
  const { greylist } = setup();
  assert.deepEqual(greylist.check("192.0.2.10", "", "b@example.net"), { action: "accept" });
});

test("non-IPv4 text is used as is", () => {
  const { clock, greylist } = setup();
  greylist.check("2001:db8::1", "a@example.org", "b@example.net");
  clock.t += 6 * MIN;
  assert.equal(greylist.check("2001:db8::2", "a@example.org", "b@example.net").action, "defer");
  assert.equal(greylist.check("2001:db8::1", "a@example.org", "b@example.net").action, "accept");
});

test("an accepted triple expires after expireMs", () => {
  const { clock, greylist } = setup({ expireMs: 10 * MIN });
  greylist.check("192.0.2.10", "a@example.org", "b@example.net");
  clock.t += 6 * MIN;
  assert.equal(greylist.check("192.0.2.10", "a@example.org", "b@example.net").action, "accept");
  clock.t += 9 * MIN;
  assert.equal(greylist.check("192.0.2.10", "a@example.org", "b@example.net").action, "accept");
  clock.t += 11 * MIN;
  assert.equal(greylist.check("192.0.2.10", "a@example.org", "b@example.net").action, "defer");
});

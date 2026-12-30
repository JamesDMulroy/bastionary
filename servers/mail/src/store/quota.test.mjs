import test from "node:test";
import assert from "node:assert/strict";
import { checkQuota, formatBytes } from "./quota.mjs";

test("50 of 100 used with 10 incoming is ok", () => {
  const r = checkQuota({ usedBytes: 50, limitBytes: 100, incomingBytes: 10 });
  assert.equal(r.ok, true);
  assert.equal(r.level, "ok");
  assert.equal(r.percentUsed, 50);
  assert.equal(r.remainingBytes, 50);
});

test("85 of 100 used is warn", () => {
  const r = checkQuota({ usedBytes: 85, limitBytes: 100, incomingBytes: 0 });
  assert.equal(r.ok, true);
  assert.equal(r.level, "warn");
});

test("100 of 100 used is full and not ok", () => {
  const r = checkQuota({ usedBytes: 100, limitBytes: 100, incomingBytes: 1 });
  assert.equal(r.ok, false);
  assert.equal(r.level, "full");
  assert.equal(r.remainingBytes, 0);
});

test("95 used with 10 incoming is not ok", () => {
  const r = checkQuota({ usedBytes: 95, limitBytes: 100, incomingBytes: 10 });
  assert.equal(r.ok, false);
  assert.equal(r.level, "warn");
});

test("limit 0 or null is unlimited", () => {
  for (const limitBytes of [0, null]) {
    const r = checkQuota({ usedBytes: 1e12, limitBytes, incomingBytes: 5 });
    assert.equal(r.ok, true);
    assert.equal(r.percentUsed, 0);
    assert.equal(r.remainingBytes, Infinity);
    assert.equal(r.level, "ok");
  }
});

test("negative input throws RangeError", () => {
  assert.throws(
    () => checkQuota({ usedBytes: -1, limitBytes: 100, incomingBytes: 0 }),
    RangeError,
  );
  assert.throws(
    () => checkQuota({ usedBytes: 1, limitBytes: -100, incomingBytes: 0 }),
    RangeError,
  );
  assert.throws(
    () => checkQuota({ usedBytes: 1, limitBytes: 100, incomingBytes: -5 }),
    RangeError,
  );
  assert.throws(() => formatBytes(-1), RangeError);
});

test("formatBytes uses 1024 steps with one decimal", () => {
  assert.equal(formatBytes(1536), "1.5 KB");
  assert.equal(formatBytes(1572864), "1.5 MB");
});

test("formatBytes(0) is '0 B'", () => {
  assert.equal(formatBytes(0), "0 B");
});

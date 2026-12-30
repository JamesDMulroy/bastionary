import assert from "node:assert/strict";
import { test } from "node:test";
import { classifyInbound } from "./spamPolicy.mjs";

const off = { mode: "off" };
const standard = { mode: "standard" };
const strict = { mode: "strict" };

const allPass = { spf: "pass", dkim: "pass", dmarc: "pass" };

test("off mode is never junk, even when everything fails", () => {
  const result = classifyInbound(
    { spf: "fail", dkim: "fail", dmarc: "fail", policy: "reject" },
    off,
  );
  assert.equal(result.junk, false);
  assert.deepEqual(result.reasons, []);
});

test("off mode is not junk for undefined auth", () => {
  const result = classifyInbound(undefined, off);
  assert.equal(result.junk, false);
  assert.deepEqual(result.reasons, []);
});

test("standard mode passes fully authenticated mail", () => {
  const result = classifyInbound(allPass, standard);
  assert.equal(result.junk, false);
  assert.deepEqual(result.reasons, []);
});

test("standard mode marks dmarc fail with quarantine policy as junk", () => {
  const result = classifyInbound({ ...allPass, dmarc: "fail", policy: "quarantine" }, standard);
  assert.equal(result.junk, true);
  assert.ok(result.reasons.includes("dmarc-fail"));
});

test("standard mode marks dmarc fail with reject policy as junk", () => {
  const result = classifyInbound({ ...allPass, dmarc: "fail", policy: "reject" }, standard);
  assert.equal(result.junk, true);
  assert.ok(result.reasons.includes("dmarc-fail"));
});

test("standard mode ignores dmarc fail when policy is none", () => {
  const result = classifyInbound({ ...allPass, dmarc: "fail", policy: "none" }, standard);
  assert.equal(result.junk, false);
  assert.deepEqual(result.reasons, []);
});

test("standard mode ignores dmarc fail when no policy is published", () => {
  const result = classifyInbound({ ...allPass, dmarc: "fail" }, standard);
  assert.equal(result.junk, false);
});

test("standard mode ignores spf and dkim failures without a dmarc fail", () => {
  const result = classifyInbound({ spf: "fail", dkim: "fail", dmarc: "pass" }, standard);
  assert.equal(result.junk, false);
  assert.deepEqual(result.reasons, []);
});

test("standard mode is not junk for undefined auth", () => {
  const result = classifyInbound(undefined, standard);
  assert.equal(result.junk, false);
  assert.deepEqual(result.reasons, []);
});

test("strict mode passes fully authenticated mail", () => {
  const result = classifyInbound(allPass, strict);
  assert.equal(result.junk, false);
  assert.deepEqual(result.reasons, []);
});

test("strict mode marks dmarc fail as junk regardless of policy", () => {
  for (const policy of ["none", "quarantine", "reject", undefined]) {
    const result = classifyInbound({ ...allPass, dmarc: "fail", policy }, strict);
    assert.equal(result.junk, true, `policy=${policy}`);
    assert.ok(result.reasons.includes("dmarc-fail"), `policy=${policy}`);
  }
});

test("strict mode marks spf fail as junk even when dkim passes", () => {
  const result = classifyInbound({ spf: "fail", dkim: "pass", dmarc: "pass" }, strict);
  assert.equal(result.junk, true);
  assert.ok(result.reasons.length > 0);
});

test("strict mode marks junk when spf and dkim both fail to pass", () => {
  const result = classifyInbound({ spf: "softfail", dkim: "none", dmarc: "pass" }, strict);
  assert.equal(result.junk, true);
  assert.ok(result.reasons.length > 0);
});

test("strict mode allows softfail spf when dkim passes", () => {
  const result = classifyInbound({ spf: "softfail", dkim: "pass", dmarc: "pass" }, strict);
  assert.equal(result.junk, false);
  assert.deepEqual(result.reasons, []);
});

test("strict mode allows dkim none when spf passes", () => {
  const result = classifyInbound({ spf: "pass", dkim: "none", dmarc: "pass" }, strict);
  assert.equal(result.junk, false);
  assert.deepEqual(result.reasons, []);
});

test("strict mode reports multiple reasons together", () => {
  const result = classifyInbound({ spf: "fail", dkim: "fail", dmarc: "fail" }, strict);
  assert.equal(result.junk, true);
  assert.ok(result.reasons.includes("dmarc-fail"));
  assert.ok(result.reasons.length >= 2);
});

test("strict mode treats undefined auth as none and marks it junk", () => {
  const result = classifyInbound(undefined, strict);
  assert.equal(result.junk, true);
  assert.ok(result.reasons.length > 0);
});

test("missing fields count as none", () => {
  assert.equal(classifyInbound({ spf: "pass" }, strict).junk, false);
  assert.equal(classifyInbound({ dkim: "pass" }, strict).junk, false);
  assert.equal(classifyInbound({}, strict).junk, true);
  assert.equal(classifyInbound({ policy: "reject" }, standard).junk, false);
});

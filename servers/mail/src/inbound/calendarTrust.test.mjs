import test from "node:test";
import assert from "node:assert/strict";
import { calendarSenderTrusted } from "./deliver.mjs";

const auth = (dmarc, { spf = null, dkim = [] } = {}) => ({
  spf: spf ?? { result: "none", domain: null },
  dkim: { result: dkim.length ? dkim[0].result : "none", signatures: dkim },
  dmarc: { result: dmarc },
});

test("store-level delivery (no auth data) is trusted", () => {
  assert.equal(calendarSenderTrusted(null, "olivia@example.com"), true);
});

test("a DMARC pass is trusted, a fail or an error is not", () => {
  assert.equal(calendarSenderTrusted(auth("pass"), "olivia@example.com"), true);
  assert.equal(calendarSenderTrusted(auth("fail"), "olivia@example.com"), false);
  assert.equal(calendarSenderTrusted(auth("temperror"), "olivia@example.com"), false);
  assert.equal(calendarSenderTrusted(auth("permerror"), "olivia@example.com"), false);
});

test("no DMARC policy: an SPF or DKIM pass must match the From domain", () => {
  const spfOwn = { spf: { result: "pass", domain: "mail.example.com" } };
  const spfOther = { spf: { result: "pass", domain: "evil.example" } };
  assert.equal(calendarSenderTrusted(auth("none", spfOwn), "olivia@example.com"), true);
  assert.equal(calendarSenderTrusted(auth("none", spfOther), "olivia@example.com"), false);
  const dkimOwn = { dkim: [{ result: "pass", domain: "example.com" }] };
  const dkimOther = { dkim: [{ result: "pass", domain: "evil.example" }] };
  const dkimBad = { dkim: [{ result: "fail", domain: "example.com" }] };
  assert.equal(calendarSenderTrusted(auth("none", dkimOwn), "olivia@example.com"), true);
  assert.equal(calendarSenderTrusted(auth("none", dkimOther), "olivia@example.com"), false);
  assert.equal(calendarSenderTrusted(auth("none", dkimBad), "olivia@example.com"), false);
  assert.equal(calendarSenderTrusted(auth("none"), "olivia@example.com"), false);
});

test("no From address is never trusted when auth data exists", () => {
  assert.equal(calendarSenderTrusted(auth("none", { spf: { result: "pass", domain: "example.com" } }), undefined), false);
});

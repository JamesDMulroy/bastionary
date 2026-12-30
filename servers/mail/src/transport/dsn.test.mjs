import test from "node:test";
import assert from "node:assert/strict";
import { buildBounce } from "./dsn.mjs";

const base = {
  from: "mailer-daemon@example.test",
  to: "sender@example.test",
  originalMessageId: "<orig-1@example.test>",
  failedRecipients: ["a@example.test"],
  reason: "mailbox unavailable",
  date: "Thu, 03 Dec 2026 10:00:00 +0000",
};

test("headers present and in order", () => {
  const out = buildBounce(base);
  const lines = out.split("\r\n");
  assert.deepEqual(lines.slice(0, 7), [
    "From: mailer-daemon@example.test",
    "To: sender@example.test",
    "Subject: Mail delivery failed",
    "Date: Thu, 03 Dec 2026 10:00:00 +0000",
    "Auto-Submitted: auto-replied",
    "Content-Type: text/plain; charset=utf-8",
    "",
  ]);
  assert.ok(out.includes("mailbox unavailable"));
  assert.ok(out.includes("<orig-1@example.test>"));
});

test("each recipient is listed on its own line", () => {
  const out = buildBounce({
    ...base,
    failedRecipients: ["a@example.test", "b@example.test"],
  });
  const lines = out.split("\r\n");
  assert.ok(lines.includes("a@example.test"));
  assert.ok(lines.includes("b@example.test"));
});

test("25 recipients give 20 lines plus 'and 5 more'", () => {
  const failedRecipients = Array.from({ length: 25 }, (_, i) => `u${i}@example.test`);
  const out = buildBounce({ ...base, failedRecipients });
  const lines = out.split("\r\n");
  assert.equal(lines.filter((l) => /^u\d+@example\.test$/.test(l)).length, 20);
  assert.ok(lines.includes("and 5 more"));
  assert.ok(!lines.includes("u20@example.test"));
});

test("exactly 20 recipients add no 'and N more' line", () => {
  const failedRecipients = Array.from({ length: 20 }, (_, i) => `u${i}@example.test`);
  const out = buildBounce({ ...base, failedRecipients });
  assert.ok(!/and \d+ more/.test(out));
});

test("empty recipient list throws TypeError", () => {
  assert.throws(() => buildBounce({ ...base, failedRecipients: [] }), TypeError);
});

test("CR or LF in from or to throws RangeError", () => {
  assert.throws(() => buildBounce({ ...base, from: "a@example.test\nBcc: x" }), RangeError);
  assert.throws(() => buildBounce({ ...base, to: "a@example.test\r\nBcc: x" }), RangeError);
});

test("Auto-Submitted header is present", () => {
  const out = buildBounce(base);
  assert.ok(out.split("\r\n").includes("Auto-Submitted: auto-replied"));
});

import test from "node:test";
import assert from "node:assert/strict";
import { shouldAutoReply } from "./vacation.mjs";

const DAY = 24 * 60 * 60 * 1000;
const NOW = Date.UTC(2026, 0, 15, 12, 0, 0);

function base(overrides = {}) {
  return {
    headers: {},
    from: "alice@example.org",
    ownAddresses: ["me@example.net"],
    alreadyRepliedTo: new Map(),
    now: NOW,
    ...overrides,
  };
}

test("plain message replies", () => {
  assert.deepEqual(shouldAutoReply(base()), { reply: true, reason: "ok" });
});

test("Auto-Submitted: auto-replied does not reply", () => {
  const r = shouldAutoReply(base({ headers: { "auto-submitted": "auto-replied" } }));
  assert.equal(r.reply, false);
});

test("Auto-Submitted: no still replies", () => {
  const r = shouldAutoReply(base({ headers: { "auto-submitted": "no" } }));
  assert.equal(r.reply, true);
});

test("Precedence bulk, list, junk do not reply", () => {
  for (const value of ["bulk", "list", "junk"]) {
    const r = shouldAutoReply(base({ headers: { precedence: value } }));
    assert.equal(r.reply, false, value);
  }
});

test("list headers do not reply", () => {
  assert.equal(
    shouldAutoReply(base({ headers: { "list-id": "<l.example.org>" } })).reply,
    false,
  );
  assert.equal(
    shouldAutoReply(base({ headers: { "list-unsubscribe": "<mailto:u@example.org>" } })).reply,
    false,
  );
});

test("noreply-style senders do not reply", () => {
  for (const from of [
    "noreply@example.org",
    "no-reply@example.org",
    "mailer-daemon@example.org",
    "postmaster@example.org",
  ]) {
    assert.equal(shouldAutoReply(base({ from })).reply, false, from);
  }
});

test("own address does not reply", () => {
  const r = shouldAutoReply(base({ from: "Me@Example.net" }));
  assert.equal(r.reply, false);
});

test("sender replied to 2 days ago does not, 8 days ago does", () => {
  const recent = new Map([["alice@example.org", NOW - 2 * DAY]]);
  assert.equal(shouldAutoReply(base({ alreadyRepliedTo: recent })).reply, false);
  const old = new Map([["alice@example.org", NOW - 8 * DAY]]);
  assert.deepEqual(shouldAutoReply(base({ alreadyRepliedTo: old })), {
    reply: true,
    reason: "ok",
  });
});

test("windowDays is configurable", () => {
  const seen = new Map([["alice@example.org", NOW - 2 * DAY]]);
  assert.equal(shouldAutoReply(base({ alreadyRepliedTo: seen, windowDays: 1 })).reply, true);
});

test("each refusal has a distinct reason string", () => {
  const cases = [
    base({ headers: { "auto-submitted": "auto-replied" } }),
    base({ headers: { precedence: "bulk" } }),
    base({ headers: { "list-id": "<l.example.org>" } }),
    base({ from: "noreply@example.org" }),
    base({ from: "me@example.net" }),
    base({ alreadyRepliedTo: new Map([["alice@example.org", NOW - DAY]]) }),
  ];
  const reasons = cases.map((c) => shouldAutoReply(c).reason);
  assert.equal(new Set(reasons).size, reasons.length);
  assert.ok(!reasons.includes("ok"));
});

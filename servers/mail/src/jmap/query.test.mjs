import assert from "node:assert/strict";
import { test } from "node:test";
import { matchesFilter, queryEmails, sortEmails } from "./query.mjs";

const mk = (id, over = {}) => ({
  id,
  mailboxIds: ["inbox"],
  keywords: [],
  from: [{ email: "alice@example.com", name: "Alice" }],
  to: [{ email: "me@mail.example.net" }],
  subject: "Hello",
  preview: "hello there world",
  receivedAt: 1000,
  sentAt: 1000,
  size: 100,
  hasAttachment: false,
  ...over,
});

test("empty/undefined filter matches everything", () => {
  assert.equal(matchesFilter(mk("a"), undefined), true);
  assert.equal(matchesFilter(mk("a"), {}), true);
});

test("inMailbox + hasKeyword + notKeyword", () => {
  const e = mk("a", { mailboxIds: ["inbox", "work"], keywords: ["$seen"] });
  assert.equal(matchesFilter(e, { inMailbox: "work" }), true);
  assert.equal(matchesFilter(e, { inMailbox: "trash" }), false);
  assert.equal(matchesFilter(e, { hasKeyword: "$seen" }), true);
  assert.equal(matchesFilter(e, { notKeyword: "$seen" }), false);
  assert.equal(matchesFilter(e, { notKeyword: "$flagged" }), true);
});

test("before/after are half-open (before is exclusive, after inclusive)", () => {
  const e = mk("a", { receivedAt: 1000 });
  assert.equal(matchesFilter(e, { after: 1000 }), true);
  assert.equal(matchesFilter(e, { before: 1000 }), false);
  assert.equal(matchesFilter(e, { before: 1001 }), true);
});

test("text search is case-insensitive across subject/body/addresses", () => {
  const e = mk("a", { subject: "Invoice #42", preview: "attached is the invoice" });
  assert.equal(matchesFilter(e, { text: "INVOICE" }), true);
  assert.equal(matchesFilter(e, { from: "ALICE" }), true);
  assert.equal(matchesFilter(e, { subject: "nope" }), false);
});

test("AND / OR / NOT operators", () => {
  const e = mk("a", { keywords: ["$seen"] });
  assert.equal(matchesFilter(e, { operator: "AND", conditions: [{ hasKeyword: "$seen" }, { subject: "Hello" }] }), true);
  assert.equal(matchesFilter(e, { operator: "AND", conditions: [{ hasKeyword: "$seen" }, { subject: "X" }] }), false);
  assert.equal(matchesFilter(e, { operator: "OR", conditions: [{ subject: "X" }, { hasKeyword: "$seen" }] }), true);
  assert.equal(matchesFilter(e, { operator: "NOT", conditions: [{ subject: "X" }] }), true);
});

test("sort defaults to receivedAt desc, stable id tiebreak", () => {
  const out = sortEmails([mk("b", { receivedAt: 5 }), mk("a", { receivedAt: 5 }), mk("c", { receivedAt: 9 })]);
  assert.deepEqual(out.map((e) => e.id), ["c", "a", "b"]); // 9 first; tie(5) → id asc
});

test("sort ascending by size", () => {
  const out = sortEmails(
    [mk("a", { size: 30 }), mk("b", { size: 10 }), mk("c", { size: 20 })],
    [{ property: "size", isAscending: true }],
  );
  assert.deepEqual(out.map((e) => e.id), ["b", "c", "a"]);
});

test("queryEmails paginates with position + limit and reports total", () => {
  const emails = [1, 2, 3, 4, 5].map((n) => mk(`e${n}`, { receivedAt: n }));
  const r = queryEmails(emails, { sort: [{ property: "receivedAt", isAscending: true }], position: 1, limit: 2 });
  assert.deepEqual(r.ids, ["e2", "e3"]);
  assert.equal(r.total, 5);
  assert.equal(r.position, 1);
});

test("queryEmails filters then sorts then windows", () => {
  const emails = [
    mk("a", { mailboxIds: ["inbox"], receivedAt: 3 }),
    mk("b", { mailboxIds: ["trash"], receivedAt: 2 }),
    mk("c", { mailboxIds: ["inbox"], receivedAt: 1 }),
  ];
  const r = queryEmails(emails, { filter: { inMailbox: "inbox" } });
  assert.deepEqual(r.ids, ["a", "c"]); // trash excluded; receivedAt desc
  assert.equal(r.total, 2);
});

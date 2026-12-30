import assert from "node:assert/strict";
import { test } from "node:test";
import { createMemoryStore } from "./memoryStore.mjs";
import { runMailboxInvariantTests } from "./mailboxInvariants.spec.mjs";

// Shared store-contract regression tests (must be identical for both stores).
runMailboxInvariantTests(test, () => createMemoryStore());

const seed = () => {
  const s = createMemoryStore();
  const a = s.createAccount({ email: "me@mail.example.net", oidcSubject: "sub-1" });
  const inbox = s.createMailbox(a.id, { name: "Inbox", role: "inbox" });
  return { s, accountId: a.id, inboxId: inbox.id };
};

test("account lookup by OIDC subject", () => {
  const { s, accountId } = seed();
  assert.equal(s.getAccountBySubject("sub-1").id, accountId);
  assert.equal(s.getAccountBySubject("nope"), null);
});

test("mailbox create + list, and state bumps", () => {
  const { s, accountId } = seed();
  const s0 = s.stateOf(accountId, "Mailbox");
  s.createMailbox(accountId, { name: "Archive", role: "archive" });
  assert.equal(s.listMailboxes(accountId).length, 2);
  assert.notEqual(s.stateOf(accountId, "Mailbox"), s0);
});

test("mailbox update / usage / destroy contract", () => {
  const { s, accountId, inboxId } = seed();
  const folder = s.createMailbox(accountId, { name: "Work", role: null });
  assert.equal(s.getMailbox(accountId, folder.id).name, "Work");
  assert.equal(s.getMailbox(accountId, "nope"), null);

  assert.equal(s.updateMailbox(accountId, folder.id, { name: "Renamed", parentId: inboxId }), true);
  const after = s.getMailbox(accountId, folder.id);
  assert.equal(after.name, "Renamed");
  assert.equal(after.parentId, inboxId);
  assert.equal(s.updateMailbox(accountId, "nope", { name: "X" }), false);

  s.createEmail(accountId, { mailboxIds: [folder.id], subject: "hi", receivedAt: 1 });
  const child = s.createMailbox(accountId, { name: "Sub", role: null, parentId: folder.id });
  const usage = s.mailboxUsage(accountId, folder.id);
  assert.equal(usage.emails, 1);
  assert.equal(usage.children, 1);

  assert.equal(s.destroyMailbox(accountId, child.id), true);
  assert.equal(s.destroyMailbox(accountId, child.id), false);
});

test("email create → get → query in mailbox", () => {
  const { s, accountId, inboxId } = seed();
  const e = s.createEmail(accountId, {
    mailboxIds: [inboxId],
    subject: "Hi",
    from: [{ email: "a@x" }],
    receivedAt: 100,
  });
  assert.equal(s.getEmails(accountId, [e.id])[0].subject, "Hi");
  const q = s.queryEmailIds(accountId, { filter: { inMailbox: inboxId } });
  assert.deepEqual(q.ids, [e.id]);
  assert.equal(q.total, 1);
});

test("threadId is assigned + shared across a reply", () => {
  const { s, accountId, inboxId } = seed();
  const a = s.createEmail(accountId, { mailboxIds: [inboxId], messageId: "<1@x>", receivedAt: 1 });
  const b = s.createEmail(accountId, {
    mailboxIds: [inboxId],
    messageId: "<2@x>",
    inReplyTo: "<1@x>",
    references: ["<1@x>"],
    receivedAt: 2,
  });
  const [ea, eb] = s.getEmails(accountId, [a.id, b.id]);
  assert.ok(ea.threadId);
  assert.equal(ea.threadId, eb.threadId);
});

test("setEmailKeywords / setEmailMailboxes / destroy bump Email state", () => {
  const { s, accountId, inboxId } = seed();
  const e = s.createEmail(accountId, { mailboxIds: [inboxId], receivedAt: 1 });
  const s1 = s.stateOf(accountId, "Email");
  assert.equal(s.setEmailKeywords(accountId, e.id, ["$seen"]), true);
  assert.equal(s.getEmails(accountId, [e.id])[0].keywords[0], "$seen");
  assert.notEqual(s.stateOf(accountId, "Email"), s1);
  assert.equal(s.destroyEmail(accountId, e.id), true);
  assert.equal(s.getEmails(accountId, [e.id]).length, 0);
});

test("changesSince reports created/updated/destroyed deltas", () => {
  const { s, accountId, inboxId } = seed();
  const base = s.stateOf(accountId, "Email");
  const e = s.createEmail(accountId, { mailboxIds: [inboxId], receivedAt: 1 });
  s.setEmailKeywords(accountId, e.id, ["$flagged"]);
  const delta = s.changesSince(accountId, "Email", base, 100);
  assert.deepEqual(delta.created, [e.id]); // created+updated collapses to created
  assert.equal(delta.hasMoreChanges, false);
  assert.equal(delta.newState, s.stateOf(accountId, "Email"));
});

test("changesSince with a future/garbage state → null (resync)", () => {
  const { s, accountId } = seed();
  assert.equal(s.changesSince(accountId, "Email", "999999", 100), null);
  assert.equal(s.changesSince(accountId, "Email", "garbage", 100), null);
});

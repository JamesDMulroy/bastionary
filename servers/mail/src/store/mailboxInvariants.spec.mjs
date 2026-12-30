// Shared store-contract regression tests for the mailbox invariants that must
// hold IDENTICALLY in memoryStore and sqliteStore (the shared store contract).
// Both test files import runMailboxInvariantTests(makeStore) so a divergence in
// either implementation fails. Covers the 3 security-review findings at the store
// layer (defense-in-depth): raw destroyMailbox refuses system/has-child/non-empty
// and applies orphan-free email handling with removeEmails; raw updateMailbox
// refuses a duplicate sibling name and a parent not in the same account.

import assert from "node:assert/strict";
import { MailboxInvariantError } from "./errors.mjs";

export function runMailboxInvariantTests(test, makeStore) {
  const seed = () => {
    const s = makeStore();
    const a = s.createAccount({ email: "me@mail.example.net", oidcSubject: "sub-1" });
    const inbox = s.createMailbox(a.id, { name: "Inbox", role: "inbox" });
    return { s, accountId: a.id, inboxId: inbox.id };
  };

  test("raw destroyMailbox refuses a system-role mailbox", () => {
    const { s, accountId, inboxId } = seed();
    assert.throws(
      () => s.destroyMailbox(accountId, inboxId),
      (e) => e instanceof MailboxInvariantError && e.reason === "systemMailbox",
    );
    // Even with removeEmails it stays protected.
    assert.throws(
      () => s.destroyMailbox(accountId, inboxId, { removeEmails: true }),
      (e) => e.reason === "systemMailbox",
    );
    assert.ok(s.getMailbox(accountId, inboxId), "system mailbox survives");
  });

  test("raw destroyMailbox refuses a mailbox with children", () => {
    const { s, accountId } = seed();
    const parent = s.createMailbox(accountId, { name: "Parent", role: null });
    s.createMailbox(accountId, { name: "Child", role: null, parentId: parent.id });
    assert.throws(
      () => s.destroyMailbox(accountId, parent.id),
      (e) => e instanceof MailboxInvariantError && e.reason === "mailboxHasChild",
    );
    assert.throws(
      () => s.destroyMailbox(accountId, parent.id, { removeEmails: true }),
      (e) => e.reason === "mailboxHasChild",
    );
    assert.ok(s.getMailbox(accountId, parent.id), "parent survives");
  });

  test("raw destroyMailbox refuses a non-empty mailbox without removeEmails", () => {
    const { s, accountId } = seed();
    const folder = s.createMailbox(accountId, { name: "Keep", role: null });
    const e = s.createEmail(accountId, { mailboxIds: [folder.id], subject: "hi", receivedAt: 1 });
    assert.throws(
      () => s.destroyMailbox(accountId, folder.id),
      (err) => err instanceof MailboxInvariantError && err.reason === "mailboxHasEmail",
    );
    assert.ok(s.getMailbox(accountId, folder.id), "folder survives the refusal");
    assert.deepEqual(s.getEmails(accountId, [e.id])[0].mailboxIds, [folder.id]);
  });

  test("destroyMailbox+removeEmails: email also in Inbox survives with the id removed; leaves no dangling ref", () => {
    const { s, accountId, inboxId } = seed();
    const folder = s.createMailbox(accountId, { name: "Keep", role: null });
    const shared = s.createEmail(accountId, { mailboxIds: [folder.id, inboxId], subject: "shared", receivedAt: 1 });

    assert.equal(s.destroyMailbox(accountId, folder.id, { removeEmails: true }), true);
    assert.equal(s.getMailbox(accountId, folder.id), null, "mailbox destroyed");

    const still = s.getEmails(accountId, [shared.id])[0];
    assert.ok(still, "email in another mailbox survives");
    assert.deepEqual(still.mailboxIds, [inboxId], "destroyed id removed from mailboxIds");

    // No surviving email may reference the destroyed mailbox.
    const dangling = s
      .queryEmailIds(accountId, {})
      .ids.map((id) => s.getEmails(accountId, [id])[0])
      .filter((em) => (em.mailboxIds ?? []).includes(folder.id));
    assert.deepEqual(dangling, [], "zero dangling references");
  });

  test("destroyMailbox+removeEmails: email ONLY in the destroyed mailbox is itself destroyed", () => {
    const { s, accountId } = seed();
    const folder = s.createMailbox(accountId, { name: "Only", role: null });
    const lonely = s.createEmail(accountId, { mailboxIds: [folder.id], subject: "lonely", receivedAt: 1 });

    assert.equal(s.destroyMailbox(accountId, folder.id, { removeEmails: true }), true);
    assert.equal(s.getEmails(accountId, [lonely.id]).length, 0, "sole-mailbox email destroyed");
    assert.deepEqual(s.queryEmailIds(accountId, {}).ids, [], "no orphaned emails remain");
  });

  test("raw updateMailbox refuses a duplicate sibling name (case-insensitive)", () => {
    const { s, accountId } = seed();
    s.createMailbox(accountId, { name: "Work", role: null });
    const other = s.createMailbox(accountId, { name: "Personal", role: null });
    assert.throws(
      () => s.updateMailbox(accountId, other.id, { name: "work" }),
      (e) => e instanceof MailboxInvariantError && e.reason === "duplicateName",
    );
    assert.equal(s.getMailbox(accountId, other.id).name, "Personal", "name unchanged after refusal");
  });

  test("raw updateMailbox refuses a parentId that is not in the same account", () => {
    const { s, accountId } = seed();
    const foreign = s.createAccount({ email: "alice@mail.example.net", oidcSubject: "sub-alice" });
    const foreignBox = s.createMailbox(foreign.id, { name: "AliceFolder", role: null });
    const mine = s.createMailbox(accountId, { name: "Mine", role: null });
    assert.throws(
      () => s.updateMailbox(accountId, mine.id, { parentId: foreignBox.id }),
      (e) => e instanceof MailboxInvariantError && e.reason === "parentNotInAccount",
    );
    assert.equal(s.getMailbox(accountId, mine.id).parentId ?? null, null, "parent unchanged after refusal");
    // A missing (nonexistent) parent is likewise refused.
    assert.throws(
      () => s.updateMailbox(accountId, mine.id, { parentId: "mb-does-not-exist" }),
      (e) => e.reason === "parentNotInAccount",
    );
  });
}

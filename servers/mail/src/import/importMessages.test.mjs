import assert from "node:assert/strict";
import { test } from "node:test";
import { createMemoryStore } from "../store/memoryStore.mjs";
import { importMessages } from "./importMessages.mjs";

const raw = (n) => [
  "From: Alice <alice@example.com>",
  "To: Bob <bob@example.com>",
  `Subject: Message ${n}`,
  `Message-ID: <import-${n}@example.com>`,
  "Date: Mon, 06 Jul 2026 09:00:00 +0000",
  "",
  `Body ${n}`,
  "",
].join("\r\n");

function setup() {
  const store = createMemoryStore();
  const account = store.createAccount({ email: "bob@example.com" });
  const inbox = store.createMailbox(account.id, { name: "Inbox", role: "inbox" });
  return { store, accountId: account.id, mailboxId: inbox.id };
}

const allEmails = (store, accountId) =>
  store.getEmails(accountId, store.queryEmailIds(accountId, {}).ids);

test("imports three messages into the mailbox as seen", () => {
  const { store, accountId, mailboxId } = setup();
  const result = importMessages(store, accountId, mailboxId, [raw(1), raw(2), raw(3)]);
  assert.deepEqual(result, { imported: 3, skipped: 0 });
  const emails = allEmails(store, accountId);
  assert.equal(emails.length, 3);
  for (const e of emails) {
    assert.deepEqual(e.mailboxIds, [mailboxId]);
    assert.deepEqual(e.keywords, ["$seen"]);
  }
  assert.deepEqual(emails.map((e) => e.messageId).sort(), [
    "<import-1@example.com>",
    "<import-2@example.com>",
    "<import-3@example.com>",
  ]);
  assert.ok(emails.some((e) => e.subject === "Message 2" && /Body 2/.test(e.textBody)));
});

test("running the import twice skips all three the second time", () => {
  const { store, accountId, mailboxId } = setup();
  const messages = [raw(1), raw(2), raw(3)];
  importMessages(store, accountId, mailboxId, messages);
  const second = importMessages(store, accountId, mailboxId, messages);
  assert.deepEqual(second, { imported: 0, skipped: 3 });
  assert.equal(allEmails(store, accountId).length, 3);
});

test("a garbage empty string is skipped", () => {
  const { store, accountId, mailboxId } = setup();
  const result = importMessages(store, accountId, mailboxId, [""]);
  assert.deepEqual(result, { imported: 0, skipped: 1 });
  assert.equal(allEmails(store, accountId).length, 0);
});

test("garbage mixed with valid messages only skips the garbage", () => {
  const { store, accountId, mailboxId } = setup();
  const result = importMessages(store, accountId, mailboxId, [raw(1), "", raw(2)]);
  assert.deepEqual(result, { imported: 2, skipped: 1 });
  assert.equal(allEmails(store, accountId).length, 2);
});

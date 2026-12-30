import assert from "node:assert/strict";
import { test } from "node:test";
import { createMemoryStore } from "../store/memoryStore.mjs";
import { accountUsageOf, noteUsage, wouldExceedQuota } from "../store/quota.mjs";
import { createInboundDelivery, MAILBOX_FULL_REPLY } from "./deliver.mjs";

function seed() {
  const store = createMemoryStore();
  const a = store.createAccount({ email: "alice@mail.example.net", oidcSubject: "alice" });
  store.createMailbox(a.id, { name: "Inbox", role: "inbox" });
  store.createMailbox(a.id, { name: "Junk", role: "junk" });
  return { store, accountId: a.id };
}

function raw(headers = []) {
  return ["From: Bob <bob@external.com>", "To: alice@mail.example.net", "Subject: Hi",
    "Message-ID: <q1@external.com>", "Date: Mon, 06 Jul 2026 08:00:00 +0000", ...headers,
    "MIME-Version: 1.0", "Content-Type: text/plain; charset=utf-8", "", "Hello there.", ""].join("\r\n");
}

const message = { mailFrom: "bob@external.com", rcptTo: ["alice@mail.example.net"] };

test("delivery past the quota fails with a transient 452", () => {
  const { store } = seed();
  const delivery = createInboundDelivery(store, { now: () => 1_700_000_000_000, quotaBytes: 10 });
  assert.throws(() => delivery.deliver({ ...message, raw: raw() }), (err) => err.smtpCode === 452);
});

test("delivery under the quota is stored and counted", () => {
  const { store, accountId } = seed();
  const delivery = createInboundDelivery(store, { now: () => 1_700_000_000_000, quotaBytes: 1_000_000 });
  assert.equal(delivery.deliver({ ...message, raw: raw() })[0].stored, true);
  assert.ok(store.accountUsage(accountId) > 0);
});

test("canAccept: unknown false, full mailbox a 452 reply, otherwise true", () => {
  const { store, accountId } = seed();
  const open = createInboundDelivery(store, { quotaBytes: 1_000_000 });
  assert.equal(open.canAccept("nobody@mail.example.net"), false);
  assert.equal(open.canAccept("alice@mail.example.net"), true);
  createInboundDelivery(store, { now: () => 1_700_000_000_000 }).deliver({ ...message, raw: raw() });
  const full = createInboundDelivery(store, { quotaBytes: 1 });
  assert.deepEqual(full.canAccept("alice@mail.example.net"), { reply: `452 ${MAILBOX_FULL_REPLY}` });
});

test("accountUsageOf caches, noteUsage adds to the cached value", () => {
  const { store, accountId } = seed();
  assert.equal(accountUsageOf(store, accountId), 0);
  noteUsage(store, accountId, 500);
  assert.equal(accountUsageOf(store, accountId), 500);
  assert.equal(wouldExceedQuota(store, accountId, 1000, 400), false);
  assert.equal(wouldExceedQuota(store, accountId, 1000, 600), true);
  assert.equal(wouldExceedQuota(store, accountId, 0, 10 ** 12), false);
});

test("a self-claimed Authentication-Results pass is not trusted", () => {
  const { store, accountId } = seed();
  const junk = store.mailboxByRole(accountId, "junk");
  const delivery = createInboundDelivery(store, { now: () => 1_700_000_000_000, spamPolicy: { mode: "strict" } });
  delivery.deliver({ ...message, raw: raw(["Authentication-Results: mx; spf=pass; dkim=pass; dmarc=pass"]) });
  assert.equal(store.queryEmailIds(accountId, { filter: { inMailbox: junk.id } }).ids.length, 1);
});

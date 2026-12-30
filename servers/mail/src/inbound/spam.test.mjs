import assert from "node:assert/strict";
import { test } from "node:test";
import { createMemoryStore } from "../store/memoryStore.mjs";
import { createInboundDelivery } from "./deliver.mjs";

const FAIL_RESULTS = "mx; dmarc=fail (p=reject); spf=fail; dkim=none";
const PASS_RESULTS = "mx; dmarc=pass; spf=pass; dkim=pass";

function seedAlice({ withJunk = true } = {}) {
  const store = createMemoryStore();
  const a = store.createAccount({ email: "alice@mail.example.net", oidcSubject: "alice" });
  const inbox = store.createMailbox(a.id, { name: "Inbox", role: "inbox" });
  const junk = withJunk ? store.createMailbox(a.id, { name: "Junk", role: "junk" }) : null;
  return { store, accountId: a.id, inboxId: inbox.id, junkId: junk?.id ?? null };
}

function rawWithResults(authenticationResults) {
  return [
    "From: Bob <bob@external.com>",
    "To: Alice <alice@mail.example.net>",
    "Subject: Spam routing",
    "Message-ID: <spam1@external.com>",
    "Date: Mon, 06 Jul 2026 08:00:00 +0000",
    `Authentication-Results: ${authenticationResults}`,
    "MIME-Version: 1.0",
    "Content-Type: text/plain; charset=utf-8",
    "",
    "Body of the message.",
    "",
  ].join("\r\n");
}

function deliverTo(store, deps, raw) {
  const delivery = createInboundDelivery(store, { now: () => 1_700_000_000_000, ...deps });
  return delivery.deliver({ mailFrom: "bob@external.com", rcptTo: ["alice@mail.example.net"], raw });
}

function idsIn(store, accountId, mailboxId) {
  return store.queryEmailIds(accountId, { filter: { inMailbox: mailboxId } }).ids;
}

test("standard spamPolicy files a dmarc=fail (p=reject) message in Junk with $junk", () => {
  const { store, accountId, inboxId, junkId } = seedAlice();
  const results = deliverTo(store, { spamPolicy: { mode: "standard" } }, rawWithResults(FAIL_RESULTS));
  assert.equal(results[0].stored, true);

  assert.equal(idsIn(store, accountId, inboxId).length, 0);
  const ids = idsIn(store, accountId, junkId);
  assert.equal(ids.length, 1);
  const e = store.getEmails(accountId, ids)[0];
  assert.ok(e.keywords.includes("$junk"));
  assert.ok(!e.keywords.includes("$seen"));
});

test("without deps.spamPolicy the same dmarc=fail message still lands in Inbox", () => {
  const { store, accountId, inboxId, junkId } = seedAlice();
  const results = deliverTo(store, {}, rawWithResults(FAIL_RESULTS));
  assert.equal(results[0].stored, true);

  assert.equal(idsIn(store, accountId, junkId).length, 0);
  const ids = idsIn(store, accountId, inboxId);
  assert.equal(ids.length, 1);
  assert.ok(!store.getEmails(accountId, ids)[0].keywords.includes("$junk"));
});

test("standard spamPolicy with dmarc=pass lands in Inbox without $junk", () => {
  const { store, accountId, inboxId, junkId } = seedAlice();
  const results = deliverTo(store, { spamPolicy: { mode: "standard" } }, rawWithResults(PASS_RESULTS));
  assert.equal(results[0].stored, true);

  assert.equal(idsIn(store, accountId, junkId).length, 0);
  const ids = idsIn(store, accountId, inboxId);
  assert.equal(ids.length, 1);
  assert.ok(!store.getEmails(accountId, ids)[0].keywords.includes("$junk"));
});

test("standard spamPolicy falls back to Inbox when the account has no Junk mailbox", () => {
  const { store, accountId, inboxId } = seedAlice({ withJunk: false });
  const results = deliverTo(store, { spamPolicy: { mode: "standard" } }, rawWithResults(FAIL_RESULTS));
  assert.equal(results[0].stored, true);

  const ids = idsIn(store, accountId, inboxId);
  assert.equal(ids.length, 1);
  assert.equal(store.getEmails(accountId, ids)[0].subject, "Spam routing");
});

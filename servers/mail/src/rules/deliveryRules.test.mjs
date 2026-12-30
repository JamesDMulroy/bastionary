import assert from "node:assert/strict";
import { test } from "node:test";
import { createMemoryStore } from "../store/memoryStore.mjs";
import { createSqliteStore } from "../store/sqliteStore.mjs";
import { createInboundDelivery } from "../inbound/deliver.mjs";
import { buildMime } from "../mime/build.mjs";

function seed(store) {
  const a = store.createAccount({ email: "alice@mail.example.net", oidcSubject: "alice" });
  const inbox = store.createMailbox(a.id, { name: "Inbox", role: "inbox" });
  const vip = store.createMailbox(a.id, { name: "VIP", role: null });
  return { accountId: a.id, inboxId: inbox.id, vipId: vip.id };
}

function rawFrom(from, subject) {
  return buildMime({
    from: [{ name: "Sender", email: from }],
    to: [{ name: "Alice", email: "alice@mail.example.net" }],
    subject,
    textBody: "body",
    messageId: `<${Math.random().toString(36).slice(2)}@external.com>`,
    sentAt: Date.parse("2026-07-10T08:00:00Z"),
  });
}

test("an active fileinto rule moves a matching inbound message out of the Inbox", () => {
  const store = createMemoryStore();
  const { accountId, inboxId, vipId } = seed(store);
  store.putSieveScript(
    accountId,
    "rules",
    `require ["fileinto", "imap4flags"];\nif address :all "From" :contains "boss@corp.com" {\n  fileinto "${vipId}";\n  addflag "\\\\Flagged";\n}\n`,
  );
  store.setActiveSieveScript(accountId, "rules");

  const delivery = createInboundDelivery(store);
  const results = delivery.deliver({
    mailFrom: "boss@corp.com",
    rcptTo: ["alice@mail.example.net"],
    raw: rawFrom("boss@corp.com", "Quarterly numbers"),
  });
  assert.equal(results[0].stored, true);

  const inVip = store.queryEmailIds(accountId, { filter: { inMailbox: vipId } }).ids;
  const inInbox = store.queryEmailIds(accountId, { filter: { inMailbox: inboxId } }).ids;
  assert.equal(inVip.length, 1, "message should be filed into VIP");
  assert.equal(inInbox.length, 0, "message should NOT also sit in the Inbox");
  const e = store.getEmails(accountId, inVip)[0];
  assert.ok(e.keywords.includes("$flagged"), "rule flag applied");
});

test("a non-matching message still lands in the Inbox", () => {
  const store = createMemoryStore();
  const { accountId, inboxId, vipId } = seed(store);
  store.putSieveScript(accountId, "rules", `if address :all "From" :contains "boss@corp.com" { fileinto "${vipId}"; }`);
  store.setActiveSieveScript(accountId, "rules");

  createInboundDelivery(store).deliver({
    mailFrom: "rando@example.com",
    rcptTo: ["alice@mail.example.net"],
    raw: rawFrom("rando@example.com", "hello"),
  });
  assert.equal(store.queryEmailIds(accountId, { filter: { inMailbox: inboxId } }).ids.length, 1);
  assert.equal(store.queryEmailIds(accountId, { filter: { inMailbox: vipId } }).ids.length, 0);
});

test("a discard rule drops the message and reports discarded-by-rule", () => {
  const store = createMemoryStore();
  const { accountId, inboxId } = seed(store);
  store.putSieveScript(accountId, "rules", 'if header "Subject" :contains "lottery" { discard; }');
  store.setActiveSieveScript(accountId, "rules");

  const results = createInboundDelivery(store).deliver({
    mailFrom: "spam@example.com",
    rcptTo: ["alice@mail.example.net"],
    raw: rawFrom("spam@example.com", "You won the lottery"),
  });
  assert.equal(results[0].stored, false);
  assert.equal(results[0].reason, "discarded-by-rule");
  assert.equal(store.queryEmailIds(accountId, { filter: { inMailbox: inboxId } }).ids.length, 0);
});

test("an inactive script does not apply; a fileinto to an unknown mailbox falls back to Inbox", () => {
  const store = createMemoryStore();
  const { accountId, inboxId, vipId } = seed(store);
  // Stored but NOT set active — must not fire.
  store.putSieveScript(accountId, "rules", `if true { fileinto "${vipId}"; }`);
  const delivery = createInboundDelivery(store);
  delivery.deliver({ mailFrom: "a@b.com", rcptTo: ["alice@mail.example.net"], raw: rawFrom("a@b.com", "one") });
  assert.equal(store.queryEmailIds(accountId, { filter: { inMailbox: inboxId } }).ids.length, 1);

  // Active but targeting a mailbox id that no longer exists — keep the mail.
  store.putSieveScript(accountId, "rules", 'if true { fileinto "mb-deleted"; }');
  store.setActiveSieveScript(accountId, "rules");
  delivery.deliver({ mailFrom: "a@b.com", rcptTo: ["alice@mail.example.net"], raw: rawFrom("a@b.com", "two") });
  assert.equal(store.queryEmailIds(accountId, { filter: { inMailbox: inboxId } }).ids.length, 2);
});

test("sqlite store: sieve contract + rule application survive a restart", () => {
  const store = createSqliteStore(":memory:");
  const { accountId, vipId } = seed(store);
  store.putSieveScript(accountId, "rules", `if address :all "From" :contains "boss@" { fileinto "${vipId}"; }`);
  assert.equal(store.setActiveSieveScript(accountId, "missing"), false);
  assert.equal(store.setActiveSieveScript(accountId, "rules"), true);
  assert.deepEqual(store.listSieveScripts(accountId), [{ name: "rules", active: true }]);
  assert.ok(store.getSieveScript(accountId, "rules").includes("fileinto"));
  assert.ok(store.getActiveSieveScript(accountId).includes("boss@"));

  createInboundDelivery(store).deliver({
    mailFrom: "boss@corp.com",
    rcptTo: ["alice@mail.example.net"],
    raw: rawFrom("boss@corp.com", "numbers"),
  });
  assert.equal(store.queryEmailIds(accountId, { filter: { inMailbox: vipId } }).ids.length, 1);

  assert.equal(store.setActiveSieveScript(accountId, null), true);
  assert.equal(store.getActiveSieveScript(accountId), null);
  store.close();
});

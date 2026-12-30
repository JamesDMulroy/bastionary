import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { test } from "node:test";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { Worker } from "node:worker_threads";
import { createInboundDelivery } from "../inbound/deliver.mjs";
import { createSqliteStore } from "./sqliteStore.mjs";
import { runMailboxInvariantTests } from "./mailboxInvariants.spec.mjs";

// Shared store-contract regression tests (must be identical for both stores).
runMailboxInvariantTests(test, () => createSqliteStore(":memory:"));

// Same contract checks as memoryStore.test.mjs, run against the SQLite store so the
// two implementations are proven interchangeable behind the store contract.
const seed = () => {
  const s = createSqliteStore(":memory:");
  const a = s.createAccount({ email: "me@mail.example.net", oidcSubject: "sub-1" });
  const inbox = s.createMailbox(a.id, { name: "Inbox", role: "inbox" });
  return { s, accountId: a.id, inboxId: inbox.id };
};

test("account lookup by subject + email + mailboxByRole", () => {
  const { s, accountId, inboxId } = seed();
  assert.equal(s.getAccountBySubject("sub-1").id, accountId);
  assert.equal(s.getAccountBySubject("nope"), null);
  assert.equal(s.getAccountByEmail("ME@mail.example.net").id, accountId); // case-insensitive
  assert.equal(s.mailboxByRole(accountId, "inbox").id, inboxId);
});

test("mailbox update / usage / destroy contract (sqlite mirrors memory)", () => {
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

test("identity add / get / update contract (sqlite mirrors memory)", () => {
  const { s, accountId } = seed();
  const before = s.stateOf(accountId, "Identity");
  const idn = s.addIdentity(accountId, { email: "me@mail.example.net", name: "Me" });
  assert.notEqual(s.stateOf(accountId, "Identity"), before, "add bumps Identity state");
  assert.equal(s.getIdentity(accountId, idn.id).name, "Me");
  assert.equal(s.getIdentity(accountId, "nope"), null);

  const afterAdd = s.stateOf(accountId, "Identity");
  assert.equal(s.updateIdentity(accountId, idn.id, { htmlSignature: "<b>x</b>", textSignature: "x" }), true);
  const got = s.getIdentity(accountId, idn.id);
  assert.equal(got.htmlSignature, "<b>x</b>");
  assert.equal(got.textSignature, "x");
  assert.equal(got.email, "me@mail.example.net", "email is immutable / untouched");
  assert.notEqual(s.stateOf(accountId, "Identity"), afterAdd, "update bumps Identity state");
  assert.equal(s.updateIdentity(accountId, "nope", { name: "X" }), false);
});

test("email create → get → query in mailbox", () => {
  const { s, accountId, inboxId } = seed();
  const e = s.createEmail(accountId, { mailboxIds: [inboxId], subject: "Hi", from: [{ email: "a@x" }], receivedAt: 100 });
  assert.equal(s.getEmails(accountId, [e.id])[0].subject, "Hi");
  const q = s.queryEmailIds(accountId, { filter: { inMailbox: inboxId } });
  assert.deepEqual(q.ids, [e.id]);
  assert.equal(q.total, 1);
});

test("threadId shared across a reply", () => {
  const { s, accountId, inboxId } = seed();
  const a = s.createEmail(accountId, { mailboxIds: [inboxId], messageId: "<1@x>", receivedAt: 1 });
  const b = s.createEmail(accountId, { mailboxIds: [inboxId], messageId: "<2@x>", inReplyTo: "<1@x>", references: ["<1@x>"], receivedAt: 2 });
  const [ea, eb] = s.getEmails(accountId, [a.id, b.id]);
  assert.ok(ea.threadId);
  assert.equal(ea.threadId, eb.threadId);
});

test("keyword/mailbox/content updates + destroy bump Email state", () => {
  const { s, accountId, inboxId } = seed();
  const e = s.createEmail(accountId, { mailboxIds: [inboxId], subject: "v1", textBody: "a", receivedAt: 1 });
  const s1 = s.stateOf(accountId, "Email");
  assert.equal(s.setEmailKeywords(accountId, e.id, ["$seen"]), true);
  assert.equal(s.getEmails(accountId, [e.id])[0].keywords[0], "$seen");
  assert.notEqual(s.stateOf(accountId, "Email"), s1);
  s.updateEmailContent(accountId, e.id, { subject: "v2", textBody: "second" });
  const got = s.getEmails(accountId, [e.id])[0];
  assert.equal(got.subject, "v2");
  assert.equal(got.preview, "second");
  assert.equal(s.destroyEmail(accountId, e.id), true);
  assert.equal(s.getEmails(accountId, [e.id]).length, 0);
});

test("changesSince reports created/updated collapse + resync on garbage", () => {
  const { s, accountId, inboxId } = seed();
  const base = s.stateOf(accountId, "Email");
  const e = s.createEmail(accountId, { mailboxIds: [inboxId], receivedAt: 1 });
  s.setEmailKeywords(accountId, e.id, ["$flagged"]);
  const delta = s.changesSince(accountId, "Email", base, 100);
  assert.deepEqual(delta.created, [e.id]);
  assert.equal(delta.newState, s.stateOf(accountId, "Email"));
  assert.equal(s.changesSince(accountId, "Email", "garbage", 100), null);
});

test("submissions persist + are retrievable", () => {
  const { s, accountId } = seed();
  const sub = s.createSubmission(accountId, { emailId: "em-x", identityId: "id-x", undoStatus: "final" });
  assert.ok(sub.id);
  assert.equal(s.getSubmissions(accountId, null)[0].emailId, "em-x");
  assert.equal(s.getSubmissions(accountId, [sub.id]).length, 1);
});

// The durability-specific check: data survives closing + reopening the DB file.
test("DURABLE: data survives a close + reopen from disk", () => {
  const dir = mkdtempSync(join(tmpdir(), "bm-sqlite-"));
  const path = join(dir, "mail.db");
  try {
    let s = createSqliteStore(path);
    const a = s.createAccount({ email: "persist@mail.example.net", oidcSubject: "psub" });
    const inbox = s.createMailbox(a.id, { name: "Inbox", role: "inbox" });
    const e = s.createEmail(a.id, { mailboxIds: [inbox.id], subject: "survive me", textBody: "still here", receivedAt: 5 });
    const stateBefore = s.stateOf(a.id, "Email");
    s.close();

    // Reopen the same file — everything must still be there.
    s = createSqliteStore(path);
    const acc = s.getAccountBySubject("psub");
    assert.ok(acc, "account survived restart");
    assert.equal(acc.id, a.id);
    const got = s.getEmails(acc.id, [e.id])[0];
    assert.equal(got.subject, "survive me");
    assert.equal(got.textBody, "still here");
    assert.equal(s.mailboxByRole(acc.id, "inbox").id, inbox.id);
    assert.equal(s.stateOf(acc.id, "Email"), stateBefore, "state version persisted");
    // A new id after reopen must not collide with pre-restart ids.
    const e2 = s.createEmail(acc.id, { mailboxIds: [inbox.id], subject: "after restart", receivedAt: 6 });
    assert.notEqual(e2.id, e.id);
    s.close();
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

function deliveryWorker(workerData) {
  return new Promise((resolve, reject) => {
    const source = `
      const { parentPort, workerData } = require("node:worker_threads");
      (async () => {
        const { createSqliteStore } = await import(workerData.storeUrl);
        const { createInboundDelivery } = await import(workerData.deliveryUrl);
        const store = createSqliteStore(workerData.path);
        const delivery = createInboundDelivery(store);
        for (let i = 0; i < workerData.count; i++) {
          const raw = "From: sender@example\\r\\nTo: local@example\\r\\nSubject: " + workerData.worker + "-" + i + "\\r\\n\\r\\nbody";
          const result = delivery.deliver({ mailFrom: "sender@example", rcptTo: ["local@example"], raw });
          if (!result[0]?.stored) throw new Error("delivery was not stored");
        }
        store.close();
        parentPort.postMessage({ ok: true });
      })().catch((error) => { throw error; });
    `;
    const worker = new Worker(source, { eval: true, workerData });
    worker.once("message", resolve);
    worker.once("error", reject);
    worker.once("exit", (code) => { if (code !== 0) reject(new Error(`delivery worker exited ${code}`)); });
  });
}

test("CONCURRENT DELIVERY: independent workers serialize IDs, email rows, and change state", async () => {
  const dir = mkdtempSync(join(tmpdir(), "bm-sqlite-concurrent-"));
  const path = join(dir, "mail.db");
  try {
    const store = createSqliteStore(path);
    const account = store.createAccount({ email: "local@example", oidcSubject: "local" });
    store.createMailbox(account.id, { name: "Inbox", role: "inbox" });
    const baseState = store.stateOf(account.id, "Email");
    store.close();

    const common = {
      path,
      count: 20,
      storeUrl: new URL("./sqliteStore.mjs", import.meta.url).href,
      deliveryUrl: new URL("../inbound/deliver.mjs", import.meta.url).href,
    };
    await Promise.all([
      deliveryWorker({ ...common, worker: "a" }),
      deliveryWorker({ ...common, worker: "b" }),
    ]);

    const reopened = createSqliteStore(path);
    const query = reopened.queryEmailIds(account.id, {});
    assert.equal(query.total, 40);
    assert.equal(new Set(query.ids).size, 40, "every concurrent delivery has a unique id");
    const changes = reopened.changesSince(account.id, "Email", baseState, 100);
    assert.equal(changes.created.length, 40, "every committed row has a matching change record");
    assert.equal(changes.newState, reopened.stateOf(account.id, "Email"));
    reopened.close();
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("CRASH DURABLE: a committed delivery survives abrupt process exit without store.close()", () => {
  const dir = mkdtempSync(join(tmpdir(), "bm-sqlite-crash-"));
  const path = join(dir, "mail.db");
  let store = null;
  try {
    store = createSqliteStore(path);
    const account = store.createAccount({ email: "local@example", oidcSubject: "local" });
    const inbox = store.createMailbox(account.id, { name: "Inbox", role: "inbox" });
    store.close();
    store = null;

    const moduleUrl = new URL("./sqliteStore.mjs", import.meta.url).href;
    const source = `
      import { createSqliteStore } from ${JSON.stringify(moduleUrl)};
      const store = createSqliteStore(${JSON.stringify(path)});
      store.createEmail(${JSON.stringify(account.id)}, {
        id: "em-committed-before-crash",
        mailboxIds: [${JSON.stringify(inbox.id)}],
        subject: "committed",
        textBody: "durable",
        receivedAt: 1
      });
      process.exit(73);
    `;
    const child = spawnSync(process.execPath, ["--input-type=module", "--eval", source], { encoding: "utf8" });
    assert.equal(child.status, 73, child.stderr);

    store = createSqliteStore(path);
    const email = store.getEmails(account.id, ["em-committed-before-crash"])[0];
    assert.equal(email?.textBody, "durable");
    assert.deepEqual(store.changesSince(account.id, "Email", "0", 10).created, [email.id]);
    store.close();
    store = null;
  } finally {
    try { store?.close(); } catch {}
    rmSync(dir, { recursive: true, force: true, maxRetries: 3, retryDelay: 50 });
  }
});

test("PARTIAL WRITE: injected change-log failure rolls back queue row, state, and id allocation", () => {
  const dir = mkdtempSync(join(tmpdir(), "bm-sqlite-partial-"));
  const path = join(dir, "mail.db");
  try {
    let store = createSqliteStore(path);
    const account = store.createAccount({ email: "local@example", oidcSubject: "local" });
    store.close();

    let rawDb = new DatabaseSync(path);
    rawDb.exec(`
      CREATE TRIGGER fail_submission_change
      BEFORE INSERT ON change_log
      WHEN NEW.type='EmailSubmission'
      BEGIN SELECT RAISE(ABORT, 'injected partial-write failure'); END;
    `);
    rawDb.close();

    store = createSqliteStore(path);
    const stateBefore = store.stateOf(account.id, "EmailSubmission");
    assert.throws(
      () => store.createSubmission(account.id, { emailId: "em-x", deliveryStatus: {} }),
      /injected partial-write failure/,
    );
    assert.equal(store.getSubmissions(account.id, null).length, 0, "queue row rolled back");
    assert.equal(store.stateOf(account.id, "EmailSubmission"), stateBefore, "state bump rolled back");
    store.close();

    rawDb = new DatabaseSync(path);
    assert.equal(rawDb.prepare("PRAGMA integrity_check").get().integrity_check, "ok");
    rawDb.exec("DROP TRIGGER fail_submission_change");
    rawDb.close();

    store = createSqliteStore(path);
    const submission = store.createSubmission(account.id, { emailId: "em-y", deliveryStatus: {} });
    assert.equal(submission.id, "sub-2", "failed transaction did not consume the durable id");
    store.close();
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("MULTI-RECIPIENT ATOMICITY: a later recipient failure rolls back earlier delivery", () => {
  const dir = mkdtempSync(join(tmpdir(), "bm-sqlite-multircpt-"));
  const path = join(dir, "mail.db");
  let store = null;
  try {
    store = createSqliteStore(path);
    const first = store.createAccount({ id: "acc-first", email: "first@example", oidcSubject: "first" });
    const second = store.createAccount({ id: "acc-second", email: "second@example", oidcSubject: "second" });
    store.createMailbox(first.id, { name: "Inbox", role: "inbox" });
    store.createMailbox(second.id, { name: "Inbox", role: "inbox" });
    store.close();
    store = null;

    const rawDb = new DatabaseSync(path);
    rawDb.exec(`
      CREATE TRIGGER fail_second_recipient
      BEFORE INSERT ON emails
      WHEN NEW.account_id='acc-second'
      BEGIN SELECT RAISE(ABORT, 'injected second-recipient failure'); END;
    `);
    rawDb.close();

    store = createSqliteStore(path);
    const delivery = createInboundDelivery(store);
    assert.throws(
      () => delivery.deliver({
        mailFrom: "sender@example",
        rcptTo: ["first@example", "second@example"],
        raw: "From: sender@example\r\nTo: first@example, second@example\r\nSubject: atomic\r\n\r\nbody",
      }),
      /injected second-recipient failure/,
    );
    assert.equal(store.queryEmailIds(first.id, {}).total, 0);
    assert.equal(store.queryEmailIds(second.id, {}).total, 0);
    assert.equal(store.stateOf(first.id, "Email"), "0");
    assert.equal(store.stateOf(second.id, "Email"), "0");
    store.close();
    store = null;
  } finally {
    try { store?.close(); } catch {}
    rmSync(dir, { recursive: true, force: true, maxRetries: 3, retryDelay: 50 });
  }
});

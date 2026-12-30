import { test } from "node:test";
import assert from "node:assert/strict";
import { createMemoryStore } from "../store/memoryStore.mjs";
import { ensureDefaultMailboxes, provisionAccounts } from "./accounts.mjs";

const ROLES = ["inbox", "drafts", "sent", "trash", "junk", "archive"];
const NAMES = {
  inbox: "Inbox",
  drafts: "Drafts",
  sent: "Sent",
  trash: "Trash",
  junk: "Junk",
  archive: "Archive",
};

function roles(store, accountId) {
  return store.listMailboxes(accountId).map((m) => m.role).sort();
}

test("ensureDefaultMailboxes creates all six default mailboxes on a fresh account", () => {
  const store = createMemoryStore();
  const { id } = store.createAccount({ email: "a@example.com" });
  const created = ensureDefaultMailboxes(store, id);
  assert.deepEqual([...created].sort(), [...ROLES].sort());
  assert.deepEqual(roles(store, id), [...ROLES].sort());
  for (const role of ROLES) {
    assert.equal(store.mailboxByRole(id, role).name, NAMES[role]);
  }
});

test("ensureDefaultMailboxes is idempotent: second call creates nothing", () => {
  const store = createMemoryStore();
  const { id } = store.createAccount({ email: "a@example.com" });
  ensureDefaultMailboxes(store, id);
  const second = ensureDefaultMailboxes(store, id);
  assert.deepEqual(second, []);
  assert.equal(store.listMailboxes(id).length, ROLES.length);
});

test("ensureDefaultMailboxes only creates the missing roles", () => {
  const store = createMemoryStore();
  const { id } = store.createAccount({ email: "a@example.com" });
  const inbox = store.createMailbox(id, { name: "Inbox", role: "inbox" });
  store.createMailbox(id, { name: "Sent", role: "sent" });
  const created = ensureDefaultMailboxes(store, id);
  assert.deepEqual([...created].sort(), ["archive", "drafts", "junk", "trash"]);
  assert.equal(store.mailboxByRole(id, "inbox").id, inbox.id);
  assert.equal(store.listMailboxes(id).length, ROLES.length);
});

test("provisionAccounts creates account, default mailboxes and one identity for a new list", () => {
  const store = createMemoryStore();
  const result = provisionAccounts(store, [
    { email: "alice@example.com", displayName: "Alice", oidcSubject: "sub-alice" },
  ]);
  assert.equal(result.length, 1);
  assert.equal(result[0].email, "alice@example.com");
  assert.equal(result[0].created, true);
  assert.ok(result[0].accountId);

  const account = store.getAccountByEmail("alice@example.com");
  assert.equal(account.id, result[0].accountId);
  assert.equal(account.oidcSubject, "sub-alice");
  assert.equal(account.displayName, "Alice");
  assert.deepEqual(roles(store, account.id), [...ROLES].sort());

  const identities = store.listIdentities(account.id);
  assert.equal(identities.length, 1);
  assert.equal(identities[0].email, "alice@example.com");
  assert.equal(identities[0].name, "Alice");
});

test("provisionAccounts run twice: second run created=false, no duplicate mailboxes or identities", () => {
  const store = createMemoryStore();
  const list = [{ email: "alice@example.com", displayName: "Alice", oidcSubject: "sub-alice" }];
  const first = provisionAccounts(store, list);
  const second = provisionAccounts(store, list);
  assert.equal(first[0].created, true);
  assert.equal(second[0].created, false);
  assert.equal(second[0].accountId, first[0].accountId);
  assert.equal(store.listMailboxes(first[0].accountId).length, ROLES.length);
  assert.equal(store.listIdentities(first[0].accountId).length, 1);
});

test("provisionAccounts handles two accounts independently", () => {
  const store = createMemoryStore();
  const result = provisionAccounts(store, [
    { email: "alice@example.com", displayName: "Alice", oidcSubject: "sub-alice" },
    { email: "bob@example.com", displayName: "Bob", oidcSubject: "sub-bob" },
  ]);
  assert.equal(result.length, 2);
  assert.deepEqual(result.map((r) => r.email), ["alice@example.com", "bob@example.com"]);
  assert.deepEqual(result.map((r) => r.created), [true, true]);
  assert.notEqual(result[0].accountId, result[1].accountId);
  for (const r of result) {
    assert.deepEqual(roles(store, r.accountId), [...ROLES].sort());
    assert.equal(store.listIdentities(r.accountId).length, 1);
  }
  assert.equal(store.listIdentities(result[1].accountId)[0].name, "Bob");
});

test("provisionAccounts only creates the new account when one already exists", () => {
  const store = createMemoryStore();
  provisionAccounts(store, [{ email: "alice@example.com", displayName: "Alice", oidcSubject: "sub-alice" }]);
  const result = provisionAccounts(store, [
    { email: "alice@example.com", displayName: "Alice", oidcSubject: "sub-alice" },
    { email: "bob@example.com", displayName: "Bob", oidcSubject: "sub-bob" },
  ]);
  assert.deepEqual(result.map((r) => r.created), [false, true]);
});

test("provisionAccounts reports bad_email for an address without @ and creates nothing", () => {
  const store = createMemoryStore();
  const result = provisionAccounts(store, [
    { email: "not-an-email", displayName: "Nobody", oidcSubject: "sub-x" },
  ]);
  assert.equal(result.length, 1);
  assert.equal(result[0].email, "not-an-email");
  assert.equal(result[0].error, "bad_email");
  assert.notEqual(result[0].created, true);
  assert.equal(store.getAccountByEmail("not-an-email"), null);
  assert.equal(store.getAccountBySubject("sub-x"), null);
});

test("provisionAccounts continues past a bad email to provision valid ones", () => {
  const store = createMemoryStore();
  const result = provisionAccounts(store, [
    { email: "bad", displayName: "Bad", oidcSubject: "sub-bad" },
    { email: "carol@example.com", displayName: "Carol", oidcSubject: "sub-carol" },
  ]);
  assert.equal(result[0].error, "bad_email");
  assert.equal(result[1].created, true);
  assert.ok(store.getAccountByEmail("carol@example.com"));
  assert.equal(store.getAccountByEmail("bad"), null);
});

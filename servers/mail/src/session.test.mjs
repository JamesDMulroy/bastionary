import assert from "node:assert/strict";
import { test } from "node:test";
import { createMemoryStore } from "./store/memoryStore.mjs";
import { JMAP_CALENDARS, JMAP_CORE, JMAP_MAIL, sessionDoc } from "./session.mjs";

const ACCOUNT_ID = "acct-1";

function makeSession() {
  const store = createMemoryStore();
  store.createAccount({ id: ACCOUNT_ID, email: "user@example.com" });
  return sessionDoc(store, ACCOUNT_ID, "http://x", { submission: false });
}

test("session advertises the calendars capability", () => {
  const doc = makeSession();
  assert.equal(JMAP_CALENDARS, "urn:ietf:params:jmap:calendars");
  assert.ok(JMAP_CALENDARS in doc.capabilities);
});

test("account capabilities include calendars", () => {
  const doc = makeSession();
  assert.ok(JMAP_CALENDARS in doc.accounts[ACCOUNT_ID].accountCapabilities);
});

test("calendars primary account is the session account", () => {
  const doc = makeSession();
  assert.equal(doc.primaryAccounts["urn:ietf:params:jmap:calendars"], ACCOUNT_ID);
});

test("core and mail capabilities are still present", () => {
  const doc = makeSession();
  assert.ok(JMAP_CORE in doc.capabilities);
  assert.ok(JMAP_MAIL in doc.capabilities);
  assert.ok(JMAP_CORE in doc.accounts[ACCOUNT_ID].accountCapabilities);
  assert.ok(JMAP_MAIL in doc.accounts[ACCOUNT_ID].accountCapabilities);
  assert.equal(doc.primaryAccounts[JMAP_CORE], ACCOUNT_ID);
  assert.equal(doc.primaryAccounts[JMAP_MAIL], ACCOUNT_ID);
});

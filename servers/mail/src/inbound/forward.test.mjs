import assert from "node:assert/strict";
import { test } from "node:test";
import { createMemoryStore } from "../store/memoryStore.mjs";
import { createInboundDelivery } from "./deliver.mjs";
import { buildMime } from "../mime/build.mjs";

const ALICE = "alice@mail.example.net";
const TARGET = "me@elsewhere.example";

function seedAlice() {
  const store = createMemoryStore();
  const a = store.createAccount({ email: ALICE, oidcSubject: "alice" });
  const inbox = store.createMailbox(a.id, { name: "Inbox", role: "inbox" });
  return { store, accountId: a.id, inboxId: inbox.id };
}

function makeForwardSpy(impl) {
  const calls = [];
  const forward = async (args) => {
    calls.push(args);
    if (impl) return impl(args);
    return { code: 250 };
  };
  return { forward, calls };
}

function buildRaw() {
  return buildMime({
    from: [{ name: "Bob", email: "bob@external.com" }],
    to: [{ name: "Alice", email: ALICE }],
    subject: "Forward me",
    textBody: "Please forward this.",
    messageId: "<fwd1@external.com>",
    sentAt: Date.parse("2026-07-06T08:00:00Z"),
  });
}

async function deliverRaw(delivery, raw) {
  await delivery.deliver({ mailFrom: "bob@external.com", rcptTo: [ALICE], raw });
  await new Promise((resolve) => setImmediate(resolve));
}

function inboxCount(store, accountId, inboxId) {
  return store.queryEmailIds(accountId, { filter: { inMailbox: inboxId } }).ids.length;
}

test("no forwarding set: forward is never called and mail is filed in Inbox", async () => {
  const { store, accountId, inboxId } = seedAlice();
  const { forward, calls } = makeForwardSpy();
  const delivery = createInboundDelivery(store, { forward });
  await deliverRaw(delivery, buildRaw());
  assert.equal(calls.length, 0);
  assert.equal(inboxCount(store, accountId, inboxId), 1);
});

test("verified forwarding with keepCopy forwards from our own address and keeps the Inbox copy", async () => {
  const { store, accountId, inboxId } = seedAlice();
  store.setForwarding(accountId, { address: TARGET, keepCopy: true, verified: true });
  const { forward, calls } = makeForwardSpy();
  const delivery = createInboundDelivery(store, { forward });
  const raw = buildRaw();
  await deliverRaw(delivery, raw);
  assert.equal(calls.length, 1);
  assert.deepEqual(calls[0].rcptTo, [TARGET]);
  assert.equal(calls[0].mailFrom, ALICE);
  assert.equal(typeof calls[0].raw, "string");
  assert.ok(calls[0].raw.includes("Forward me"));
  assert.equal(inboxCount(store, accountId, inboxId), 1);
});

test("keepCopy:false forwards without leaving a copy in Inbox", async () => {
  const { store, accountId, inboxId } = seedAlice();
  store.setForwarding(accountId, { address: TARGET, keepCopy: false, verified: true });
  const { forward, calls } = makeForwardSpy();
  const delivery = createInboundDelivery(store, { forward });
  await deliverRaw(delivery, buildRaw());
  assert.equal(calls.length, 1);
  assert.deepEqual(calls[0].rcptTo, [TARGET]);
  assert.equal(inboxCount(store, accountId, inboxId), 0);
});

test("unverified forwarding address is not used and mail stays in Inbox", async () => {
  const { store, accountId, inboxId } = seedAlice();
  store.setForwarding(accountId, { address: TARGET, keepCopy: false, verified: false });
  const { forward, calls } = makeForwardSpy();
  const delivery = createInboundDelivery(store, { forward });
  await deliverRaw(delivery, buildRaw());
  assert.equal(calls.length, 0);
  assert.equal(inboxCount(store, accountId, inboxId), 1);
});

test("loop guard: a message already carrying X-Bastionary-Forwarded is not forwarded again", async () => {
  const { store, accountId, inboxId } = seedAlice();
  store.setForwarding(accountId, { address: TARGET, keepCopy: false, verified: true });
  const { forward, calls } = makeForwardSpy();
  const delivery = createInboundDelivery(store, { forward });
  const raw = `X-Bastionary-Forwarded: 1\r\n${buildRaw()}`;
  await deliverRaw(delivery, raw);
  assert.equal(calls.length, 0);
  assert.equal(inboxCount(store, accountId, inboxId), 1);
});

test("a throwing forward does not break delivery", async () => {
  const { store, accountId, inboxId } = seedAlice();
  store.setForwarding(accountId, { address: TARGET, keepCopy: true, verified: true });
  const { forward, calls } = makeForwardSpy(() => {
    throw new Error("smtp down");
  });
  const delivery = createInboundDelivery(store, { forward });
  await assert.doesNotReject(async () => deliverRaw(delivery, buildRaw()));
  assert.equal(calls.length, 1);
  assert.equal(inboxCount(store, accountId, inboxId), 1);
});

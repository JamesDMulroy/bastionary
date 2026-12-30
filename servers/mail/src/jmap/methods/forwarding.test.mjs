// Forwarding to a verified destination: a code is mailed to the new address and
// mail is only forwarded there after the code is typed back.
import assert from "node:assert/strict";
import { test } from "node:test";
import { createMemoryStore } from "../../store/memoryStore.mjs";
import { createHandlers } from "../handlers.mjs";
import { sessionDoc, JMAP_FORWARDING } from "../../session.mjs";
import { createInboundDelivery } from "../../inbound/deliver.mjs";
import { buildMime } from "../../mime/build.mjs";

const ALICE = "alice@mail.example.net";
const DEST = "alice.home@elsewhere.example";
const T0 = Date.parse("2026-12-30T12:00:00Z");

function setup({ transport = "ok" } = {}) {
  const store = createMemoryStore();
  const a = store.createAccount({ email: ALICE, oidcSubject: "alice" });
  store.createMailbox(a.id, { name: "Inbox", role: "inbox" });
  const sent = [];
  const clock = T0;
  const h = createHandlers(store, {
    now: () => clock,
    transport: transport ? { send: async (m) => { sent.push(m); return { code: 250, text: "queued" }; } } : null,
  });
  return { store, accountId: a.id, sent, h };
}

// Handlers with a fixed code sequence, so tests can type the code back.
async function withCodes(env) {
  const { createForwardingHandlers } = await import("./forwarding.mjs");
  const fh = createForwardingHandlers(env.store, {
    now: () => env.now(),
    transport: { send: async (m) => { env.sent.push(m); return { code: 250, text: "queued" }; } },
    newCode: () => env.codes.shift() ?? "000000",
  });
  return fh;
}

function harness(codes = ["123456"]) {
  const store = createMemoryStore();
  const a = store.createAccount({ email: ALICE, oidcSubject: "alice" });
  store.createMailbox(a.id, { name: "Inbox", role: "inbox" });
  let clock = T0;
  const env = { store, accountId: a.id, sent: [], codes: [...codes], now: () => clock, tick: (ms) => { clock += ms; } };
  return env;
}

test("session advertises the forwarding capability", () => {
  const { store, accountId } = setup();
  const doc = sessionDoc(store, accountId, "https://mail.example.net");
  assert.ok(doc.capabilities[JMAP_FORWARDING]);
  assert.ok(doc.accounts[accountId].accountCapabilities[JMAP_FORWARDING]);
  assert.equal(doc.primaryAccounts[JMAP_FORWARDING], accountId);
});

test("Forwarding/get starts empty", () => {
  const { h, accountId } = setup();
  const r = h["Forwarding/get"]({}, { accountId });
  assert.equal(r.address, null);
  assert.equal(r.verified, false);
  assert.equal(r.pendingAddress, null);
  assert.equal(r.keepCopy, true);
});

test("set mails a code; forwarding starts only after verify", async () => {
  const env = harness(["482913"]);
  const fh = await withCodes(env);
  const ctx = { accountId: env.accountId };
  const r = await fh["Forwarding/set"]({ address: "Alice.Home@Elsewhere.example", keepCopy: false }, ctx);
  assert.equal(r.ok, true);
  assert.equal(r.pendingAddress, DEST);
  assert.equal(r.address, null);
  assert.equal(env.store.getForwarding(env.accountId), null, "nothing stored before verify");

  assert.equal(env.sent.length, 1);
  const mail = env.sent[0];
  assert.deepEqual(mail.rcptTo, [DEST]);
  assert.equal(mail.mailFrom, ALICE);
  assert.match(mail.raw, /^Auto-Submitted: auto-generated\r\n/);
  assert.match(mail.raw, /482913/);

  const v = fh["Forwarding/verify"]({ code: "482913" }, ctx);
  assert.equal(v.ok, true);
  assert.equal(v.verified, true);
  assert.equal(v.address, DEST);
  assert.equal(v.keepCopy, false);
  assert.equal(v.pendingAddress, null);
  assert.deepEqual(env.store.getForwarding(env.accountId), { address: DEST, keepCopy: false, verified: true });
});

test("a wrong code is refused and the fifth wrong try drops the code", async () => {
  const env = harness(["111111"]);
  const fh = await withCodes(env);
  const ctx = { accountId: env.accountId };
  await fh["Forwarding/set"]({ address: DEST }, ctx);
  for (let i = 1; i <= 4; i += 1) {
    assert.equal(fh["Forwarding/verify"]({ code: "222222" }, ctx).reason, "wrong_code");
  }
  assert.equal(fh["Forwarding/verify"]({ code: "abc" }, ctx).reason, "too_many_attempts");
  const after = fh["Forwarding/verify"]({ code: "111111" }, ctx);
  assert.equal(after.ok, false);
  assert.equal(after.reason, "no_pending_code");
  assert.equal(env.store.getForwarding(env.accountId), null);
});

test("a code expires after 30 minutes", async () => {
  const env = harness(["333333"]);
  const fh = await withCodes(env);
  const ctx = { accountId: env.accountId };
  await fh["Forwarding/set"]({ address: DEST }, ctx);
  env.tick(30 * 60 * 1000);
  assert.equal(fh["Forwarding/verify"]({ code: "333333" }, ctx).reason, "no_pending_code");
  assert.equal(fh["Forwarding/get"]({}, ctx).pendingAddress, null);
});

test("at most 5 code mails per hour", async () => {
  const env = harness(["100001", "100002", "100003", "100004", "100005", "100006"]);
  const fh = await withCodes(env);
  const ctx = { accountId: env.accountId };
  for (let i = 0; i < 5; i += 1) assert.equal((await fh["Forwarding/set"]({ address: DEST }, ctx)).ok, true);
  const sixth = await fh["Forwarding/set"]({ address: DEST }, ctx);
  assert.equal(sixth.ok, false);
  assert.equal(sixth.reason, "rate_limited");
  assert.equal(env.sent.length, 5);
  env.tick(60 * 60 * 1000);
  assert.equal((await fh["Forwarding/set"]({ address: DEST }, ctx)).ok, true);
});

test("own addresses and bad syntax are refused without sending", async () => {
  const env = harness();
  env.store.addIdentity(env.accountId, { email: "sales@mail.example.net" });
  const fh = await withCodes(env);
  const ctx = { accountId: env.accountId };
  assert.equal((await fh["Forwarding/set"]({ address: ALICE.toUpperCase() }, ctx)).reason, "self");
  assert.equal((await fh["Forwarding/set"]({ address: "sales@mail.example.net" }, ctx)).reason, "self");
  assert.equal((await fh["Forwarding/set"]({ address: "not an address" }, ctx)).reason, "bad_syntax");
  assert.equal((await fh["Forwarding/set"]({ address: "" }, ctx)).reason, "empty");
  assert.equal(env.sent.length, 0);
});

test("changing keepCopy on the verified address needs no new code; null clears", async () => {
  const env = harness(["444444"]);
  const fh = await withCodes(env);
  const ctx = { accountId: env.accountId };
  await fh["Forwarding/set"]({ address: DEST }, ctx);
  fh["Forwarding/verify"]({ code: "444444" }, ctx);
  const same = await fh["Forwarding/set"]({ address: DEST, keepCopy: false }, ctx);
  assert.equal(same.ok, true);
  assert.equal(same.verified, true);
  assert.equal(same.keepCopy, false);
  assert.equal(env.sent.length, 1);

  const cleared = await fh["Forwarding/set"]({ address: null }, ctx);
  assert.equal(cleared.ok, true);
  assert.equal(cleared.address, null);
  assert.equal(env.store.getForwarding(env.accountId), null);
});

test("a pending new address leaves the verified forward working", async () => {
  const env = harness(["555555", "666666"]);
  const fh = await withCodes(env);
  const ctx = { accountId: env.accountId };
  await fh["Forwarding/set"]({ address: DEST }, ctx);
  fh["Forwarding/verify"]({ code: "555555" }, ctx);
  const r = await fh["Forwarding/set"]({ address: "other@elsewhere.example" }, ctx);
  assert.equal(r.address, DEST);
  assert.equal(r.verified, true);
  assert.equal(r.pendingAddress, "other@elsewhere.example");
});

test("without an outbound transport no code can be sent", async () => {
  const { h, accountId } = setup({ transport: null });
  const r = await h["Forwarding/set"]({ address: DEST }, { accountId });
  assert.equal(r.ok, false);
  assert.equal(r.reason, "cannot_send");
});

test("bad arguments are a method error", async () => {
  const { h, accountId } = setup();
  await assert.rejects(() => h["Forwarding/set"]({ address: 42 }, { accountId }), (e) => e.jmapErrorType === "invalidArguments");
  await assert.rejects(() => h["Forwarding/set"]({ address: DEST, keepCopy: "yes" }, { accountId }), (e) => e.jmapErrorType === "invalidArguments");
});

test("after verify, delivery sends incoming mail to the destination", async () => {
  const env = harness(["777777"]);
  const fh = await withCodes(env);
  const ctx = { accountId: env.accountId };
  await fh["Forwarding/set"]({ address: DEST, keepCopy: true }, ctx);
  fh["Forwarding/verify"]({ code: "777777" }, ctx);

  const forwarded = [];
  const delivery = createInboundDelivery(env.store, {
    authservId: "mail.example.net",
    forward: async (m) => { forwarded.push(m); },
  });
  const raw = buildMime({
    from: [{ email: "bob@external.example" }],
    to: [{ email: ALICE }],
    subject: "Hello",
    textBody: "Hi Alice",
    messageId: "<f1@external.example>",
    sentAt: T0,
  });
  await delivery.deliver({ mailFrom: "bob@external.example", rcptTo: [ALICE], raw });
  assert.equal(forwarded.length, 1);
  assert.deepEqual(forwarded[0].rcptTo, [DEST]);
});

// Out-of-office replies: the store, JMAP VacationResponse (RFC 8621 §8), the
// session capability, and the auto-reply sent at delivery time (RFC 3834).
import assert from "node:assert/strict";
import { test } from "node:test";
import { createMemoryStore } from "../store/memoryStore.mjs";
import { createSqliteStore } from "../store/sqliteStore.mjs";
import { createHandlers } from "../jmap/handlers.mjs";
import { sessionDoc, JMAP_VACATION } from "../session.mjs";
import { createInboundDelivery } from "../inbound/deliver.mjs";
import { buildMime } from "../mime/build.mjs";
import { parseMime } from "../mime/parse.mjs";

const ALICE = "alice@mail.example.net";
const BOB = "bob@external.example";
const NOW = Date.parse("2026-12-30T12:00:00Z");
const STORES = [["memory", () => createMemoryStore()], ["sqlite", () => createSqliteStore(":memory:")]];

function seed(make) {
  const store = make();
  const a = store.createAccount({ email: ALICE, oidcSubject: "alice" });
  const inbox = store.createMailbox(a.id, { name: "Inbox", role: "inbox" });
  return { store, accountId: a.id, inboxId: inbox.id };
}

function raw({ from = BOB, to = ALICE, subject = "Lunch?", messageId = "<m1@external.example>", extra = "" } = {}) {
  const body = buildMime({
    from: [{ email: from }],
    to: [{ email: to }],
    subject,
    textBody: "Are you free?",
    messageId,
    sentAt: NOW,
  });
  return extra ? `${extra}\r\n${body}` : body;
}

const AWAY = { isEnabled: true, fromDate: null, toDate: null, subject: "Away", textBody: "Back on Monday.", htmlBody: null };

for (const [label, make] of STORES) {
  test(`${label} store: vacation defaults to off and round-trips`, () => {
    const { store, accountId } = seed(make);
    assert.deepEqual(store.getVacationResponse(accountId), {
      isEnabled: false, fromDate: null, toDate: null, subject: null, textBody: null, htmlBody: null,
    });
    const before = store.stateOf(accountId, "VacationResponse");
    store.setVacationResponse(accountId, AWAY);
    assert.deepEqual(store.getVacationResponse(accountId), AWAY);
    assert.notEqual(store.stateOf(accountId, "VacationResponse"), before);
  });

  test(`${label} store: replied senders are tracked and cleared by a new response`, () => {
    const { store, accountId } = seed(make);
    assert.equal(store.vacationRepliedAt(accountId, BOB), undefined);
    store.recordVacationReply(accountId, BOB, NOW);
    assert.equal(store.vacationRepliedAt(accountId, BOB), NOW);
    store.setVacationResponse(accountId, AWAY);
    assert.equal(store.vacationRepliedAt(accountId, BOB), undefined);
  });
}

test("session advertises the vacationresponse capability for the account", () => {
  const { store, accountId } = seed(STORES[0][1]);
  const doc = sessionDoc(store, accountId, "https://mail.example.net");
  assert.ok(doc.capabilities[JMAP_VACATION]);
  assert.ok(doc.accounts[accountId].accountCapabilities[JMAP_VACATION]);
  assert.equal(doc.primaryAccounts[JMAP_VACATION], accountId);
});

test("VacationResponse/get returns the singleton and reports other ids as notFound", () => {
  const { store, accountId } = seed(STORES[0][1]);
  const h = createHandlers(store);
  const all = h["VacationResponse/get"]({}, { accountId });
  assert.equal(all.list.length, 1);
  assert.equal(all.list[0].id, "singleton");
  assert.equal(all.list[0].isEnabled, false);
  const some = h["VacationResponse/get"]({ ids: ["singleton", "other"] }, { accountId });
  assert.deepEqual(some.notFound, ["other"]);
  const props = h["VacationResponse/get"]({ properties: ["isEnabled"] }, { accountId });
  assert.deepEqual(Object.keys(props.list[0]).sort(), ["id", "isEnabled"]);
});

test("VacationResponse/set updates the singleton and refuses create, destroy and bad values", () => {
  const { store, accountId } = seed(STORES[0][1]);
  const h = createHandlers(store);
  const res = h["VacationResponse/set"]({
    update: { singleton: { isEnabled: true, subject: "Away", textBody: "Back Monday.", toDate: "2027-01-04T09:00:00Z" } },
    create: { c1: { isEnabled: true } },
    destroy: ["singleton"],
  }, { accountId });
  assert.deepEqual(res.updated, { singleton: null });
  assert.equal(res.notCreated.c1.type, "singleton");
  assert.equal(res.notDestroyed.singleton.type, "singleton");
  assert.notEqual(res.oldState, res.newState);
  const got = store.getVacationResponse(accountId);
  assert.equal(got.isEnabled, true);
  assert.equal(got.toDate, "2027-01-04T09:00:00Z");

  const bad = h["VacationResponse/set"]({
    update: { singleton: { isEnabled: "yes", fromDate: "next week", colour: "red" } },
  }, { accountId });
  assert.equal(bad.notUpdated.singleton.type, "invalidProperties");
  assert.deepEqual(bad.notUpdated.singleton.properties.sort(), ["colour", "fromDate", "isEnabled"]);
  assert.equal(h["VacationResponse/set"]({ update: { other: { isEnabled: false } } }, { accountId }).notUpdated.other.type, "notFound");
  assert.throws(() => h["VacationResponse/set"]({ ifInState: "stale", update: {} }, { accountId }), /stateMismatch/);
});

function delivery(store, overrides = {}) {
  const calls = [];
  const autoReply = async (args) => { calls.push(args); };
  return { calls, delivery: createInboundDelivery(store, { autoReply, now: () => NOW, ...overrides }) };
}

const tick = () => new Promise((resolve) => setImmediate(resolve));

test("an enabled out-of-office replies once per sender, from a null sender, marked auto-replied", async () => {
  const { store, accountId } = seed(STORES[1][1]);
  store.setVacationResponse(accountId, AWAY);
  const { calls, delivery: d } = delivery(store);
  await d.deliver({ mailFrom: BOB, rcptTo: [ALICE], raw: raw() });
  await tick();
  assert.equal(calls.length, 1);
  assert.equal(calls[0].mailFrom, "");
  assert.deepEqual(calls[0].rcptTo, [BOB]);
  assert.match(calls[0].raw, /^Auto-Submitted: auto-replied\r$/m);
  const reply = parseMime(calls[0].raw);
  assert.equal(reply.subject, "Away");
  assert.equal(reply.inReplyTo, "<m1@external.example>");
  assert.equal(reply.from[0].email, ALICE);
  assert.equal(reply.to[0].email, BOB);
  assert.match(reply.textBody, /Back on Monday\./);

  await d.deliver({ mailFrom: BOB, rcptTo: [ALICE], raw: raw({ messageId: "<m2@external.example>" }) });
  await tick();
  assert.equal(calls.length, 1, "a second message from the same sender inside 7 days gets no reply");
  assert.equal(store.queryEmailIds(accountId, {}).ids.length, 2, "both messages are still filed");
});

test("no auto-reply when off, outside the dates, to lists, bulk, null senders, Bcc or auto-submitted mail", async () => {
  const cases = [
    ["disabled", { ...AWAY, isEnabled: false }, {}],
    ["not started", { ...AWAY, fromDate: "2027-01-01T00:00:00Z" }, {}],
    ["ended", { ...AWAY, toDate: "2026-12-01T00:00:00Z" }, {}],
    ["mailing list", AWAY, { raw: raw({ extra: "List-Id: <team.example>" }) }],
    ["bulk", AWAY, { raw: raw({ extra: "Precedence: bulk" }) }],
    ["auto-submitted", AWAY, { raw: raw({ extra: "Auto-Submitted: auto-replied" }) }],
    ["null sender", AWAY, { mailFrom: "" }],
    ["noreply sender", AWAY, { mailFrom: "noreply@external.example" }],
    ["bcc only", AWAY, { raw: raw({ to: "someone@else.example" }) }],
  ];
  for (const [name, vacation, msg] of cases) {
    const { store, accountId } = seed(STORES[0][1]);
    store.setVacationResponse(accountId, vacation);
    const { calls, delivery: d } = delivery(store);
    await d.deliver({ mailFrom: msg.mailFrom ?? BOB, rcptTo: [ALICE], raw: msg.raw ?? raw() });
    await tick();
    assert.equal(calls.length, 0, name);
  }
});

test("a failing auto-reply never loses the delivered message", async () => {
  const { store, accountId } = seed(STORES[0][1]);
  store.setVacationResponse(accountId, AWAY);
  const d = createInboundDelivery(store, { autoReply: async () => { throw new Error("queue down"); }, now: () => NOW });
  const results = await d.deliver({ mailFrom: BOB, rcptTo: [ALICE], raw: raw() });
  await tick();
  assert.equal(results[0].stored, true);
  assert.equal(store.queryEmailIds(accountId, {}).ids.length, 1);
});

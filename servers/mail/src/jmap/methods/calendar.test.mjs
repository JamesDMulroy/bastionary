import assert from "node:assert/strict";
import { test } from "node:test";
import { createCalendarHandlers } from "./calendar.mjs";
import { createMemoryStore } from "../../store/memoryStore.mjs";

function seed() {
  const store = createMemoryStore();
  const acct = store.createAccount({ email: "me@mail.example.net", oidcSubject: "sub-1" });
  const cal = store.createCalendar(acct.id, { name: "Work" });
  const handlers = createCalendarHandlers(store, {});
  const ctx = { accountId: acct.id };
  return { store, handlers, ctx, accountId: acct.id, cal };
}

test("Calendar/get with ids null returns the calendar in JMAP shape", async () => {
  const { handlers, ctx, accountId, cal } = seed();
  const res = await handlers["Calendar/get"]({ accountId, ids: null }, ctx);
  assert.equal(res.accountId, accountId);
  assert.equal(typeof res.state, "string");
  assert.deepEqual(res.notFound, []);
  assert.equal(res.list.length, 1);
  assert.equal(res.list[0].id, cal.id);
  assert.equal(res.list[0].name, "Work");
  assert.equal(res.list[0].isVisible, true);
});

test("Calendar/get puts unknown ids in notFound", async () => {
  const { handlers, ctx, accountId, cal } = seed();
  const res = await handlers["Calendar/get"]({ accountId, ids: [cal.id, "nope"] }, ctx);
  assert.deepEqual(res.list.map((c) => c.id), [cal.id]);
  assert.deepEqual(res.notFound, ["nope"]);
});

test("Calendar/changes reports a calendar created after sinceState", async () => {
  const { store, handlers, ctx, accountId } = seed();
  const before = (await handlers["Calendar/get"]({ accountId, ids: null }, ctx)).state;
  const second = store.createCalendar(accountId, { name: "Home" });
  const res = await handlers["Calendar/changes"]({ accountId, sinceState: before }, ctx);
  assert.deepEqual(res.created, [second.id]);
  assert.deepEqual(res.updated, []);
  assert.deepEqual(res.destroyed, []);
  assert.equal(typeof res.newState, "string");
  assert.equal(res.hasMoreChanges, false);
});

test("Calendar/set create returns created map keyed by creation id", async () => {
  const { handlers, ctx, accountId } = seed();
  const res = await handlers["Calendar/set"]({ accountId, create: { k1: { name: "Side" } } }, ctx);
  assert.ok(res.created.k1);
  const newId = res.created.k1.id;
  assert.equal(typeof newId, "string");
  const got = await handlers["Calendar/get"]({ accountId, ids: [newId] }, ctx);
  assert.equal(got.list[0].name, "Side");
});

test("Calendar/set update changes the name", async () => {
  const { handlers, ctx, accountId, cal } = seed();
  const res = await handlers["Calendar/set"]({ accountId, update: { [cal.id]: { name: "Renamed" } } }, ctx);
  assert.ok(res.updated && cal.id in res.updated);
  const got = await handlers["Calendar/get"]({ accountId, ids: [cal.id] }, ctx);
  assert.equal(got.list[0].name, "Renamed");
});

test("Calendar/set destroy removes the calendar so get shows notFound", async () => {
  const { handlers, ctx, accountId, cal } = seed();
  const res = await handlers["Calendar/set"]({ accountId, destroy: [cal.id] }, ctx);
  assert.deepEqual(res.destroyed, [cal.id]);
  const got = await handlers["Calendar/get"]({ accountId, ids: [cal.id] }, ctx);
  assert.deepEqual(got.list, []);
  assert.deepEqual(got.notFound, [cal.id]);
});

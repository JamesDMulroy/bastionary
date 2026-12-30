import assert from "node:assert/strict";
import { test } from "node:test";
import { createCalendarEventHandlers } from "./calendarEvent.mjs";
import { createMemoryStore } from "../../store/memoryStore.mjs";

function seed() {
  const store = createMemoryStore();
  const acct = store.createAccount({ email: "me@mail.example.net", oidcSubject: "sub-1" });
  const cal = store.createCalendar(acct.id, { name: "Work" });
  const handlers = createCalendarEventHandlers(store, { newUid: () => "uid-1" });
  const ctx = { accountId: acct.id };
  return { store, handlers, ctx, accountId: acct.id, cal };
}

async function createStandup({ handlers, ctx, accountId, cal }) {
  const res = await handlers["CalendarEvent/set"](
    {
      accountId,
      create: {
        k1: { calendarId: cal.id, title: "Standup", start: "2026-12-02T09:00:00Z", duration: "PT30M" },
      },
    },
    ctx,
  );
  return res.created.k1.id;
}

test("CalendarEvent/set create returns created entry with id", async () => {
  const env = seed();
  const res = await env.handlers["CalendarEvent/set"](
    {
      accountId: env.accountId,
      create: {
        k1: { calendarId: env.cal.id, title: "Standup", start: "2026-12-02T09:00:00Z", duration: "PT30M" },
      },
    },
    env.ctx,
  );
  assert.ok(res.created.k1);
  assert.equal(typeof res.created.k1.id, "string");
});

test("CalendarEvent/get returns title, uid and @type Event", async () => {
  const env = seed();
  const id = await createStandup(env);
  const res = await env.handlers["CalendarEvent/get"]({ accountId: env.accountId, ids: [id] }, env.ctx);
  assert.deepEqual(res.notFound, []);
  assert.equal(res.list.length, 1);
  assert.equal(res.list[0].id, id);
  assert.equal(res.list[0].title, "Standup");
  assert.equal(res.list[0].uid, "uid-1");
  assert.equal(res.list[0]["@type"], "Event");
});

test("CalendarEvent/query finds the event inside the window", async () => {
  const env = seed();
  const id = await createStandup(env);
  const res = await env.handlers["CalendarEvent/query"](
    {
      accountId: env.accountId,
      filter: { after: "2026-12-02T00:00:00Z", before: "2026-12-03T00:00:00Z", inCalendar: env.cal.id },
      calculateTotal: true,
    },
    env.ctx,
  );
  assert.deepEqual(res.ids, [id]);
  assert.equal(res.total, 1);
  assert.equal(typeof res.queryState, "string");
});

test("CalendarEvent/query for the next week returns no ids", async () => {
  const env = seed();
  await createStandup(env);
  const res = await env.handlers["CalendarEvent/query"](
    {
      accountId: env.accountId,
      filter: { after: "2026-12-09T00:00:00Z", before: "2026-12-16T00:00:00Z", inCalendar: env.cal.id },
    },
    env.ctx,
  );
  assert.deepEqual(res.ids, []);
});

test("CalendarEvent/set update changes the title", async () => {
  const env = seed();
  const id = await createStandup(env);
  const res = await env.handlers["CalendarEvent/set"](
    { accountId: env.accountId, update: { [id]: { title: "New" } } },
    env.ctx,
  );
  assert.ok(res.updated && id in res.updated);
  const got = await env.handlers["CalendarEvent/get"]({ accountId: env.accountId, ids: [id] }, env.ctx);
  assert.equal(got.list[0].title, "New");
});

test("CalendarEvent/set destroy removes the event so get shows notFound", async () => {
  const env = seed();
  const id = await createStandup(env);
  const res = await env.handlers["CalendarEvent/set"]({ accountId: env.accountId, destroy: [id] }, env.ctx);
  assert.deepEqual(res.destroyed, [id]);
  const got = await env.handlers["CalendarEvent/get"]({ accountId: env.accountId, ids: [id] }, env.ctx);
  assert.deepEqual(got.list, []);
  assert.deepEqual(got.notFound, [id]);
});

test("CalendarEvent/changes lists an event created after sinceState", async () => {
  const env = seed();
  const before = (await env.handlers["CalendarEvent/get"]({ accountId: env.accountId, ids: [] }, env.ctx)).state;
  const id = await createStandup(env);
  const res = await env.handlers["CalendarEvent/changes"](
    { accountId: env.accountId, sinceState: before },
    env.ctx,
  );
  assert.deepEqual(res.created, [id]);
  assert.equal(typeof res.newState, "string");
});

test("CalendarEvent/set create without title lands in notCreated as invalidProperties", async () => {
  const env = seed();
  const res = await env.handlers["CalendarEvent/set"](
    {
      accountId: env.accountId,
      create: { k1: { calendarId: env.cal.id, start: "2026-12-02T09:00:00Z", duration: "PT30M" } },
    },
    env.ctx,
  );
  assert.ok(res.notCreated.k1);
  assert.equal(res.notCreated.k1.type, "invalidProperties");
});

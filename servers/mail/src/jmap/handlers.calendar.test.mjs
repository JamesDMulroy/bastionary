import assert from "node:assert/strict";
import { test } from "node:test";
import { createHandlers } from "./handlers.mjs";
import { dispatch } from "./dispatch.mjs";
import { createMemoryStore } from "../store/memoryStore.mjs";

const CALENDAR_METHODS = [
  "Calendar/get",
  "Calendar/set",
  "Calendar/changes",
  "CalendarEvent/get",
  "CalendarEvent/query",
  "CalendarEvent/set",
  "CalendarEvent/changes",
];

function seed() {
  const store = createMemoryStore();
  const acct = store.createAccount({ email: "me@mail.example.net", oidcSubject: "sub-1" });
  const handlers = createHandlers(store, {});
  return { store, handlers, ctx: { accountId: acct.id } };
}

test("createHandlers exposes the calendar methods", () => {
  const { handlers } = seed();
  for (const name of CALENDAR_METHODS) {
    assert.equal(typeof handlers[name], "function", `${name} should be a function`);
  }
});

test("dispatch routes Calendar/get through createHandlers", async () => {
  const { handlers, ctx } = seed();
  const res = await dispatch(
    {
      using: ["urn:ietf:params:jmap:core", "urn:ietf:params:jmap:calendars"],
      methodCalls: [["Calendar/get", {}, "c1"]],
    },
    handlers,
    ctx,
  );
  assert.equal(res.methodResponses[0][0], "Calendar/get");
});

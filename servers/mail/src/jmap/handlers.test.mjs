import assert from "node:assert/strict";
import { test } from "node:test";
import { createHandlers } from "./handlers.mjs";
import { dispatch } from "./dispatch.mjs";
import { createMemoryStore } from "../store/memoryStore.mjs";

// Build a store seeded with an account, an inbox + archive, and a 2-email thread.
function seed() {
  const store = createMemoryStore();
  const acct = store.createAccount({ email: "me@mail.example.net", oidcSubject: "sub-1" });
  const inbox = store.createMailbox(acct.id, { name: "Inbox", role: "inbox" });
  const archive = store.createMailbox(acct.id, { name: "Archive", role: "archive" });
  store.addIdentity(acct.id, { email: "me@mail.example.net", name: "Me" });
  const a = store.createEmail(acct.id, {
    mailboxIds: [inbox.id], subject: "Root", messageId: "<1@x>",
    from: [{ email: "alice@x", name: "Alice" }], receivedAt: 100,
  });
  const b = store.createEmail(acct.id, {
    mailboxIds: [inbox.id], subject: "Re: Root", messageId: "<2@x>",
    inReplyTo: "<1@x>", references: ["<1@x>"], receivedAt: 200,
  });
  const handlers = createHandlers(store);
  const ctx = { accountId: acct.id };
  const call = (req) => dispatch(req, handlers, ctx);
  return { store, handlers, ctx, call, accountId: acct.id, inboxId: inbox.id, archiveId: archive.id, a, b };
}

test("Core/echo round-trips args", async () => {
  const { call } = seed();
  const res = await call({ using: [], methodCalls: [["Core/echo", { hi: 1 }, "c0"]] });
  assert.deepEqual(res.methodResponses[0], ["Core/echo", { hi: 1 }, "c0"]);
});

test("token-bound account rejects foreign accountId on every JMAP handler", async () => {
  const store = createMemoryStore();
  const alice = store.createAccount({ email: "alice@example.com", oidcSubject: "alice" });
  const bob = store.createAccount({ email: "bob@example.com", oidcSubject: "bob" });
  store.createMailbox(alice.id, { name: "Inbox", role: "inbox" });
  const bobInbox = store.createMailbox(bob.id, { name: "Inbox", role: "inbox" });
  const secret = store.createEmail(bob.id, {
    mailboxIds: [bobInbox.id],
    subject: "Bob private message",
    textBody: "secret",
    receivedAt: 1,
  });
  const handlers = createHandlers(store);

  const result = await dispatch(
    {
      using: [],
      methodCalls: [
        ["Email/get", { accountId: bob.id, ids: [secret.id], fetchTextBodyValues: true }, "g"],
        ["Email/set", { accountId: bob.id, destroy: [secret.id] }, "s"],
        ["Mailbox/get", { accountId: bob.id, ids: [bobInbox.id] }, "m"],
        ["Mailbox/query", { accountId: bob.id }, "mq"],
        ["Identity/set", { accountId: bob.id, update: { "id-x": { name: "hacked" } } }, "is"],
      ],
    },
    handlers,
    { accountId: alice.id },
  );

  assert.deepEqual(
    result.methodResponses.map((response) => response.slice(0, 2)),
    [
      ["error", { type: "accountNotFound" }],
      ["error", { type: "accountNotFound" }],
      ["error", { type: "accountNotFound" }],
      ["error", { type: "accountNotFound" }],
      ["error", { type: "accountNotFound" }],
    ],
  );
  assert.equal(store.getEmails(bob.id, [secret.id]).length, 1, "foreign mutation was denied");
});

test("Mailbox/get returns all mailboxes with roles, and notFound", async () => {
  const { call, inboxId } = seed();
  const [name, res] = (await call({ using: [], methodCalls: [["Mailbox/get", { ids: null }, "c1"]] })).methodResponses[0];
  assert.equal(name, "Mailbox/get");
  assert.equal(res.list.length, 2);
  assert.ok(res.list.find((m) => m.id === inboxId && m.role === "inbox"));
  const miss = (await call({ using: [], methodCalls: [["Mailbox/get", { ids: ["nope"] }, "c"]] })).methodResponses[0][1];
  assert.deepEqual(miss.notFound, ["nope"]);
});

test("Mailbox/set create makes a user folder that Mailbox/get returns", async () => {
  const { call } = seed();
  const res = (await call({
    using: [],
    methodCalls: [["Mailbox/set", { create: { tmp: { name: "Projects" } } }, "c"]],
  })).methodResponses[0][1];
  const id = res.created.tmp.id;
  assert.ok(id, "created id present");
  assert.equal(res.created.tmp.myRights.mayDelete, true);
  assert.notEqual(res.newState, res.oldState, "state bumped");
  const list = (await call({ using: [], methodCalls: [["Mailbox/get", { ids: null }, "g"]] })).methodResponses[0][1].list;
  const made = list.find((m) => m.id === id);
  assert.equal(made.name, "Projects");
  assert.equal(made.role, null);
});

test("Mailbox/set create rejects blank name, client-set role, and missing parent", async () => {
  const { call } = seed();
  const res = (await call({
    using: [],
    methodCalls: [["Mailbox/set", {
      create: {
        blank: { name: "   " },
        withRole: { name: "Fake Inbox", role: "inbox" },
        orphan: { name: "Child", parentId: "mb-nope" },
      },
    }, "c"]],
  })).methodResponses[0][1];
  assert.equal(res.created, null);
  assert.deepEqual(res.notCreated.blank.properties, ["name"]);
  assert.deepEqual(res.notCreated.withRole.properties, ["role"]);
  assert.deepEqual(res.notCreated.orphan.properties, ["parentId"]);
});

test("Mailbox/set rejects a duplicate sibling name", async () => {
  const { call } = seed();
  await call({ using: [], methodCalls: [["Mailbox/set", { create: { a: { name: "Work" } } }, "c1"]] });
  const res = (await call({ using: [], methodCalls: [["Mailbox/set", { create: { b: { name: "work" } } }, "c2"]] })).methodResponses[0][1];
  assert.equal(res.created, null);
  assert.deepEqual(res.notCreated.b.properties, ["name"]);
});

test("Mailbox/set update renames and re-parents a user folder; role mailboxes are protected", async () => {
  const { call, inboxId } = seed();
  const parent = (await call({ using: [], methodCalls: [["Mailbox/set", { create: { p: { name: "Parent" } } }, "c1"]] })).methodResponses[0][1].created.p.id;
  const child = (await call({ using: [], methodCalls: [["Mailbox/set", { create: { c: { name: "Child" } } }, "c2"]] })).methodResponses[0][1].created.c.id;
  const res = (await call({
    using: [],
    methodCalls: [["Mailbox/set", { update: {
      [child]: { name: "Renamed", parentId: parent },
      [inboxId]: { name: "Hacked" },
    } }, "u"]],
  })).methodResponses[0][1];
  assert.equal(res.updated[child], null);
  assert.equal(res.notUpdated[inboxId].type, "forbidden");
  const list = (await call({ using: [], methodCalls: [["Mailbox/get", { ids: null }, "g"]] })).methodResponses[0][1].list;
  const moved = list.find((m) => m.id === child);
  assert.equal(moved.name, "Renamed");
  assert.equal(moved.parentId, parent);
  assert.equal(list.find((m) => m.id === inboxId).name, "Inbox", "role mailbox unchanged");
});

test("Mailbox/set update rejects a parent cycle (self and descendant)", async () => {
  const { call } = seed();
  const parent = (await call({ using: [], methodCalls: [["Mailbox/set", { create: { p: { name: "P" } } }, "c1"]] })).methodResponses[0][1].created.p.id;
  const child = (await call({ using: [], methodCalls: [["Mailbox/set", { create: { c: { name: "C", parentId: parent } } }, "c2"]] })).methodResponses[0][1].created.c.id;
  const res = (await call({
    using: [],
    methodCalls: [["Mailbox/set", { update: { [parent]: { parentId: parent } } }, "u1"]],
  })).methodResponses[0][1];
  assert.deepEqual(res.notUpdated[parent].properties, ["parentId"]);
  const res2 = (await call({ using: [], methodCalls: [["Mailbox/set", { update: { [parent]: { parentId: child } } }, "u2"]] })).methodResponses[0][1];
  assert.deepEqual(res2.notUpdated[parent].properties, ["parentId"]);
});

test("Mailbox/set destroy: role-protected, refuses non-empty / has-child, succeeds when empty", async () => {
  const { call, store, accountId, inboxId } = seed();
  // A user folder with an email in it and a child folder.
  const folder = (await call({ using: [], methodCalls: [["Mailbox/set", { create: { f: { name: "Keep" } } }, "c"]] })).methodResponses[0][1].created.f.id;
  const child = (await call({ using: [], methodCalls: [["Mailbox/set", { create: { c: { name: "Sub", parentId: folder } } }, "cc"]] })).methodResponses[0][1].created.c.id;
  store.createEmail(accountId, { mailboxIds: [folder], subject: "hi", receivedAt: 1 });

  const res = (await call({ using: [], methodCalls: [["Mailbox/set", { destroy: [inboxId, folder] } , "d"]] })).methodResponses[0][1];
  assert.equal(res.destroyed, null);
  assert.equal(res.notDestroyed[inboxId].type, "forbidden");
  assert.equal(res.notDestroyed[folder].type, "mailboxHasChild");

  // Remove the child, then it still has an email -> mailboxHasEmail.
  await call({ using: [], methodCalls: [["Mailbox/set", { destroy: [child] }, "d2"]] });
  const res2 = (await call({ using: [], methodCalls: [["Mailbox/set", { destroy: [folder] }, "d3"]] })).methodResponses[0][1];
  assert.equal(res2.notDestroyed[folder].type, "mailboxHasEmail");

  // onDestroyRemoveEmails:true lets it go.
  const res3 = (await call({ using: [], methodCalls: [["Mailbox/set", { destroy: [folder], onDestroyRemoveEmails: true }, "d4"]] })).methodResponses[0][1];
  assert.deepEqual(res3.destroyed, [folder]);
});

test("Mailbox/set destroy with onDestroyRemoveEmails leaves NO email pointing at the destroyed mailbox", async () => {
  const { call, store, accountId, inboxId } = seed();
  const folder = (await call({ using: [], methodCalls: [["Mailbox/set", { create: { f: { name: "Zone" } } }, "c"]] })).methodResponses[0][1].created.f.id;
  // One email ALSO in Inbox (must survive) and one ONLY in the folder (must be destroyed).
  const shared = store.createEmail(accountId, { mailboxIds: [folder, inboxId], subject: "shared", receivedAt: 10 });
  const only = store.createEmail(accountId, { mailboxIds: [folder], subject: "only", receivedAt: 20 });

  const res = (await call({ using: [], methodCalls: [["Mailbox/set", { destroy: [folder], onDestroyRemoveEmails: true }, "d"]] })).methodResponses[0][1];
  assert.deepEqual(res.destroyed, [folder]);

  const survivor = store.getEmails(accountId, [shared.id])[0];
  assert.ok(survivor, "email that was also in Inbox survives");
  assert.deepEqual(survivor.mailboxIds, [inboxId], "destroyed mailbox id removed from mailboxIds");
  assert.equal(store.getEmails(accountId, [only.id]).length, 0, "email that was ONLY in the folder is destroyed");

  // No surviving email may still reference the destroyed mailbox.
  const dangling = store
    .queryEmailIds(accountId, {})
    .ids.map((id) => store.getEmails(accountId, [id])[0])
    .filter((e) => (e.mailboxIds ?? []).includes(folder));
  assert.deepEqual(dangling, [], "zero dangling references to the destroyed mailbox");
});

test("Mailbox/set honors ifInState (stateMismatch) and rejects foreign account", async () => {
  const { call, accountId } = seed();
  const bad = await call({ using: [], methodCalls: [["Mailbox/set", { ifInState: "not-the-state", create: { x: { name: "X" } } }, "s"]] });
  assert.deepEqual(bad.methodResponses[0].slice(0, 2), ["error", { type: "stateMismatch" }]);
  const foreign = await call({ using: [], methodCalls: [["Mailbox/set", { accountId: "someone-else", create: { x: { name: "X" } } }, "s"]] });
  assert.deepEqual(foreign.methodResponses[0].slice(0, 2), ["error", { type: "accountNotFound" }]);
});

test("Email/query then Email/get via a result back-reference", async () => {
  const { call, inboxId } = seed();
  const res = await call({
    using: [],
    methodCalls: [
      ["Email/query", { filter: { inMailbox: inboxId }, sort: [{ property: "receivedAt", isAscending: true }] }, "q"],
      ["Email/get", { "#ids": { resultOf: "q", name: "Email/query", path: "/ids" }, properties: ["subject"] }, "g"],
    ],
  });
  const q = res.methodResponses[0][1];
  assert.equal(q.total, 2);
  const g = res.methodResponses[1][1];
  assert.deepEqual(g.list.map((e) => e.subject), ["Root", "Re: Root"]);
});

test("Thread/get groups the reply with its root", async () => {
  const { call, store, accountId, a } = seed();
  const threadId = store.getEmails(accountId, [a.id])[0].threadId;
  const res = (await call({ using: [], methodCalls: [["Thread/get", { ids: [threadId] }, "t"]] })).methodResponses[0][1];
  assert.equal(res.list.length, 1);
  assert.equal(res.list[0].emailIds.length, 2);
  assert.equal(res.list[0].emailIds[0], a.id); // ordered by receivedAt
});

test("Email/set patches keywords + moves mailbox, bumps state", async () => {
  const { call, accountId, store, inboxId, archiveId, a } = seed();
  const before = store.stateOf(accountId, "Email");
  const res = (await call({
    using: [],
    methodCalls: [["Email/set", {
      update: { [a.id]: { "keywords/$seen": true, mailboxIds: { [archiveId]: true } } },
    }, "s"]],
  })).methodResponses[0][1];
  assert.equal(res.updated[a.id], null);
  assert.notEqual(res.newState, before);
  const got = store.getEmails(accountId, [a.id])[0];
  assert.deepEqual(got.keywords, ["$seen"]);
  assert.deepEqual(got.mailboxIds, [archiveId]);
  assert.ok(!got.mailboxIds.includes(inboxId));
});

test("Email/set ifInState mismatch → stateMismatch error", async () => {
  const { call, a } = seed();
  const res = (await call({
    using: [],
    methodCalls: [["Email/set", { ifInState: "wrong", update: { [a.id]: { "keywords/$seen": true } } }, "s"]],
  })).methodResponses[0];
  assert.equal(res[0], "error");
  assert.equal(res[1].type, "stateMismatch");
});

test("Email/set destroy removes the email", async () => {
  const { call, accountId, store, a } = seed();
  const res = (await call({ using: [], methodCalls: [["Email/set", { destroy: [a.id] }, "s"]] })).methodResponses[0][1];
  assert.deepEqual(res.destroyed, [a.id]);
  assert.equal(store.getEmails(accountId, [a.id]).length, 0);
});

test("Email/changes reports a created delta from the base state", async () => {
  const store = createMemoryStore();
  const acct = store.createAccount({ email: "x@x", oidcSubject: "s" });
  const inbox = store.createMailbox(acct.id, { name: "Inbox", role: "inbox" });
  const base = store.stateOf(acct.id, "Email");
  const e = store.createEmail(acct.id, { mailboxIds: [inbox.id], receivedAt: 1 });
  const handlers = createHandlers(store);
  const res = (await dispatch(
    { using: [], methodCalls: [["Email/changes", { sinceState: base, maxChanges: 50 }, "ch"]] },
    handlers, { accountId: acct.id },
  )).methodResponses[0][1];
  assert.deepEqual(res.created, [e.id]);
  assert.equal(res.newState, store.stateOf(acct.id, "Email"));
});

test("Email/changes with a garbage state → cannotCalculateChanges error", async () => {
  const { call } = seed();
  const res = (await call({ using: [], methodCalls: [["Email/changes", { sinceState: "garbage", maxChanges: 50 }, "ch"]] })).methodResponses[0];
  assert.equal(res[0], "error");
  assert.equal(res[1].type, "cannotCalculateChanges");
});

test("Identity/get returns the sending identity", async () => {
  const { call } = seed();
  const res = (await call({ using: [], methodCalls: [["Identity/get", { ids: null }, "i"]] })).methodResponses[0][1];
  assert.equal(res.list.length, 1);
  assert.equal(res.list[0].email, "me@mail.example.net");
  assert.equal(res.list[0].mayDelete, true); // full Identity shape
});

test("Mailbox/query returns the account's mailbox ids, paginated, with total", async () => {
  const { call, inboxId, archiveId } = seed();
  const res = (await call({ using: [], methodCalls: [["Mailbox/query", {}, "mq"]] })).methodResponses[0][1];
  assert.equal(res.total, 2);
  assert.deepEqual([...res.ids].sort(), [archiveId, inboxId].sort());
  // limit windows the result but total still reflects the full match count.
  const limited = (await call({ using: [], methodCalls: [["Mailbox/query", { limit: 1 }, "mq2"]] })).methodResponses[0][1];
  assert.equal(limited.ids.length, 1);
  assert.equal(limited.total, 2);
  assert.equal(limited.position, 0);
});

test("Mailbox/query filters by role and by parentId", async () => {
  const { call, inboxId } = seed();
  const byRole = (await call({ using: [], methodCalls: [["Mailbox/query", { filter: { role: "inbox" } }, "r"]] })).methodResponses[0][1];
  assert.deepEqual(byRole.ids, [inboxId]);
  // A child folder under the inbox is found by parentId; top-level roles are not.
  await call({ using: [], methodCalls: [["Mailbox/set", { create: { c: { name: "Sub", parentId: inboxId } } }, "c"]] });
  const kids = (await call({ using: [], methodCalls: [["Mailbox/query", { filter: { parentId: inboxId } }, "k"]] })).methodResponses[0][1];
  assert.equal(kids.total, 1);
  const tops = (await call({ using: [], methodCalls: [["Mailbox/query", { filter: { parentId: null } }, "t"]] })).methodResponses[0][1];
  assert.equal(tops.total, 2); // inbox + archive (the sub is excluded)
});

test("Mailbox/query is account-scoped: a token cannot enumerate another account's folders", async () => {
  const store = createMemoryStore();
  const alice = store.createAccount({ email: "alice@example.com", oidcSubject: "alice" });
  const bob = store.createAccount({ email: "bob@example.com", oidcSubject: "bob" });
  store.createMailbox(alice.id, { name: "Inbox", role: "inbox" });
  const bobInbox = store.createMailbox(bob.id, { name: "Inbox", role: "inbox" });
  const handlers = createHandlers(store);
  // Alice's token, no explicit accountId → sees only Alice's mailbox, never Bob's.
  const mine = (await dispatch({ using: [], methodCalls: [["Mailbox/query", {}, "q"]] }, handlers, { accountId: alice.id })).methodResponses[0][1];
  assert.equal(mine.total, 1);
  assert.ok(!mine.ids.includes(bobInbox.id), "Bob's mailbox id must not leak to Alice");
  // Naming Bob's account is rejected outright.
  const foreign = (await dispatch({ using: [], methodCalls: [["Mailbox/query", { accountId: bob.id }, "q"]] }, handlers, { accountId: alice.id })).methodResponses[0];
  assert.deepEqual(foreign.slice(0, 2), ["error", { type: "accountNotFound" }]);
});

test("Mailbox/query rejects a pathologically-nested filter (depth-bound DoS guard)", async () => {
  const { call } = seed();
  // Build a filter nested well past the MAX_FILTER_DEPTH (20).
  let deep = { role: "inbox" };
  for (let i = 0; i < 60; i++) deep = { operator: "AND", conditions: [deep] };
  const res = (await call({ using: [], methodCalls: [["Mailbox/query", { filter: deep }, "deep"]] })).methodResponses[0];
  assert.deepEqual(res.slice(0, 2), ["error", { type: "unsupportedFilter" }]);
  // A shallow nested filter still works (regression guard for the happy path).
  const ok = (await call({ using: [], methodCalls: [["Mailbox/query", { filter: { operator: "AND", conditions: [{ role: "inbox" }] } }, "ok"]] })).methodResponses[0][1];
  assert.equal(ok.total, 1);
});

test("Identity/set update persists a signature and bumps Identity state", async () => {
  const { call } = seed();
  const before = (await call({ using: [], methodCalls: [["Identity/get", { ids: null }, "g"]] })).methodResponses[0][1];
  const id = before.list[0].id;
  const res = (await call({
    using: [],
    methodCalls: [["Identity/set", { update: { [id]: { htmlSignature: "<p>me</p>", textSignature: "me" } } }, "s"]],
  })).methodResponses[0][1];
  assert.deepEqual(res.updated, { [id]: null });
  assert.equal(res.notUpdated, null);
  assert.notEqual(res.newState, res.oldState, "Identity state bumped");
  const after = (await call({ using: [], methodCalls: [["Identity/get", { ids: [id] }, "g2"]] })).methodResponses[0][1];
  assert.equal(after.list[0].htmlSignature, "<p>me</p>");
  assert.equal(after.list[0].textSignature, "me");
});

test("Identity/set rejects immutable props, unknown ids, and client create/destroy", async () => {
  const { call } = seed();
  const g = (await call({ using: [], methodCalls: [["Identity/get", { ids: null }, "g"]] })).methodResponses[0][1];
  const id = g.list[0].id;
  const res = (await call({
    using: [],
    methodCalls: [["Identity/set", {
      update: { [id]: { email: "evil@x" }, "id-nope": { name: "x" } },
      create: { fresh: { email: "new@x" } },
      destroy: ["id-nope"],
    }, "s"]],
  })).methodResponses[0][1];
  assert.deepEqual(res.notUpdated[id].properties, ["email"]);
  assert.equal(res.notUpdated["id-nope"].type, "notFound");
  assert.equal(res.notCreated.fresh.type, "forbidden");
  assert.equal(res.notDestroyed["id-nope"].type, "notFound");
  assert.equal(res.updated, null);
});

test("Identity/set honors ifInState (stateMismatch)", async () => {
  const { call } = seed();
  const g = (await call({ using: [], methodCalls: [["Identity/get", { ids: null }, "g"]] })).methodResponses[0][1];
  const id = g.list[0].id;
  const r = (await call({ using: [], methodCalls: [["Identity/set", { ifInState: "wrong", update: { [id]: { name: "x" } } }, "s"]] })).methodResponses[0];
  assert.deepEqual(r.slice(0, 2), ["error", { type: "stateMismatch" }]);
});

test("Identity/set is account-scoped: a token cannot mutate another account's identity", async () => {
  const store = createMemoryStore();
  const alice = store.createAccount({ email: "alice@example.com", oidcSubject: "alice" });
  const bob = store.createAccount({ email: "bob@example.com", oidcSubject: "bob" });
  store.addIdentity(alice.id, { email: "alice@example.com", name: "Alice" });
  const bobIdentity = store.addIdentity(bob.id, { email: "bob@example.com", name: "Bob" });
  const handlers = createHandlers(store);
  // Alice's token targeting Bob's identity id (Alice's own account) → notFound,
  // never mutates Bob's identity.
  const res = (await dispatch({
    using: [],
    methodCalls: [["Identity/set", { update: { [bobIdentity.id]: { name: "HACKED" } } }, "s"]],
  }, handlers, { accountId: alice.id })).methodResponses[0][1];
  assert.equal(res.notUpdated[bobIdentity.id].type, "notFound");
  assert.equal(res.updated, null);
  assert.equal(store.getIdentity(bob.id, bobIdentity.id).name, "Bob", "Bob's identity is untouched");
});

test("Email/get emits ISO dates + keywords/mailboxIds maps + body values on demand", async () => {
  const store = createMemoryStore();
  const acct = store.createAccount({ email: "x@x", oidcSubject: "s" });
  const inbox = store.createMailbox(acct.id, { name: "Inbox", role: "inbox" });
  const e = store.createEmail(acct.id, {
    mailboxIds: [inbox.id], keywords: ["$seen"], subject: "Hi",
    textBody: "Hello body", receivedAt: 1_700_000_000_000,
  });
  const handlers = createHandlers(store);
  // Without body fetch: no bodyValues content.
  const list0 = (await dispatch({ using: [], methodCalls: [["Email/get", { ids: [e.id] }, "g"]] }, handlers, { accountId: acct.id })).methodResponses[0][1].list;
  assert.equal(list0[0].receivedAt, "2023-11-14T22:13:20.000Z"); // ISO, not epoch
  assert.deepEqual(list0[0].keywords, { $seen: true });
  assert.deepEqual(list0[0].mailboxIds, { [inbox.id]: true });
  assert.deepEqual(list0[0].bodyValues, {});
  // With fetchTextBodyValues: the text part value is returned.
  const list1 = (await dispatch({ using: [], methodCalls: [["Email/get", { ids: [e.id], fetchTextBodyValues: true }, "g"]] }, handlers, { accountId: acct.id })).methodResponses[0][1].list;
  assert.equal(list1[0].textBody[0].partId, "text");
  assert.equal(list1[0].bodyValues.text.value, "Hello body");
});

test("Mailbox/get reports unread + total counts", async () => {
  const store = createMemoryStore();
  const acct = store.createAccount({ email: "x@x", oidcSubject: "s" });
  const inbox = store.createMailbox(acct.id, { name: "Inbox", role: "inbox" });
  store.createEmail(acct.id, { mailboxIds: [inbox.id], receivedAt: 1 }); // unread
  store.createEmail(acct.id, { mailboxIds: [inbox.id], keywords: ["$seen"], receivedAt: 2 });
  const handlers = createHandlers(store);
  const mb = (await dispatch({ using: [], methodCalls: [["Mailbox/get", { ids: [inbox.id] }, "m"]] }, handlers, { accountId: acct.id })).methodResponses[0][1].list[0];
  assert.equal(mb.totalEmails, 2);
  assert.equal(mb.unreadEmails, 1);
  assert.equal(mb.myRights.mayReadItems, true);
});

test("Email/set create composes a draft from an EmailSetCreate", async () => {
  const store = createMemoryStore();
  const acct = store.createAccount({ email: "x@x", oidcSubject: "s" });
  const drafts = store.createMailbox(acct.id, { name: "Drafts", role: "drafts" });
  const handlers = createHandlers(store);
  const res = (await dispatch({
    using: [],
    methodCalls: [["Email/set", {
      create: {
        composer: {
          mailboxIds: { [drafts.id]: true },
          keywords: { $draft: true, $seen: true },
          from: [{ name: "Me", email: "me@mail.example.net" }],
          to: [{ name: "You", email: "you@example.com" }],
          subject: "Hello there",
          textBody: [{ partId: "t", type: "text/plain" }],
          bodyValues: { t: { value: "This is the draft body." } },
        },
      },
    }, "s"]],
  }, handlers, { accountId: acct.id })).methodResponses[0][1];

  const id = res.created.composer.id;
  assert.ok(id);
  assert.ok(res.created.composer.threadId);
  const got = store.getEmails(acct.id, [id])[0];
  assert.equal(got.subject, "Hello there");
  assert.equal(got.textBody, "This is the draft body.");
  assert.equal(got.preview, "This is the draft body."); // display preview from body
  assert.deepEqual(got.mailboxIds, [drafts.id]);
  assert.ok(got.keywords.includes("$draft"));
  assert.ok(got.messageId); // server-stamped Message-ID
});

test("Email/set update replaces the full body (draft autosave)", async () => {
  const store = createMemoryStore();
  const acct = store.createAccount({ email: "x@x", oidcSubject: "s" });
  const drafts = store.createMailbox(acct.id, { name: "Drafts", role: "drafts" });
  const e = store.createEmail(acct.id, { mailboxIds: [drafts.id], keywords: ["$draft"], subject: "v1", textBody: "first", receivedAt: 1 });
  const handlers = createHandlers(store);
  await dispatch({
    using: [],
    methodCalls: [["Email/set", {
      update: {
        [e.id]: {
          mailboxIds: { [drafts.id]: true },
          keywords: { $draft: true, $seen: true },
          subject: "v2",
          textBody: [{ partId: "t", type: "text/plain" }],
          bodyValues: { t: { value: "second version" } },
        },
      },
    }, "s"]],
  }, handlers, { accountId: acct.id });
  const got = store.getEmails(acct.id, [e.id])[0];
  assert.equal(got.subject, "v2");
  assert.equal(got.textBody, "second version");
  assert.equal(got.preview, "second version");
  assert.ok(got.keywords.includes("$seen"));
});

test("Email/query converts client ISO before/after to the numeric core filter", async () => {
  const store = createMemoryStore();
  const acct = store.createAccount({ email: "x@x", oidcSubject: "s" });
  const inbox = store.createMailbox(acct.id, { name: "Inbox", role: "inbox" });
  const older = store.createEmail(acct.id, { mailboxIds: [inbox.id], receivedAt: Date.parse("2023-01-01T00:00:00Z") });
  const newer = store.createEmail(acct.id, { mailboxIds: [inbox.id], receivedAt: Date.parse("2024-01-01T00:00:00Z") });
  const handlers = createHandlers(store);
  const res = (await dispatch({
    using: [],
    methodCalls: [["Email/query", { filter: { after: "2023-06-01T00:00:00Z" } }, "q"]],
  }, handlers, { accountId: acct.id })).methodResponses[0][1];
  assert.deepEqual(res.ids, [newer.id]); // older excluded by ISO `after`
  assert.ok(!res.ids.includes(older.id));
});

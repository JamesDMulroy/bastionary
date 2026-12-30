import assert from "node:assert/strict";
import { test } from "node:test";
import { createServer } from "node:http";
import { createJmapApp } from "./server.mjs";
import { createDemoStore, DEV_TOKEN } from "./dev/seed.mjs";

// Start the app on an ephemeral port and return { base, close }.
async function startApp() {
  const { store, accountId } = createDemoStore();
  const resolveToken = (t) => (t === DEV_TOKEN ? accountId : null);
  const app = createJmapApp({ store, resolveToken });
  const server = createServer((req, res) => { app(req, res); });
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  const { port } = server.address();
  return {
    base: `http://127.0.0.1:${port}`,
    accountId,
    close: () => new Promise((r) => server.close(r)),
  };
}

const auth = { Authorization: `Bearer ${DEV_TOKEN}`, "Content-Type": "application/json" };

test("healthz is public and reports operational", async () => {
  const app = await startApp();
  try {
    const r = await fetch(`${app.base}/healthz`);
    assert.equal(r.status, 200);
    assert.equal((await r.json()).operational, true);
  } finally {
    await app.close();
  }
});

test("session requires auth and advertises core + mail with a primary account", async () => {
  const app = await startApp();
  try {
    const unauth = await fetch(`${app.base}/.well-known/jmap`);
    assert.equal(unauth.status, 401);

    const r = await fetch(`${app.base}/.well-known/jmap`, { headers: auth });
    assert.equal(r.status, 200);
    const s = await r.json();
    assert.ok(s.capabilities["urn:ietf:params:jmap:core"]);
    assert.ok(s.capabilities["urn:ietf:params:jmap:mail"]);
    assert.equal(s.primaryAccounts["urn:ietf:params:jmap:mail"], app.accountId);
    assert.match(s.apiUrl, /\/jmap\/api$/);
    assert.equal(s.username, "demo@mail.example.net");
  } finally {
    await app.close();
  }
});

// The full client flow: discover session -> list mailboxes -> query inbox ->
// get messages -> read a message body -> mark it read (organize).
test("end-to-end: browse mailboxes, read a message, and mark it read over real HTTP", async () => {
  const app = await startApp();
  try {
    const session = await (await fetch(`${app.base}/.well-known/jmap`, { headers: auth })).json();
    const accountId = session.primaryAccounts["urn:ietf:params:jmap:mail"];
    const apiUrl = session.apiUrl;

    const call = async (methodCalls) =>
      (await (await fetch(apiUrl, {
        method: "POST",
        headers: auth,
        body: JSON.stringify({ using: ["urn:ietf:params:jmap:core", "urn:ietf:params:jmap:mail"], methodCalls }),
      })).json());

    // Mailboxes: the seeded standard set, with an inbox carrying unread mail.
    const mb = (await call([["Mailbox/get", { accountId, ids: null }, "m"]])).methodResponses[0][1];
    assert.equal(mb.list.length, 5);
    const inbox = mb.list.find((x) => x.role === "inbox");
    assert.ok(inbox);
    assert.equal(inbox.totalEmails, 3);
    assert.ok(inbox.unreadEmails >= 1);

    // Query the inbox newest-first, then fetch the list rows.
    const flow = await call([
      ["Email/query", { accountId, filter: { inMailbox: inbox.id }, sort: [{ property: "receivedAt", isAscending: false }] }, "q"],
      ["Email/get", { accountId, "#ids": { resultOf: "q", name: "Email/query", path: "/ids" }, properties: ["subject", "receivedAt", "keywords"] }, "g"],
    ]);
    const q = flow.methodResponses[0][1];
    const g = flow.methodResponses[1][1];
    assert.equal(q.total, 3);
    assert.equal(g.list.length, 3);
    assert.match(g.list[0].receivedAt, /Z$/); // ISO date, newest first

    // Read a message body (reader path: fetchTextBodyValues).
    const target = g.list.find((e) => e.subject === "Welcome to Bastionary Mail");
    const read = (await call([["Email/get", { accountId, ids: [target.id], properties: ["subject", "textBody", "htmlBody", "bodyValues"], fetchTextBodyValues: true, fetchHTMLBodyValues: true }, "r"]])).methodResponses[0][1];
    const body = read.list[0];
    const textPartId = body.textBody[0].partId;
    assert.match(body.bodyValues[textPartId].value, /first-party Bastionary Mail mail server/);

    // Organize: mark it read via a keyword patch, and confirm state advanced.
    const set = (await call([["Email/set", { accountId, update: { [target.id]: { "keywords/$seen": true } } }, "s"]])).methodResponses[0][1];
    assert.equal(set.updated[target.id], null);
    assert.notEqual(set.oldState, set.newState);

    // Re-fetch the inbox: unread count dropped by one.
    const mb2 = (await call([["Mailbox/get", { accountId, ids: [inbox.id] }, "m2"]])).methodResponses[0][1];
    assert.equal(mb2.list[0].unreadEmails, inbox.unreadEmails - 1);
  } finally {
    await app.close();
  }
});

// ── Blob download (JMAP §6.2 downloadUrl) ────────────────────────────────────
test("blob download serves text, html, and raw parts of a stored email", async () => {
  const app = await startApp();
  try {
    const call = async (methodCalls) =>
      (await (await fetch(`${app.base}${"/jmap/api"}`, { method: "POST", headers: auth, body: JSON.stringify({ using: [], methodCalls }) })).json());
    const inbox = (await call([["Mailbox/get", { accountId: app.accountId, ids: null }, "m"]])).methodResponses[0][1].list.find((x) => x.role === "inbox");
    const q = (await call([["Email/query", { accountId: app.accountId, filter: { inMailbox: inbox.id } }, "q"]])).methodResponses[0][1];
    const got = (await call([["Email/get", { accountId: app.accountId, ids: q.ids, properties: ["subject", "blobId", "textBody", "htmlBody"] }, "g"]])).methodResponses[0][1];
    const target = got.list.find((e) => e.subject === "Welcome to Bastionary Mail");
    const textPartId = target.textBody[0].partId; // "text"
    const htmlPartId = target.htmlBody[0].partId; // "html"

    const dl = (blobId, name = "msg") =>
      fetch(`${app.base}/jmap/download/${encodeURIComponent(app.accountId)}/${encodeURIComponent(blobId)}/${encodeURIComponent(name)}`, { headers: { Authorization: auth.Authorization } });

    const textRes = await dl(`${target.id}-${textPartId}`);
    assert.equal(textRes.status, 200);
    assert.match(textRes.headers.get("content-type"), /text\/plain/);
    assert.match(textRes.headers.get("content-disposition"), /attachment/);
    assert.match(await textRes.text(), /first-party Bastionary Mail mail server/);

    const htmlRes = await dl(`${target.id}-${htmlPartId}`);
    assert.equal(htmlRes.status, 200);
    assert.match(htmlRes.headers.get("content-type"), /text\/html/);
    assert.equal(htmlRes.headers.get("x-content-type-options"), "nosniff");

    const rawRes = await dl(target.blobId ?? `${target.id}-raw`);
    assert.equal(rawRes.status, 200);
    assert.match(rawRes.headers.get("content-type"), /message\/rfc822/);
    assert.match(await rawRes.text(), /^Subject: Welcome to Bastionary Mail/m);

    // Unknown blob → honest 404.
    const missing = await dl("em-doesnotexist-text");
    assert.equal(missing.status, 404);
  } finally {
    await app.close();
  }
});

test("blob download requires auth and rejects a foreign path accountId (IDOR guard)", async () => {
  const app = await startApp();
  try {
    // No token → 401.
    const unauth = await fetch(`${app.base}/jmap/download/${app.accountId}/em-1-text/x`);
    assert.equal(unauth.status, 401);

    // Valid token but a path accountId that is not the token's account → 404,
    // no store read leaked. (The token resolves to app.accountId only.)
    const foreign = await fetch(`${app.base}/jmap/download/some-other-account/em-1-text/x`, { headers: { Authorization: auth.Authorization } });
    assert.equal(foreign.status, 404);
  } finally {
    await app.close();
  }
});

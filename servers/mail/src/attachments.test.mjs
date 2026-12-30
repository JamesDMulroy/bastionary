// Attachments end to end: blob storage, MIME parsing and building, delivery,
// Email/set, sending, upload and download over HTTP, and the push stream.
import assert from "node:assert/strict";
import { test } from "node:test";
import { createServer } from "node:http";
import { createMemoryStore } from "./store/memoryStore.mjs";
import { createSqliteStore } from "./store/sqliteStore.mjs";
import { parseMime } from "./mime/parse.mjs";
import { buildMime } from "./mime/build.mjs";
import { createInboundDelivery } from "./inbound/deliver.mjs";
import { createHandlers } from "./jmap/handlers.mjs";
import { dispatch } from "./jmap/dispatch.mjs";
import { createJmapApp } from "./server.mjs";
import { createSmtpTransport } from "./transport/smtp.mjs";
import { startCaptureSmtp } from "./dev/captureSmtp.mjs";

const PDF = Buffer.from("%PDF-1.4 tiny test file\n");

function rawWithAttachment({ filenameHeader = 'filename="report.pdf"', cid = null, disposition = "attachment" } = {}) {
  return [
    "From: Bob <bob@external.com>",
    "To: Alice <alice@mail.example.net>",
    "Subject: Report",
    "Message-ID: <att1@external.com>",
    "MIME-Version: 1.0",
    'Content-Type: multipart/mixed; boundary="b1"',
    "",
    "--b1",
    "Content-Type: text/plain; charset=utf-8",
    "",
    "See attached.",
    "--b1",
    "Content-Type: application/pdf",
    `Content-Disposition: ${disposition}; ${filenameHeader}`,
    "Content-Transfer-Encoding: base64",
    ...(cid ? [`Content-ID: <${cid}>`] : []),
    "",
    PDF.toString("base64"),
    "--b1--",
    "",
  ].join("\r\n");
}

for (const [label, make] of [["memory", () => createMemoryStore()], ["sqlite", () => createSqliteStore(":memory:")]]) {
  test(`${label} store: put, get, cross-account isolation and sweep`, () => {
    const store = make();
    const a = store.createAccount({ email: "a@mail.example.net", oidcSubject: "a" });
    const b = store.createAccount({ email: "b@mail.example.net", oidcSubject: "b" });
    const inbox = store.createMailbox(a.id, { name: "Inbox", role: "inbox" });
    const kept = store.putBlob(a.id, { bytes: PDF, type: "application/pdf", now: 1000 });
    const stray = store.putBlob(a.id, { bytes: Buffer.from("x"), type: "text/plain", now: 1000 });
    assert.match(kept.blobId, /^B[0-9a-f]{24}$/);
    assert.equal(kept.size, PDF.length);
    assert.deepEqual(Buffer.from(store.getBlob(a.id, kept.blobId).bytes), PDF);
    assert.equal(store.getBlob(b.id, kept.blobId), null, "another account cannot read it");
    store.createEmail(a.id, {
      mailboxIds: [inbox.id], subject: "s", textBody: "t", receivedAt: 1,
      attachments: [{ blobId: kept.blobId, name: "r.pdf", type: "application/pdf", size: kept.size }],
    });
    const swept = store.sweepBlobs(5000);
    assert.equal(swept, 1, "only the unreferenced upload goes");
    assert.ok(store.getBlob(a.id, kept.blobId));
    assert.equal(store.getBlob(a.id, stray.blobId), null);
  });
}

test("parseMime returns attachment bytes, name, type and cid", () => {
  const p = parseMime(rawWithAttachment({ cid: "logo@x", disposition: "inline" }));
  assert.equal(p.hasAttachment, true);
  assert.equal(p.attachments.length, 1);
  const [att] = p.attachments;
  assert.equal(att.name, "report.pdf");
  assert.equal(att.type, "application/pdf");
  assert.equal(att.disposition, "inline");
  assert.equal(att.cid, "logo@x");
  assert.deepEqual(Buffer.from(att.bytes), PDF);
  assert.equal(p.textBody.trim(), "See attached.");
});

test("parseMime decodes an RFC 2231 file name", () => {
  const p = parseMime(rawWithAttachment({ filenameHeader: "filename*=UTF-8''r%C3%A9sum%C3%A9.pdf" }));
  assert.equal(p.attachments[0].name, "résumé.pdf");
});

test("inbound delivery stores the attachment and Email/get lists it", async () => {
  const store = createMemoryStore();
  const a = store.createAccount({ email: "alice@mail.example.net", oidcSubject: "alice" });
  store.createMailbox(a.id, { name: "Inbox", role: "inbox" });
  const delivery = createInboundDelivery(store, { now: () => 1_700_000_000_000 });
  const [r] = delivery.deliver({ mailFrom: "bob@external.com", rcptTo: ["alice@mail.example.net"], raw: rawWithAttachment() });
  assert.equal(r.stored, true);
  const handlers = createHandlers(store, {});
  const res = await dispatch({ using: [], methodCalls: [["Email/get", { ids: [r.emailId], properties: ["hasAttachment", "attachments", "bodyStructure"] }, "g"]] }, handlers, { accountId: a.id });
  const e = res.methodResponses[0][1].list[0];
  assert.equal(e.hasAttachment, true);
  assert.equal(e.attachments.length, 1);
  assert.equal(e.attachments[0].name, "report.pdf");
  assert.equal(e.attachments[0].size, PDF.length);
  assert.equal(e.bodyStructure.type, "multipart/mixed");
  assert.deepEqual(Buffer.from(store.getBlob(a.id, e.attachments[0].blobId).bytes), PDF);
});

test("buildMime writes multipart/mixed that parses back; a missing blob throws", () => {
  const blobs = new Map([["B1", { bytes: PDF, type: "application/pdf", size: PDF.length }]]);
  const email = {
    from: [{ email: "me@mail.example.net" }], to: [{ email: "you@example.com" }],
    subject: "Files", textBody: "Here.", messageId: "<m@mail.example.net>", sentAt: 0,
    attachments: [{ blobId: "B1", name: "naïve.pdf", type: "application/pdf", size: PDF.length }],
  };
  const raw = buildMime(email, { getBlob: (id) => blobs.get(id) ?? null });
  assert.match(raw, /Content-Type: multipart\/mixed; boundary=/);
  const back = parseMime(raw);
  assert.equal(back.attachments[0].name, "naïve.pdf");
  assert.deepEqual(Buffer.from(back.attachments[0].bytes), PDF);
  assert.equal(back.textBody.trim(), "Here.");
  assert.throws(() => buildMime({ ...email, attachments: [{ blobId: "Bnope", name: "x", type: "text/plain" }] }, { getBlob: () => null }), /not available/);
});

async function startApp(pushPollMs = 50) {
  const store = createMemoryStore();
  const a = store.createAccount({ email: "a@mail.example.net", oidcSubject: "a" });
  const b = store.createAccount({ email: "b@mail.example.net", oidcSubject: "b" });
  const drafts = store.createMailbox(a.id, { name: "Drafts", role: "drafts" });
  const tokens = { ta: a.id, tb: b.id };
  const app = createJmapApp({ store, resolveToken: (t) => tokens[t] ?? null, pushPollMs });
  const server = createServer((req, res) => { app(req, res); });
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  const base = `http://127.0.0.1:${server.address().port}`;
  const api = async (token, methodCalls) => (await (await fetch(`${base}/jmap/api`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
    body: JSON.stringify({ using: ["urn:ietf:params:jmap:core", "urn:ietf:params:jmap:mail"], methodCalls }),
  })).json()).methodResponses;
  return { store, base, api, a, b, drafts, close: () => new Promise((r) => { server.closeAllConnections?.(); server.close(r); }) };
}

test("upload, attach to a draft, and download it back with a UTF-8 name", async () => {
  const app = await startApp();
  try {
    const up = await fetch(`${app.base}/jmap/upload/${app.a.id}`, {
      method: "POST", headers: { Authorization: "Bearer ta", "Content-Type": "application/pdf" }, body: PDF,
    });
    assert.equal(up.status, 201);
    const blob = await up.json();
    assert.equal(blob.accountId, app.a.id);
    assert.equal(blob.size, PDF.length);
    assert.equal(blob.type, "application/pdf");

    const [[, set]] = await app.api("ta", [["Email/set", { accountId: app.a.id, create: { d: {
      mailboxIds: { [app.drafts.id]: true }, keywords: { $draft: true },
      from: [{ email: "a@mail.example.net" }], to: [{ email: "you@example.com" }], subject: "With file",
      textBody: [{ partId: "t", type: "text/plain" }], bodyValues: { t: { value: "hi" } },
      attachments: [{ blobId: blob.blobId, name: "résumé.pdf", type: "application/pdf" }],
    } } }, "s"]]);
    const id = set.created.d.id;
    const [[, got]] = await app.api("ta", [["Email/get", { accountId: app.a.id, ids: [id], properties: ["attachments", "hasAttachment"] }, "g"]]);
    assert.equal(got.list[0].hasAttachment, true);
    assert.equal(got.list[0].attachments[0].blobId, blob.blobId);

    const dl = await fetch(`${app.base}/jmap/download/${app.a.id}/${blob.blobId}/${encodeURIComponent("résumé.pdf")}`, { headers: { Authorization: "Bearer ta" } });
    assert.equal(dl.status, 200);
    assert.deepEqual(Buffer.from(await dl.arrayBuffer()), PDF);
    const cd = dl.headers.get("content-disposition");
    assert.match(cd, /^attachment; filename="r_sum_\.pdf"; filename\*=UTF-8''r%C3%A9sum%C3%A9\.pdf$/);

    const other = await fetch(`${app.base}/jmap/download/${app.b.id}/${blob.blobId}/x`, { headers: { Authorization: "Bearer tb" } });
    assert.equal(other.status, 404, "another account cannot download it");
  } finally {
    await app.close();
  }
});

test("upload rejects a foreign account and an oversized body", async () => {
  const app = await startApp();
  try {
    const foreign = await fetch(`${app.base}/jmap/upload/${app.a.id}`, { method: "POST", headers: { Authorization: "Bearer tb" }, body: "x" });
    assert.equal(foreign.status, 404);
    const unauth = await fetch(`${app.base}/jmap/upload/${app.a.id}`, { method: "POST", body: "x" });
    assert.equal(unauth.status, 401);
    const { MAX_BODY_BYTES } = await import("./session.mjs");
    const big = await fetch(`${app.base}/jmap/upload/${app.a.id}`, { method: "POST", headers: { Authorization: "Bearer ta" }, body: Buffer.alloc(MAX_BODY_BYTES + 1) });
    assert.equal(big.status, 413);
  } finally {
    await app.close();
  }
});

test("Email/set refuses an unknown blobId with invalidProperties", async () => {
  const app = await startApp();
  try {
    const [[, set]] = await app.api("ta", [["Email/set", { accountId: app.a.id, create: { d: {
      mailboxIds: { [app.drafts.id]: true }, subject: "x",
      attachments: [{ blobId: "B000000000000000000000000", name: "x.pdf" }],
    } } }, "s"]]);
    assert.equal(set.notCreated.d.type, "invalidProperties");
    assert.deepEqual(set.notCreated.d.properties, ["attachments"]);
  } finally {
    await app.close();
  }
});

test("a sent draft carries its attachment over SMTP", async () => {
  const sink = await startCaptureSmtp();
  try {
    const store = createMemoryStore();
    const acct = store.createAccount({ email: "me@mail.example.net", oidcSubject: "s" });
    const drafts = store.createMailbox(acct.id, { name: "Drafts", role: "drafts" });
    const identity = store.addIdentity(acct.id, { email: "me@mail.example.net", name: "Me" });
    const handlers = createHandlers(store, { transport: createSmtpTransport({ host: sink.host, port: sink.port }) });
    const call = (mc) => dispatch({ using: [], methodCalls: mc }, handlers, { accountId: acct.id });
    const blob = store.putBlob(acct.id, { bytes: PDF, type: "application/pdf" });
    const draft = (await call([["Email/set", { create: { c: {
      mailboxIds: { [drafts.id]: true }, keywords: { $draft: true },
      from: [{ email: "me@mail.example.net" }], to: [{ email: "you@example.com" }], subject: "Report",
      textBody: [{ partId: "t", type: "text/plain" }], bodyValues: { t: { value: "attached" } },
      attachments: [{ blobId: blob.blobId, name: "report.pdf" }],
    } } }, "c"]])).methodResponses[0][1];
    const sub = (await call([["EmailSubmission/set", { create: { s: {
      identityId: identity.id, emailId: draft.created.c.id,
      envelope: { mailFrom: { email: "me@mail.example.net" }, rcptTo: [{ email: "you@example.com" }] },
    } } }, "s"]])).methodResponses[0][1];
    assert.ok(sub.created?.s, JSON.stringify(sub.notCreated));
    const sent = parseMime(sink.messages[0].data);
    assert.equal(sent.attachments[0].name, "report.pdf");
    assert.deepEqual(Buffer.from(sent.attachments[0].bytes), PDF);
  } finally {
    await sink.close();
  }
});

test("the event source sends a StateChange when mail changes", async () => {
  const app = await startApp(30);
  try {
    const res = await fetch(`${app.base}/jmap/eventsource?types=*&closeafter=state&ping=0`, { headers: { Authorization: "Bearer ta" } });
    assert.equal(res.status, 200);
    assert.match(res.headers.get("content-type"), /text\/event-stream/);
    setTimeout(() => app.store.createEmail(app.a.id, { mailboxIds: [app.drafts.id], subject: "new", textBody: "x", receivedAt: 1 }), 100);
    const text = await res.text(); // closeafter=state ends the stream
    const data = JSON.parse(text.split("\n").find((l) => l.startsWith("data: ")).slice(6));
    assert.equal(data["@type"], "StateChange");
    assert.ok(data.changed[app.a.id].Email, "Email state moved");
  } finally {
    await app.close();
  }
});

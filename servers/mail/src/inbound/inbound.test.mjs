import assert from "node:assert/strict";
import { test } from "node:test";
import { createMemoryStore } from "../store/memoryStore.mjs";
import { createInboundDelivery } from "./deliver.mjs";
import { createInboundSmtpServer } from "./smtpServer.mjs";
import { createSmtpTransport } from "../transport/smtp.mjs";
import { buildMime } from "../mime/build.mjs";

function seedAlice() {
  const store = createMemoryStore();
  const a = store.createAccount({ email: "alice@mail.example.net", oidcSubject: "alice" });
  const inbox = store.createMailbox(a.id, { name: "Inbox", role: "inbox" });
  return { store, accountId: a.id, inboxId: inbox.id };
}

const noDnsResolver = {
  async resolveTxt() {
    throw Object.assign(new Error("not found"), { code: "ENODATA" });
  },
};

test("deliver() files a parsed inbound message into the recipient's Inbox", () => {
  const { store, accountId, inboxId } = seedAlice();
  const delivery = createInboundDelivery(store, { now: () => 1_700_000_000_000 });
  const raw = buildMime({
    from: [{ name: "Bob", email: "bob@external.com" }],
    to: [{ name: "Alice", email: "alice@mail.example.net" }],
    subject: "Inbound hello",
    textBody: "This arrived over SMTP.",
    messageId: "<in1@external.com>",
    sentAt: Date.parse("2026-07-06T08:00:00Z"),
  });
  const results = delivery.deliver({ mailFrom: "bob@external.com", rcptTo: ["alice@mail.example.net"], raw });
  assert.equal(results[0].stored, true);

  const ids = store.queryEmailIds(accountId, { filter: { inMailbox: inboxId } }).ids;
  assert.equal(ids.length, 1);
  const e = store.getEmails(accountId, ids)[0];
  assert.equal(e.subject, "Inbound hello");
  assert.equal(e.from[0].email, "bob@external.com");
  assert.equal(e.textBody, "This arrived over SMTP.");
  assert.ok(!e.keywords.includes("$seen")); // unread on arrival
});

test("canAccept gates unknown recipients", () => {
  const { store } = seedAlice();
  const delivery = createInboundDelivery(store, { resolver: noDnsResolver });
  assert.equal(delivery.canAccept("alice@mail.example.net"), true);
  assert.equal(delivery.canAccept("nobody@mail.example.net"), false);
});

test("end-to-end: our SMTP transport -> our inbound server -> stored in Inbox", async () => {
  const { store, accountId, inboxId } = seedAlice();
  const delivery = createInboundDelivery(store, { resolver: noDnsResolver });
  const server = createInboundSmtpServer(delivery);
  const { port } = await server.listen(0, "127.0.0.1");
  try {
    const transport = createSmtpTransport({ host: "127.0.0.1", port });
    const raw = buildMime({
      from: [{ email: "sender@external.com" }],
      to: [{ email: "alice@mail.example.net" }],
      subject: "Loopback delivery",
      textBody: "Sent by our transport, received by our server.",
      htmlBody: "<p>Sent by our transport, received by our server.</p>",
      messageId: "<loop@external.com>",
      sentAt: 0,
    });
    const res = await transport.send({ mailFrom: "sender@external.com", rcptTo: [{ email: "alice@mail.example.net" }], raw });
    assert.equal(res.code, 250);

    const ids = store.queryEmailIds(accountId, { filter: { inMailbox: inboxId } }).ids;
    assert.equal(ids.length, 1);
    const e = store.getEmails(accountId, ids)[0];
    assert.equal(e.subject, "Loopback delivery");
    assert.equal(e.htmlBody, "<p>Sent by our transport, received by our server.</p>");
  } finally {
    await server.close();
  }
});

test("inbound server rejects an unknown recipient at RCPT (550)", async () => {
  const { store } = seedAlice();
  const server = createInboundSmtpServer(createInboundDelivery(store, { resolver: noDnsResolver }));
  const { port } = await server.listen(0, "127.0.0.1");
  try {
    const transport = createSmtpTransport({ host: "127.0.0.1", port });
    await assert.rejects(
      () => transport.send({ mailFrom: "x@y.com", rcptTo: [{ email: "ghost@mail.example.net" }], raw: "Subject: x\r\n\r\nhi" }),
      /550|expected 250/,
    );
  } finally {
    await server.close();
  }
});

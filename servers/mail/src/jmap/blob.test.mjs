import assert from "node:assert/strict";
import { test } from "node:test";
import { createMemoryStore } from "../store/memoryStore.mjs";
import { parseBlobId, resolveBlob } from "./blob.mjs";

function seed() {
  const store = createMemoryStore();
  const account = store.createAccount({ email: "alice@example.com", oidcSubject: "alice" });
  const inbox = store.createMailbox(account.id, { name: "Inbox", role: "inbox" });
  const email = store.createEmail(account.id, {
    mailboxIds: [inbox.id],
    from: [{ email: "sender@remote.test", name: "Sender" }],
    to: [{ email: "alice@example.com" }],
    subject: "Hello",
    textBody: "plain body",
    htmlBody: "<p>html body</p>",
    messageId: "<m1@remote.test>",
    receivedAt: 1_700_000_000_000,
    sentAt: 1_700_000_000_000,
  });
  return { store, account, email };
}

test("parseBlobId splits emailId (which contains a hyphen) from a known suffix", () => {
  assert.deepEqual(parseBlobId("em-1-text"), { emailId: "em-1", suffix: "text", explicit: false });
  assert.deepEqual(parseBlobId("em-42-raw"), { emailId: "em-42", suffix: "raw", explicit: false });
  assert.deepEqual(parseBlobId("em-9-html"), { emailId: "em-9", suffix: "html", explicit: false });
});

test("parseBlobId treats an unknown-suffix blobId as an explicit raw request", () => {
  assert.deepEqual(parseBlobId("blob-abc123"), { emailId: "blob-abc123", suffix: "raw", explicit: true });
  assert.equal(parseBlobId("noseparator"), null);
});

test("resolveBlob serves the text, html, and raw parts of a stored email", () => {
  const { store, account, email } = seed();
  const text = resolveBlob(store, account.id, `${email.id}-text`);
  assert.equal(text.type, "text/plain; charset=utf-8");
  assert.equal(text.bytes.toString("utf8"), "plain body");

  const html = resolveBlob(store, account.id, `${email.id}-html`);
  assert.equal(html.type, "text/html; charset=utf-8");
  assert.equal(html.bytes.toString("utf8"), "<p>html body</p>");

  const raw = resolveBlob(store, account.id, `${email.id}-raw`);
  assert.equal(raw.type, "message/rfc822");
  const wire = raw.bytes.toString("utf8");
  assert.match(wire, /^From: Sender <sender@remote\.test>/m);
  assert.match(wire, /^Subject: Hello/m);
  assert.match(wire, /^Message-ID: <m1@remote\.test>/m);
});

test("resolveBlob returns null for a missing part or a foreign-account email", () => {
  const { store, account, email } = seed();
  // A text-only email has no html part.
  const textOnly = store.createEmail(account.id, {
    mailboxIds: [store.mailboxByRole(account.id, "inbox").id],
    subject: "Text only",
    textBody: "just text",
    receivedAt: 2,
  });
  assert.equal(resolveBlob(store, account.id, `${textOnly.id}-html`), null);

  // Another account cannot resolve the first account's blob (store is scoped).
  const other = store.createAccount({ email: "mallory@example.com", oidcSubject: "mallory" });
  assert.equal(resolveBlob(store, other.id, `${email.id}-text`), null);
  assert.equal(resolveBlob(store, other.id, `${email.id}-raw`), null);
});

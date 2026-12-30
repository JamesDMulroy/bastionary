import assert from "node:assert/strict";
import { generateKeyPairSync } from "node:crypto";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { createInboundDelivery } from "../inbound/deliver.mjs";
import { createHandlers } from "../jmap/handlers.mjs";
import { buildMime } from "../mime/build.mjs";
import { createMemoryStore } from "../store/memoryStore.mjs";
import { createSqliteStore } from "../store/sqliteStore.mjs";
import { createDkimSigner } from "./dkim.mjs";

const { privateKey, publicKey } = generateKeyPairSync("rsa", { modulusLength: 2048 });
const dnsPublicKey = publicKey.export({ format: "der", type: "spki" }).toString("base64");

function fakeResolver(txt) {
  const calls = [];
  return {
    calls,
    async resolveTxt(name) {
      calls.push(name);
      const answer = txt[name];
      if (answer == null) throw Object.assign(new Error("not found"), { code: "ENODATA" });
      return answer.map((record) => [record]);
    },
  };
}

function seedRecipient() {
  const store = createMemoryStore();
  const account = store.createAccount({ email: "recipient@receiver.example", oidcSubject: "recipient" });
  store.createMailbox(account.id, { name: "Inbox", role: "inbox" });
  return { store, accountId: account.id };
}

function rawMessage(fromDomain) {
  return buildMime({
    from: [{ email: `sender@${fromDomain}` }],
    to: [{ email: "recipient@receiver.example" }],
    subject: "Inbound authentication",
    textBody: "Authentication is evaluated before storage.",
    messageId: `<authentication@${fromDomain}>`,
    sentAt: Date.parse("2026-07-13T12:00:00Z"),
  });
}

test("inbound delivery records aligned SPF, DKIM, and DMARC pass and exposes only its trusted header", async () => {
  const { store, accountId } = seedRecipient();
  const signer = createDkimSigner({ domain: "author.example", selector: "mail", privateKey });
  const forged = "Authentication-Results: forged.example; spf=pass; dkim=pass; dmarc=pass\r\n";
  const raw = signer.sign(`${forged}${rawMessage("author.example")}`);
  const resolver = fakeResolver({
    "author.example": ["v=spf1 ip4:192.0.2.10 -all"],
    "mail._domainkey.author.example": [`v=DKIM1; k=rsa; p=${dnsPublicKey}`],
    "_dmarc.author.example": ["v=DMARC1; p=reject; aspf=s; adkim=s"],
  });
  const delivery = createInboundDelivery(store, { resolver, authservId: "mx.receiver.example" });

  const delivered = await delivery.deliver({
    mailFrom: "bounce@author.example",
    rcptTo: ["recipient@receiver.example"],
    raw,
    remoteAddress: "192.0.2.10",
    helo: "mx.author.example",
  });

  const email = store.getEmails(accountId, [delivered[0].emailId])[0];
  assert.equal(email.authentication.spf.result, "pass");
  assert.equal(email.authentication.dkim.result, "pass");
  assert.equal(email.authentication.dmarc.result, "pass");
  assert.equal(email.authentication.dmarc.disposition, "none");
  assert.equal(email.authenticationResults.length, 1, "sender-supplied Authentication-Results is never trusted or projected");
  assert.match(email.authenticationResults[0], /^mx\.receiver\.example; spf=pass .*; dkim=pass .*; dmarc=pass /);

  const jmap = createHandlers(store)["Email/get"]({
    accountId,
    ids: [email.id],
    properties: ["header:Authentication-Results:asText:all"],
  }, { accountId });
  assert.deepEqual(jmap.list[0]["header:Authentication-Results:asText:all"], email.authenticationResults);
});

test("DMARC reject policy is recorded but inbound delivery does not hard-reject misaligned mail", async () => {
  const { store, accountId } = seedRecipient();
  const signer = createDkimSigner({ domain: "signer.other.example", selector: "mail", privateKey });
  const raw = signer.sign(rawMessage("author.example"));
  const resolver = fakeResolver({
    "envelope.other.example": ["v=spf1 ip4:192.0.2.10 -all"],
    "mail._domainkey.signer.other.example": [`v=DKIM1; k=rsa; p=${dnsPublicKey}`],
    "_dmarc.author.example": ["v=DMARC1; p=reject; aspf=s; adkim=s"],
  });
  const delivery = createInboundDelivery(store, { resolver, authservId: "mx.receiver.example" });

  const delivered = await delivery.deliver({
    mailFrom: "bounce@envelope.other.example",
    rcptTo: ["recipient@receiver.example"],
    raw,
    remoteAddress: "192.0.2.10",
    helo: "mx.other.example",
  });

  assert.equal(delivered[0].stored, true);
  const email = store.getEmails(accountId, [delivered[0].emailId])[0];
  assert.equal(email.authentication.spf.result, "pass");
  assert.equal(email.authentication.dkim.result, "pass");
  assert.equal(email.authentication.dmarc.result, "fail");
  assert.equal(email.authentication.dmarc.spfAligned, false);
  assert.equal(email.authentication.dmarc.dkimAligned, false);
  assert.equal(email.authentication.dmarc.disposition, "reject");
  assert.match(email.authenticationResults[0], /dmarc=fail .*policy\.dmarc=reject/);
});

test("inbound authentication metadata survives a durable SQLite close and reopen", async () => {
  const directory = mkdtempSync(join(tmpdir(), "mail-authentication-"));
  const dbPath = join(directory, "mail.db");
  let store = createSqliteStore(dbPath);
  try {
    const account = store.createAccount({ email: "recipient@receiver.example", oidcSubject: "recipient" });
    store.createMailbox(account.id, { name: "Inbox", role: "inbox" });
    const resolver = fakeResolver({
      "author.example": ["v=spf1 ip4:192.0.2.10 -all"],
      "_dmarc.author.example": ["v=DMARC1; p=reject; aspf=s"],
    });
    const delivered = await createInboundDelivery(store, { resolver, authservId: "mx.receiver.example" }).deliver({
      mailFrom: "bounce@author.example",
      rcptTo: ["recipient@receiver.example"],
      raw: rawMessage("author.example"),
      remoteAddress: "192.0.2.10",
      helo: "mx.author.example",
    });
    const emailId = delivered[0].emailId;
    store.close();

    store = createSqliteStore(dbPath);
    const email = store.getEmails(account.id, [emailId])[0];
    assert.equal(email.authentication.spf.result, "pass");
    assert.equal(email.authentication.dmarc.result, "pass");
    assert.match(email.authenticationResults[0], /^mx\.receiver\.example; spf=pass/);
  } finally {
    try { store.close(); } catch {}
    rmSync(directory, { recursive: true, force: true });
  }
});

import assert from "node:assert/strict";
import { generateKeyPairSync } from "node:crypto";
import { test } from "node:test";
import { buildMime } from "../mime/build.mjs";
import { createDkimSigner, createDkimSignerFromEnv, verifyDkim } from "./dkim.mjs";

const { privateKey, publicKey } = generateKeyPairSync("rsa", { modulusLength: 2048 });
const publicKeyDns = publicKey.export({ format: "der", type: "spki" }).toString("base64");

function resolverForDkim() {
  return {
    async resolveTxt(name) {
      assert.equal(name, "mail._domainkey.sender.example");
      return [[`v=DKIM1; k=rsa; p=${publicKeyDns}`]];
    },
  };
}

function message() {
  return buildMime({
    from: [{ name: "Sender", email: "sender@sender.example" }],
    to: [{ email: "recipient@receiver.example" }],
    subject: "Signed message",
    textBody: "A signed body.\r\n\r\n",
    messageId: "<signed@sender.example>",
    sentAt: Date.parse("2026-07-13T12:00:00Z"),
  });
}

test("DKIM relaxed/simple RSA-SHA256 signature verifies with the test public key", async () => {
  const signer = createDkimSigner({
    domain: "sender.example",
    selector: "mail",
    privateKey,
    now: () => Date.parse("2026-07-13T12:00:00Z"),
  });
  const signed = signer.sign(message());

  assert.match(signed, /^DKIM-Signature: v=1;/);
  assert.match(signed, /\r\n\tc=relaxed\/simple;/);
  assert.match(signed, /\r\n\th=from:from:sender:reply-to:to:to:cc:subject:subject:/);
  const result = await verifyDkim({ raw: signed, resolver: resolverForDkim() });
  assert.equal(result.result, "pass");
  assert.equal(result.signatures[0].domain, "sender.example");
  assert.equal(result.signatures[0].selector, "mail");
});

test("DKIM verification rejects a body changed after signing", async () => {
  const signer = createDkimSigner({ domain: "sender.example", selector: "mail", privateKey });
  const signed = signer.sign(message());
  const separator = signed.indexOf("\r\n\r\n") + 4;
  const tampered = `${signed.slice(0, separator)}${signed[separator] === "Q" ? "R" : "Q"}${signed.slice(separator + 1)}`;

  const result = await verifyDkim({ raw: tampered, resolver: resolverForDkim() });
  assert.equal(result.result, "fail");
  assert.equal(result.signatures[0].reason, "body hash mismatch");
});

test("unconfigured DKIM is an explicit logged no-op; partial config fails closed", () => {
  const warnings = [];
  const signer = createDkimSignerFromEnv({ env: {}, logger: { warn: (message) => warnings.push(message) } });
  assert.equal(signer, null);
  assert.deepEqual(warnings, ["[mail-server] DKIM is unconfigured; outbound messages will be unsigned"]);

  assert.throws(
    () => createDkimSignerFromEnv({ env: { MAILSERVER_DKIM_DOMAIN: "sender.example" }, logger: null }),
    /requires domain, selector, and private-key path/,
  );
});

test("DKIM signer loads the configured private-key path from the environment", async () => {
  const pem = privateKey.export({ format: "pem", type: "pkcs8" });
  const signer = createDkimSignerFromEnv({
    env: {
      MAILSERVER_DKIM_DOMAIN: "sender.example",
      MAILSERVER_DKIM_SELECTOR: "mail",
      MAILSERVER_DKIM_PRIVATE_KEY: "/run/secrets/dkim.pem",
    },
    readFile(path) {
      assert.equal(path, "/run/secrets/dkim.pem");
      return pem;
    },
    logger: null,
    now: () => Date.parse("2026-07-13T12:00:00Z"),
  });

  const result = await verifyDkim({ raw: signer.sign(message()), resolver: resolverForDkim() });
  assert.equal(result.result, "pass");
});

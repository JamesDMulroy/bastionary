import assert from "node:assert/strict";
import { generateKeyPairSync } from "node:crypto";
import { test } from "node:test";
import { buildMime } from "../mime/build.mjs";
import { createDkimSigner, verifyDkim } from "./dkim.mjs";

const { privateKey, publicKey } = generateKeyPairSync("rsa", { modulusLength: 2048 });
const publicKeyDns = publicKey.export({ format: "der", type: "spki" }).toString("base64");
const resolver = { async resolveTxt() { return [[`v=DKIM1; k=rsa; p=${publicKeyDns}`]]; } };

function signed() {
  const raw = buildMime({
    from: [{ email: "sender@sender.example" }], to: [{ email: "r@receiver.example" }],
    subject: "Signed", textBody: "A signed body that is long enough.\r\n", messageId: "<p@sender.example>",
    sentAt: Date.parse("2026-07-13T12:00:00Z"),
  });
  return createDkimSigner({ domain: "sender.example", selector: "mail", privateKey }).sign(raw);
}

test("the untouched signature still passes", async () => {
  assert.equal((await verifyDkim({ raw: signed(), resolver })).result, "pass");
});

test("an rsa-sha1 signature is not accepted", async () => {
  const raw = signed().replace("a=rsa-sha256", "a=rsa-sha1");
  assert.notEqual(raw, signed());
  const result = await verifyDkim({ raw, resolver });
  assert.equal(result.result, "policy");
});

test("a body length tag shorter than the body is not accepted", async () => {
  const raw = signed().replace(/(DKIM-Signature:\s*v=1;)/i, "$1 l=4;");
  assert.match(raw, /l=4;/);
  const result = await verifyDkim({ raw, resolver });
  assert.equal(result.result, "policy");
});

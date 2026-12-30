import assert from "node:assert/strict";
import { generateKeyPairSync } from "node:crypto";
import { test } from "node:test";
import { createSmtpTransport, dotStuff } from "./smtp.mjs";
import { startCaptureSmtp } from "../dev/captureSmtp.mjs";
import { buildMime } from "../mime/build.mjs";
import { createDkimSigner } from "../deliverability/dkim.mjs";

const { privateKey: dkimPrivateKey } = generateKeyPairSync("rsa", { modulusLength: 2048 });

test("dotStuff escapes leading dots and terminates with CRLF.CRLF", () => {
  const out = dotStuff("line1\r\n.hidden\r\nlast");
  assert.ok(out.includes("\r\n..hidden\r\n"), "leading dot doubled");
  assert.ok(out.endsWith("\r\n.\r\n"), "terminated");
});

test("transport delivers a MIME message to a capture SMTP server end-to-end", async () => {
  const sink = await startCaptureSmtp();
  try {
    const transport = createSmtpTransport({ host: sink.host, port: sink.port });
    const raw = buildMime({
      from: [{ name: "Me", email: "me@mail.example.net" }],
      to: [{ email: "you@example.com" }],
      cc: [{ email: "cc@example.com" }],
      subject: "Send test",
      textBody: "Body over the wire.",
      messageId: "<send-test@mail.example.net>",
      sentAt: 0,
    });
    const result = await transport.send({
      mailFrom: "me@mail.example.net",
      rcptTo: [{ email: "you@example.com" }, { email: "cc@example.com" }],
      raw,
    });
    assert.equal(result.code, 250);
    assert.equal(sink.messages.length, 1);
    const msg = sink.messages[0];
    assert.equal(msg.mailFrom, "me@mail.example.net");
    assert.deepEqual(msg.rcptTo.sort(), ["cc@example.com", "you@example.com"]);
    assert.match(msg.data, /\r\nSubject: Send test\r\n/);
    assert.match(msg.data, /\r\nMessage-ID: <send-test@mail\.example\.net>\r\n/);
    // Body survived dot-stuffing round-trip (base64 of "Body over the wire.").
    const body = msg.data.split("\r\n\r\n").slice(1).join("\r\n\r\n").replace(/\r\n/g, "");
    assert.equal(Buffer.from(body, "base64").toString("utf8"), "Body over the wire.");
  } finally {
    await sink.close();
  }
});

test("transport rejects when there are no recipients", async () => {
  const transport = createSmtpTransport({ host: "127.0.0.1", port: 1 });
  await assert.rejects(() => transport.send({ mailFrom: "me@x", rcptTo: [], raw: "x" }), /no recipients/);
});

test("transport rejects a recipient carrying CRLF (SMTP command injection) before connecting", async () => {
  const sink = await startCaptureSmtp();
  try {
    const transport = createSmtpTransport({ host: sink.host, port: sink.port });
    const injected = "victim@example.com\r\nRCPT TO:<bcc@evil.tld>\r\nDATA\r\n";
    await assert.rejects(
      () => transport.send({ mailFrom: "me@mail.example.net", rcptTo: [{ email: injected }], raw: "x" }),
      /illegal RCPT TO address/,
    );
    // MAIL FROM injection is likewise rejected.
    await assert.rejects(
      () => transport.send({ mailFrom: "me@x\r\nMAIL FROM:<spoof@evil.tld>", rcptTo: [{ email: "you@example.com" }], raw: "x" }),
      /illegal MAIL FROM address/,
    );
    assert.equal(sink.messages.length, 0, "no message should have been sent");
  } finally {
    await sink.close();
  }
});

test("transport inserts DKIM-Signature before sending DATA", async () => {
  const sink = await startCaptureSmtp();
  try {
    const dkimSigner = createDkimSigner({
      domain: "sender.example",
      selector: "mail",
      privateKey: dkimPrivateKey,
      now: () => Date.parse("2026-07-13T12:00:00Z"),
    });
    const transport = createSmtpTransport({ host: sink.host, port: sink.port, dkimSigner });
    const raw = buildMime({
      from: [{ email: "sender@sender.example" }],
      to: [{ email: "recipient@receiver.example" }],
      subject: "Transport signing",
      textBody: "Signed at the SMTP boundary.",
      messageId: "<transport-signing@sender.example>",
      sentAt: Date.parse("2026-07-13T12:00:00Z"),
    });

    await transport.send({ mailFrom: "sender@sender.example", rcptTo: ["recipient@receiver.example"], raw });
    assert.match(sink.messages[0].data, /^DKIM-Signature: v=1;/);
    assert.match(sink.messages[0].data, /\r\nFrom: sender@sender\.example\r\n/);
  } finally {
    await sink.close();
  }
});

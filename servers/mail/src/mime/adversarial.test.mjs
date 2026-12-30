import assert from "node:assert/strict";
import { test } from "node:test";
import { buildMime } from "./build.mjs";
import { MimeParseError, parseMime } from "./parse.mjs";

const CRLF = "\r\n";

test("MIME parser bounds header bytes, line length, count, and nesting", () => {
  assert.throws(
    () => parseMime(`Subject: ${"x".repeat(40)}${CRLF}${CRLF}body`, { maxHeaderLineBytes: 32 }),
    (error) => error instanceof MimeParseError && error.smtpCode === 550,
  );
  assert.throws(
    () => parseMime(`X-A: 1${CRLF}X-B: 2${CRLF}${CRLF}body`, { maxHeaders: 1 }),
    /Too many header fields/,
  );
  assert.throws(
    () => parseMime(`X-A: 12345${CRLF}${CRLF}body`, { maxHeaderBytes: 4 }),
    /Header block too large/,
  );

  let entity = `Content-Type: text/plain${CRLF}${CRLF}bottom`;
  for (let depth = 0; depth < 4; depth++) {
    const boundary = `b${depth}`;
    entity = `Content-Type: multipart/mixed; boundary=${boundary}${CRLF}${CRLF}--${boundary}${CRLF}${entity}${CRLF}--${boundary}--`;
  }
  assert.throws(() => parseMime(entity, { maxDepth: 2 }), /MIME nesting too deep/);
});

test("encoded header CRLF and JMAP-authored header injection are neutralized", () => {
  const encoded = Buffer.from("safe\r\nBcc: injected@example", "utf8").toString("base64");
  const parsed = parseMime(`Subject: =?UTF-8?B?${encoded}?=${CRLF}${CRLF}body`);
  assert.equal(parsed.subject, "safe Bcc: injected@example");

  const raw = buildMime({
    from: [{ name: "Sender\r\nX-Name: injected", email: "sender@example\r\nBcc: injected@example" }],
    to: [{ email: "local@example" }],
    subject: "safe\r\nBcc: injected@example",
    messageId: "<id@example>\r\nX-Injected: yes",
    textBody: "body",
    sentAt: 0,
  });
  assert.doesNotMatch(raw, /\r\n(?:Bcc|X-Name|X-Injected):/i);
  assert.equal((raw.match(/^Subject:/gm) ?? []).length, 1);
});

test("multipart boundaries match whole lines and text attachments are not display bodies", () => {
  const raw = [
    'Content-Type: multipart/mixed; boundary="mix;safe"',
    "",
    "--mix;safe",
    "Content-Type: text/plain; charset=utf-8",
    "",
    "visible prefix--mix;safe remains visible",
    "--mix;safe",
    "Content-Type: text/plain; name=payload.txt",
    'Content-Disposition: attachment; filename="payload.txt"',
    "",
    "attachment must not replace the body",
    "--mix;safe--",
  ].join(CRLF);
  const parsed = parseMime(raw);
  assert.equal(parsed.textBody, "visible prefix--mix;safe remains visible");
  assert.equal(parsed.hasAttachment, true);
});

test("malformed multipart and transfer encoding remain bounded and non-crashing", () => {
  const missingClose = [
    "Content-Type: multipart/mixed; boundary=broken",
    "",
    "--broken",
    "Content-Type: text/plain",
    "",
    "not trusted without a closing delimiter",
  ].join(CRLF);
  const multipart = parseMime(missingClose);
  assert.equal(multipart.textBody, null);

  const malformedBase64 = parseMime([
    "Content-Type: text/plain",
    "Content-Transfer-Encoding: base64",
    "",
    "%%%not-base64%%%",
  ].join(CRLF));
  assert.equal(malformedBase64.textBody, "");
});

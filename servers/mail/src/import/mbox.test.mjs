import assert from "node:assert/strict";
import { test } from "node:test";
import { splitMbox } from "./mbox.mjs";

const CRLF = "\r\n";

// The blank line that separates mbox messages is not part of the message, so ignore trailing line breaks.
const trimEol = (s) => s.replace(/(\r\n|\n)+$/, "");
const hasBareLf = (s) => /(^|[^\r])\n/.test(s);

test("splits two messages and drops the From line", () => {
  const mbox = [
    "From alice@example.com Mon Jul  6 09:00:00 2026",
    "From: Alice <alice@example.com>",
    "Subject: One",
    "",
    "First body",
    "",
    "From bob@example.com Tue Jul  7 10:00:00 2026",
    "From: Bob <bob@example.com>",
    "Subject: Two",
    "",
    "Second body",
    "",
  ].join("\n");
  const out = splitMbox(mbox);
  assert.equal(out.length, 2);
  assert.equal(
    trimEol(out[0]),
    ["From: Alice <alice@example.com>", "Subject: One", "", "First body"].join(CRLF),
  );
  assert.equal(
    trimEol(out[1]),
    ["From: Bob <bob@example.com>", "Subject: Two", "", "Second body"].join(CRLF),
  );
  for (const m of out) {
    assert.ok(!m.startsWith("From "));
    assert.ok(!hasBareLf(m));
  }
});

test("un-escapes mboxrd >From lines in the body by one level", () => {
  const mbox = [
    "From alice@example.com Mon Jul  6 09:00:00 2026",
    "Subject: Escaped",
    "",
    "plain line",
    ">From escaped once",
    ">>From escaped twice",
    ">>>From escaped three times",
    "not >From at line start",
    "",
  ].join("\n");
  const out = splitMbox(mbox);
  assert.equal(out.length, 1);
  assert.equal(
    trimEol(out[0]),
    [
      "Subject: Escaped",
      "",
      "plain line",
      "From escaped once",
      ">From escaped twice",
      ">>From escaped three times",
      "not >From at line start",
    ].join(CRLF),
  );
});

test("empty input returns an empty array", () => {
  assert.deepEqual(splitMbox(""), []);
});

test("text before the first From line is ignored", () => {
  const mbox = [
    "this preamble is not part of any message",
    "Subject: Not a message",
    "",
    "From alice@example.com Mon Jul  6 09:00:00 2026",
    "Subject: Real",
    "",
    "Real body",
    "",
  ].join("\n");
  const out = splitMbox(mbox);
  assert.equal(out.length, 1);
  assert.equal(trimEol(out[0]), ["Subject: Real", "", "Real body"].join(CRLF));
  assert.ok(!out[0].includes("preamble"));
});

test("CRLF input stays CRLF without doubling", () => {
  const mbox = [
    "From alice@example.com Mon Jul  6 09:00:00 2026",
    "Subject: One",
    "",
    "Line A",
    ">From escaped",
    "",
    "From bob@example.com Tue Jul  7 10:00:00 2026",
    "Subject: Two",
    "",
    "Line B",
    "",
  ].join(CRLF);
  const out = splitMbox(mbox);
  assert.equal(out.length, 2);
  assert.equal(
    trimEol(out[0]),
    ["Subject: One", "", "Line A", "From escaped"].join(CRLF),
  );
  assert.equal(trimEol(out[1]), ["Subject: Two", "", "Line B"].join(CRLF));
  for (const m of out) {
    assert.ok(!hasBareLf(m));
    assert.ok(!m.includes("\r\r"));
    assert.equal(trimEol(m).split(CRLF + CRLF).length, 2);
  }
});

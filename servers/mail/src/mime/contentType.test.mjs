import test from "node:test";
import assert from "node:assert/strict";
import { parseContentType, isMultipart, boundaryOf } from "./contentType.mjs";

test("parses type, subtype and a quoted charset", () => {
  const ct = parseContentType('text/HTML; charset="UTF-8"');
  assert.equal(ct.type, "text");
  assert.equal(ct.subtype, "html");
  assert.deepEqual(ct.params, { charset: "UTF-8" });
});

test("quoted boundary keeps inner whitespace", () => {
  const ct = parseContentType('multipart/mixed; boundary="a b"');
  assert.equal(boundaryOf(ct), "a b");
});

test("garbage falls back to text/plain", () => {
  assert.deepEqual(parseContentType("garbage"), {
    type: "text",
    subtype: "plain",
    params: {},
  });
});

test("trailing semicolon and extra whitespace are tolerated", () => {
  const ct = parseContentType("  Text/Plain ;  Charset = us-ascii ; ");
  assert.equal(ct.type, "text");
  assert.equal(ct.subtype, "plain");
  assert.deepEqual(ct.params, { charset: "us-ascii" });
});

test("quoted-string backslash escapes are unescaped", () => {
  const ct = parseContentType('application/x-test; name="a\\"b\\\\c"');
  assert.equal(ct.params.name, 'a"b\\c');
});

test("semicolon inside quotes does not split parameters", () => {
  const ct = parseContentType('text/plain; name="a;b"; charset=utf-8');
  assert.deepEqual(ct.params, { name: "a;b", charset: "utf-8" });
});

test("isMultipart is true only for type multipart", () => {
  assert.equal(isMultipart(parseContentType("multipart/alternative; boundary=x")), true);
  assert.equal(isMultipart(parseContentType("text/plain")), false);
  assert.equal(isMultipart(parseContentType("message/rfc822")), false);
});

test("boundaryOf returns null when absent", () => {
  assert.equal(boundaryOf(parseContentType("multipart/mixed")), null);
  assert.equal(boundaryOf(parseContentType("text/plain")), null);
});

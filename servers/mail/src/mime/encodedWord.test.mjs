import test from "node:test";
import assert from "node:assert/strict";
import { encodeWord, decodeWords } from "./encodedWord.mjs";

test("plain ASCII is returned unchanged", () => {
  assert.equal(encodeWord("hello"), "hello");
});

test("non-ASCII text becomes a UTF-8 B encoded word", () => {
  assert.ok(encodeWord("café").startsWith("=?UTF-8?B?"));
});

test("decodeWords round-trips encodeWord", () => {
  assert.equal(decodeWords(encodeWord("café")), "café");
});

test("decodes Q encoding with underscore and hex", () => {
  assert.equal(decodeWords("=?UTF-8?Q?caf=C3=A9_au_lait?="), "café au lait");
});

test("decodes iso-8859-1", () => {
  assert.equal(decodeWords("=?ISO-8859-1?Q?caf=E9?="), "café");
});

test("whitespace between adjacent encoded words is dropped", () => {
  assert.equal(
    decodeWords("=?UTF-8?Q?foo?= =?UTF-8?Q?bar?="),
    "foobar",
  );
});

test("unknown charset is left as written", () => {
  assert.equal(decodeWords("=?x-bogus?B?AAAA?="), "=?x-bogus?B?AAAA?=");
});

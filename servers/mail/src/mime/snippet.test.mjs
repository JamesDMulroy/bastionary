import test from "node:test";
import assert from "node:assert/strict";
import { makeSnippet } from "./snippet.mjs";

test("removes html tags and style/script blocks", () => {
  const html =
    "<style>p { color: red; }</style><script>alert(1)</script><p>Hello <b>world</b></p>";
  assert.equal(makeSnippet(html), "Hello world");
});

test("decodes entities", () => {
  assert.equal(
    makeSnippet("a &amp; b &lt;c&gt; &quot;d&quot; it&#39;s&nbsp;ok"),
    "a & b <c> \"d\" it's ok",
  );
});

test("removes quoted lines", () => {
  const text = "Thanks!\n> earlier message\n> more quoted\nSee you";
  assert.equal(makeSnippet(text), "Thanks! See you");
});

test("removes signature after a line that is exactly '-- '", () => {
  const text = "Hello there\n-- \nJane Doe\nCEO";
  assert.equal(makeSnippet(text), "Hello there");
});

test("cuts long text on a word boundary with an ellipsis", () => {
  const text = "lorem ipsum dolor ".repeat(20).trim();
  assert.ok(text.length >= 300 - 20);
  const long = (text + " " + text).slice(0, 300);
  const out = makeSnippet(long);
  assert.ok(out.length <= 140);
  assert.ok(out.endsWith("…"));
  const body = out.slice(0, -1);
  assert.ok(long.startsWith(body));
  assert.equal(long[body.length], " ");
});

test("leaves text shorter than max unchanged", () => {
  assert.equal(makeSnippet("short text"), "short text");
});

test("returns empty string for null-ish input", () => {
  assert.equal(makeSnippet(null), "");
  assert.equal(makeSnippet(undefined), "");
  assert.equal(makeSnippet(""), "");
});

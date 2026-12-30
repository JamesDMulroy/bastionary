import test from "node:test";
import assert from "node:assert/strict";
import { foldHeader, unfoldHeader } from "./headerFold.mjs";

const words = Array.from({ length: 40 }, (_, i) => `w${i}x`).join(" ");

test("short header is unchanged", () => {
  assert.equal(foldHeader("Subject", "Hello world"), "Subject: Hello world");
});

test("a 200 character value of words folds to lines of at most 78", () => {
  const value = words.slice(0, 200).replace(/ \S*$/, "");
  const folded = foldHeader("Subject", value);
  const lines = folded.split("\r\n");
  assert.ok(lines.length > 1);
  for (const line of lines) assert.ok(line.length <= 78, `line too long: ${line.length}`);
  assert.ok(!folded.endsWith("\r\n"));
});

test("continuation lines begin with a space", () => {
  const lines = foldHeader("Subject", words).split("\r\n");
  assert.ok(lines.length > 1);
  for (const line of lines.slice(1)) assert.ok(line.startsWith(" "));
  assert.ok(!lines[0].startsWith(" "));
});

test("unfoldHeader(foldHeader(n, v)) equals 'n: v'", () => {
  assert.equal(unfoldHeader(foldHeader("X-Test", words)), `X-Test: ${words}`);
});

test("unfoldHeader handles CRLF + tab and keeps one space", () => {
  assert.equal(unfoldHeader("a:\r\n\tb\r\n  c"), "a: b c");
});

test("a long unbroken token is kept whole", () => {
  const token = "x".repeat(150);
  const lines = foldHeader("X-Long", `short ${token} tail`).split("\r\n");
  assert.ok(lines.includes(` ${token}`));
  assert.equal(unfoldHeader(lines.join("\r\n")), `X-Long: short ${token} tail`);
});

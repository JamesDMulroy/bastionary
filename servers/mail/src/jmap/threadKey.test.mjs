import test from "node:test";
import assert from "node:assert/strict";
import { normalizeSubject, computeThreadKey, sameThread } from "./threadKey.mjs";

test("normalizeSubject strips repeated re/fwd prefixes and collapses whitespace", () => {
  assert.equal(normalizeSubject("Re: RE: Fwd: Hello  World"), "hello world");
});

test("normalizeSubject strips leading list tags", () => {
  assert.equal(normalizeSubject("[list] Re: x"), "x");
});

test("references win over inReplyTo", () => {
  const key = computeThreadKey({
    messageId: "<c@x>",
    inReplyTo: "<b@x>",
    references: ["<a@x>", "<b@x>"],
    subject: "Hello",
  });
  assert.equal(key, "<a@x>");
});

test("inReplyTo wins over subject", () => {
  const key = computeThreadKey({
    messageId: "<c@x>",
    inReplyTo: "<b@x>",
    references: [],
    subject: "Hello",
  });
  assert.equal(key, "<b@x>");
});

test("empty subject falls back to messageId", () => {
  const key = computeThreadKey({
    messageId: "<c@x>",
    references: [],
    subject: "  Re:  ",
  });
  assert.equal(key, "<c@x>");
});

test("same normalised subject shares a key", () => {
  const a = computeThreadKey({ messageId: "<1@x>", subject: "Hello World" });
  const b = computeThreadKey({ messageId: "<2@x>", subject: "RE: hello   world" });
  assert.equal(a, "subj:hello world");
  assert.equal(a, b);
  assert.equal(sameThread(a, b), true);
  assert.equal(sameThread(a, "<other@x>"), false);
});

import assert from "node:assert/strict";
import { test } from "node:test";
import { assignThreads } from "./threading.mjs";

const e = (id, messageId, inReplyTo = null, references = []) => ({
  id,
  messageId,
  inReplyTo,
  references,
});

test("empty input returns empty map", () => {
  assert.equal(assignThreads([]).size, 0);
});

test("unlinked emails each form their own thread", () => {
  const t = assignThreads([e("b", "<b@x>"), e("a", "<a@x>")]);
  assert.equal(t.get("a"), "a");
  assert.equal(t.get("b"), "b");
});

test("in-reply-to links two emails into one thread, labeled by smallest id", () => {
  const t = assignThreads([e("a", "<a@x>"), e("b", "<b@x>", "<a@x>")]);
  assert.equal(t.get("a"), "a");
  assert.equal(t.get("b"), "a");
});

test("references chain unions a whole conversation transitively", () => {
  const t = assignThreads([
    e("m1", "<1@x>"),
    e("m2", "<2@x>", "<1@x>", ["<1@x>"]),
    e("m3", "<3@x>", "<2@x>", ["<1@x>", "<2@x>"]),
  ]);
  const root = t.get("m1");
  assert.equal(t.get("m2"), root);
  assert.equal(t.get("m3"), root);
  assert.equal(root, "m1"); // smallest id in the component
});

test("thread id is deterministic regardless of input order", () => {
  const a = assignThreads([e("z", "<z@x>", "<a@x>"), e("a", "<a@x>")]);
  const b = assignThreads([e("a", "<a@x>"), e("z", "<z@x>", "<a@x>")]);
  assert.equal(a.get("z"), "a");
  assert.equal(b.get("z"), "a");
});

test("unresolvable references are ignored (no crash, own thread)", () => {
  const t = assignThreads([e("a", "<a@x>", "<ghost@x>", ["<nope@x>"])]);
  assert.equal(t.get("a"), "a");
});

test("does not mutate input", () => {
  const input = [e("a", "<a@x>"), e("b", "<b@x>", "<a@x>", ["<a@x>"])];
  const snapshot = JSON.stringify(input);
  assignThreads(input);
  assert.equal(JSON.stringify(input), snapshot);
});

import assert from "node:assert/strict";
import { test } from "node:test";
import { computeChanges, decodeState, encodeState } from "./state.mjs";

test("encode/decode round-trips a version", () => {
  assert.equal(encodeState(0), "0");
  assert.equal(encodeState(42), "42");
  assert.equal(decodeState("42"), 42);
});

test("decodeState rejects garbage (→ null → client resync)", () => {
  assert.equal(decodeState("abc"), null);
  assert.equal(decodeState(""), null);
  assert.equal(decodeState(undefined), null);
  assert.equal(decodeState("-3"), null);
});

const row = (objectId, change, version) => ({ objectId, change, version });

test("no rows → empty deltas, newState = currentVersion", () => {
  const r = computeChanges([], 7, 100);
  assert.deepEqual(r, {
    created: [],
    updated: [],
    destroyed: [],
    newState: "7",
    hasMoreChanges: false,
  });
});

test("buckets created / updated / destroyed", () => {
  const r = computeChanges(
    [row("a", "created", 2), row("b", "updated", 3), row("c", "destroyed", 4)],
    4,
    100,
  );
  assert.deepEqual(r.created, ["a"]);
  assert.deepEqual(r.updated, ["b"]);
  assert.deepEqual(r.destroyed, ["c"]);
  assert.equal(r.newState, "4");
  assert.equal(r.hasMoreChanges, false);
});

test("created-then-destroyed in window is omitted entirely", () => {
  const r = computeChanges([row("x", "created", 2), row("x", "destroyed", 3)], 3, 100);
  assert.deepEqual(r.created, []);
  assert.deepEqual(r.destroyed, []);
  assert.deepEqual(r.updated, []);
});

test("created + later updated collapses to created", () => {
  const r = computeChanges([row("x", "created", 2), row("x", "updated", 5)], 5, 100);
  assert.deepEqual(r.created, ["x"]);
  assert.deepEqual(r.updated, []);
});

test("updated then destroyed collapses to destroyed", () => {
  const r = computeChanges([row("x", "updated", 2), row("x", "destroyed", 5)], 5, 100);
  assert.deepEqual(r.destroyed, ["x"]);
  assert.deepEqual(r.updated, []);
});

test("maxChanges caps consumption and sets hasMoreChanges + partial newState", () => {
  const r = computeChanges(
    [row("a", "created", 2), row("b", "created", 3), row("c", "created", 4)],
    4,
    2,
  );
  assert.deepEqual(r.created, ["a", "b"]);
  assert.equal(r.hasMoreChanges, true);
  assert.equal(r.newState, "3"); // caught up only through version 3
});

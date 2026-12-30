import assert from "node:assert/strict";
import { test } from "node:test";
import { runAppPasswordContract } from "./appPasswords.spec.mjs";

const hasSqlite = await import("node:sqlite").then(() => true, () => false);
const { createSqliteStore } = hasSqlite ? await import("./sqliteStore.mjs") : {};

runAppPasswordContract(() => createSqliteStore(":memory:"), {
  test: hasSqlite ? test : test.skip,
  assert,
});

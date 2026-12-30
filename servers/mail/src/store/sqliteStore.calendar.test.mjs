import assert from "node:assert/strict";
import { test } from "node:test";
import { runCalendarContract } from "./calendar.spec.mjs";

const hasSqlite = await import("node:sqlite").then(() => true, () => false);

if (hasSqlite) {
  const { createSqliteStore } = await import("./sqliteStore.mjs");
  runCalendarContract(() => createSqliteStore(":memory:"), { test, assert });
} else {
  test.skip("sqlite calendar contract (node:sqlite unavailable)", () => {});
}

import test from "node:test";
import assert from "node:assert/strict";
import { createMemoryStore } from "./memoryStore.mjs";
import { runCalendarContract } from "./calendar.spec.mjs";

runCalendarContract(() => createMemoryStore(), { test, assert });

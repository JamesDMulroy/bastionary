import { test } from "node:test";
import assert from "node:assert/strict";
import { createMemoryStore } from "./memoryStore.mjs";
import { runAppPasswordContract } from "./appPasswords.spec.mjs";

runAppPasswordContract(() => createMemoryStore(), { test, assert });

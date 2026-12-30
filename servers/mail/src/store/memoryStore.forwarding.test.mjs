import { test } from "node:test";
import assert from "node:assert/strict";
import { createMemoryStore } from "./memoryStore.mjs";
import { runForwardingContract } from "./forwarding.spec.mjs";

runForwardingContract(() => createMemoryStore(), { test, assert });

import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { createSqliteQueueStorage } from "./sqliteQueueStorage.mjs";
import { createOutboundQueue } from "./outboundQueue.mjs";

test("sqlite queue storage keeps rows across reopen", () => {
  const dir = mkdtempSync(join(tmpdir(), "bm-queue-"));
  try {
    const path = join(dir, "q.db");
    const first = createSqliteQueueStorage(path);
    const id = first.insert({ mailFrom: "a@example.test", rcptTo: ["b@example.test"], raw: "x", messageId: "<m@x>", firstQueuedAt: 10, attempts: 0, nextAt: 10, lastError: null });
    first.update(id, { attempts: 1, nextAt: 99, lastError: "busy" });
    const second = createSqliteQueueStorage(path);
    assert.equal(second.count(), 1);
    assert.equal(second.due(50, 10).length, 0);
    const [row] = second.due(100, 10);
    assert.deepEqual(row, { id, mailFrom: "a@example.test", rcptTo: ["b@example.test"], raw: "x", messageId: "<m@x>", firstQueuedAt: 10, attempts: 1, nextAt: 99, lastError: "busy" });
    second.remove(id);
    assert.equal(second.count(), 0);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("queue over sqlite: thrown 5xx bounces, per-domain rows", async () => {
  const storage = createSqliteQueueStorage();
  const bounces = [];
  const queue = createOutboundQueue({
    storage,
    now: () => 1000,
    postmaster: "postmaster@example.test",
    deliverLocal: async (b) => bounces.push(b),
    logger: { warn() {} },
    transport: { async send() { const e = new Error("550 no such user"); e.smtpCode = 550; throw e; } },
  });
  const reply = await queue.asTransport().send({ mailFrom: "a@example.test", rcptTo: ["x@one.test", "y@two.test", "z@one.test"], raw: "r" });
  assert.equal(reply.code, 250);
  assert.equal(queue.size(), 2);
  assert.deepEqual(await queue.runDue(), { sent: 0, retried: 0, bounced: 2 });
  assert.equal(bounces.length, 2);
});

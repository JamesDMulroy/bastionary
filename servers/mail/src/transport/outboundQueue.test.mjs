import test from "node:test";
import assert from "node:assert/strict";
import { createMemoryQueueStorage, createOutboundQueue } from "./outboundQueue.mjs";

const message = "From: sender@example.test\r\n\r\nHello\r\n";

function setup({ transport, now = () => 1_000_000, deliverLocal } = {}) {
  const storage = createMemoryQueueStorage();
  const queue = createOutboundQueue({ storage, transport, now, postmaster: "postmaster@example.test", deliverLocal, logger: { warn() {} } });
  return { storage, queue };
}

test("enqueue and successful delivery remove the row", async () => {
  const { queue } = setup({ transport: { async send() { return { code: 250 }; } } });
  queue.enqueue({ mailFrom: "alice@example.test", rcptTo: ["bob@example.test"], raw: message, messageId: "<one@example.test>" });
  assert.deepEqual(await queue.runDue(), { sent: 1, retried: 0, bounced: 0 });
  assert.equal(queue.size(), 0);
});

test("thrown transport error schedules a retry using the old attempt count", async () => {
  const current = 1_000_000;
  const { storage, queue } = setup({ now: () => current, transport: { async send() { throw new Error("busy"); } } });
  queue.enqueue({ mailFrom: "alice@example.test", rcptTo: ["bob@example.test"], raw: message, messageId: "<two@example.test>" });
  assert.deepEqual(await queue.runDue(), { sent: 0, retried: 1, bounced: 0 });
  const [row] = storage.due(current + 5 * 60 * 1000, 10);
  assert.equal(row.attempts, 1);
  assert.equal(row.nextAt, current + 5 * 60 * 1000);
});

test("temporary failures eventually bounce once retries are exhausted", async () => {
  let current = 2_000_000;
  const deliveries = [];
  const { storage, queue } = setup({ now: () => current, transport: { async send() { return { code: 451, text: "deferred" }; } }, deliverLocal: async (value) => deliveries.push(value) });
  queue.enqueue({ mailFrom: "alice@example.test", rcptTo: ["bob@example.test"], raw: message, messageId: "<three@example.test>" });
  for (;;) {
    const result = await queue.runDue();
    if (result.bounced) break;
    const [row] = storage.due(Number.MAX_SAFE_INTEGER, 1);
    current = row.nextAt;
  }
  assert.equal(queue.size(), 0);
  assert.equal(deliveries.length, 1);
  assert.equal(deliveries[0].to, "alice@example.test");
});

test("permanent failure bounces immediately with failed recipients", async () => {
  const deliveries = [];
  const { queue } = setup({ transport: { async send() { return { code: 550, text: "rejected" }; } }, deliverLocal: async (value) => deliveries.push(value) });
  queue.enqueue({ mailFrom: "alice@example.test", rcptTo: ["bob@example.test", "carol@example.test"], raw: message, messageId: "<four@example.test>" });
  assert.deepEqual(await queue.runDue(), { sent: 0, retried: 0, bounced: 1 });
  assert.match(deliveries[0].raw, /Mail delivery failed/);
  assert.match(deliveries[0].raw, /bob@example\.test/);
  assert.match(deliveries[0].raw, /carol@example\.test/);
});

test("null sender is dropped without a bounce", async () => {
  let delivered = false;
  const { queue } = setup({ transport: { async send() { return { code: 550 }; } }, deliverLocal: async () => { delivered = true; } });
  queue.enqueue({ mailFrom: "<>", rcptTo: ["bob@example.test"], raw: message, messageId: "<five@example.test>" });
  await queue.runDue();
  assert.equal(delivered, false);
  assert.equal(queue.size(), 0);
});

test("asTransport normalises recipient objects and queues the message", async () => {
  const { storage, queue } = setup({ transport: { async send() { return { code: 250 }; } } });
  const result = await queue.asTransport().send({ mailFrom: "alice@example.test", rcptTo: [{ email: "a@example.test" }], raw: message, messageId: "<six@example.test>" });
  assert.equal(result.code, 250);
  assert.equal(queue.size(), 1);
  const [row] = storage.due(1_000_000, 10);
  assert.deepEqual(row.rcptTo, ["a@example.test"]);
});

test("a failing row does not prevent a later row from sending", async () => {
  const sent = [];
  const { queue } = setup({ transport: { async send({ mailFrom }) { if (mailFrom === "alice@example.test") throw new Error("busy"); sent.push(mailFrom); return { code: 250 }; } } });
  queue.enqueue({ mailFrom: "alice@example.test", rcptTo: ["bob@example.test"], raw: message, messageId: "<seven-a@example.test>" });
  queue.enqueue({ mailFrom: "carol@example.test", rcptTo: ["dave@example.test"], raw: message, messageId: "<seven-b@example.test>" });
  const result = await queue.runDue();
  assert.deepEqual(sent, ["carol@example.test"]);
  assert.deepEqual(result, { sent: 1, retried: 1, bounced: 0 });
});

test("enqueue rejects an empty recipient list", () => {
  const { queue } = setup({ transport: { async send() { return { code: 250 }; } } });
  assert.throws(() => queue.enqueue({ mailFrom: "alice@example.test", rcptTo: [], raw: message, messageId: "<eight@example.test>" }), TypeError);
});

test("thrown error with a 5xx smtpCode bounces at once", async () => {
  const bounces = [];
  const { queue } = setup({ transport: { async send() { const e = new Error("550 rejected"); e.smtpCode = 550; throw e; } }, deliverLocal: async (b) => bounces.push(b) });
  queue.enqueue({ mailFrom: "alice@example.test", rcptTo: ["bob@example.test"], raw: message, messageId: "<p@example.test>" });
  assert.deepEqual(await queue.runDue(), { sent: 0, retried: 0, bounced: 1 });
  assert.equal(bounces.length, 1);
});

test("asTransport splits recipients into one row per domain", async () => {
  const { storage, queue } = setup({ transport: { async send() { return { code: 250 }; } } });
  await queue.asTransport().send({ mailFrom: "a@example.test", rcptTo: ["x@one.test", { email: "y@Two.test" }, "z@one.test"], raw: message });
  const rows = storage.due(Number.MAX_SAFE_INTEGER, 10).map((r) => r.rcptTo);
  assert.deepEqual(rows.sort(), [["x@one.test", "z@one.test"], ["y@Two.test"]]);
});

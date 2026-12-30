import assert from "node:assert/strict";
import net from "node:net";
import { test } from "node:test";
import { createGreylist } from "./greylist.mjs";
import { createRateLimiter } from "./rateLimit.mjs";
import { createInboundSmtpServer } from "./smtpServer.mjs";

const accept = () => true;
const deliver = async (t) => t.rcptTo.map(() => ({ stored: true }));

// Send each line after the previous reply arrives; resolve with every reply.
function converse(port, lines) {
  return new Promise((resolve, reject) => {
    const socket = net.createConnection({ host: "127.0.0.1", port });
    let text = "";
    let sent = 0;
    const timer = setTimeout(() => { socket.destroy(); reject(new Error("timed out")); }, 3000);
    socket.on("data", (chunk) => {
      text += chunk.toString("utf8");
      if (sent < lines.length && text.endsWith("\r\n")) socket.write(`${lines[sent++]}\r\n`);
    });
    socket.on("error", reject);
    socket.on("close", () => { clearTimeout(timer); resolve(text); });
  });
}

// Open a connection and wait for its greeting; the caller closes it.
function hold(port) {
  return new Promise((resolve, reject) => {
    const socket = net.createConnection({ host: "127.0.0.1", port });
    socket.once("data", () => resolve(socket));
    socket.on("error", reject);
  });
}

async function withServer(options, action) {
  const server = createInboundSmtpServer({ canAccept: accept, deliver, hostname: "mx.test", ...options });
  const { port } = await server.listen(0, "127.0.0.1");
  try {
    return await action(port);
  } finally {
    await server.close();
  }
}

test("a client past its connection cap is told to come back later", async () => {
  await withServer({ maxConnectionsPerIp: 1 }, async (port) => {
    const first = await hold(port);
    try {
      const reply = await converse(port, []);
      assert.match(reply, /^421 4\.7\.0 Too many connections/);
    } finally {
      first.destroy();
    }
  });
});

test("the server-wide connection cap refuses the next client", async () => {
  await withServer({ maxConnections: 1 }, async (port) => {
    const first = await hold(port);
    try {
      assert.match(await converse(port, []), /^421 /);
    } finally {
      first.destroy();
    }
  });
});

test("a closed connection frees its slot", async () => {
  await withServer({ maxConnectionsPerIp: 1 }, async (port) => {
    const reply = await converse(port, ["QUIT"]);
    assert.match(reply, /^220 /);
    // The server frees the slot on its own 'close', which can land just after
    // the client sees the socket shut; give it a few moments.
    let again = "";
    for (let tries = 0; tries < 20 && !again.startsWith("220 "); tries++) {
      if (tries) await new Promise((r) => setTimeout(r, 25));
      again = await converse(port, ["QUIT"]);
    }
    assert.match(again, /^220 /);
  });
});

test("the connection rate limiter refuses a client that reconnects too fast", async () => {
  const connectionLimiter = createRateLimiter({ capacity: 1, refillPerSecond: 0.001 });
  await withServer({ connectionLimiter }, async (port) => {
    assert.match(await converse(port, ["QUIT"]), /^220 /);
    assert.match(await converse(port, []), /^421 4\.7\.0 Connection rate exceeded/);
  });
});

test("DATA is deferred when the shared memory budget is spent", async () => {
  await withServer({ maxBufferedBytes: 1024 }, async (port) => {
    const reply = await converse(port, ["EHLO c.test", "MAIL FROM:<a@example.org>", "RCPT TO:<b@mx.test>", "DATA", "QUIT"]);
    assert.match(reply, /452 4\.3\.1 Insufficient system storage/);
    assert.doesNotMatch(reply, /354 /);
  });
});

test("the budget is returned after a delivery, so the next message fits", async () => {
  const budget = 64 * 1024 + 16; // room for exactly one data block
  await withServer({ maxBufferedBytes: budget }, async (port) => {
    const lines = ["EHLO c.test", "MAIL FROM:<a@example.org>", "RCPT TO:<b@mx.test>", "DATA", "Subject: x\r\n\r\nhi\r\n."];
    const reply = await converse(port, [...lines, ...lines.slice(1), "QUIT"]);
    assert.equal((reply.match(/250 2\.0\.0 Ok: queued/g) ?? []).length, 2);
  });
});

test("greylisting defers an unknown sender at RCPT", async () => {
  const greylist = createGreylist({ delayMs: 60_000 });
  await withServer({ greylist }, async (port) => {
    const reply = await converse(port, ["EHLO c.test", "MAIL FROM:<a@example.org>", "RCPT TO:<b@mx.test>", "QUIT"]);
    assert.match(reply, /451 4\.7\.1 Greylisted/);
  });
});

test("greylisting never defers an unknown recipient: that is still a 550", async () => {
  const greylist = createGreylist({ delayMs: 60_000 });
  await withServer({ greylist, canAccept: () => false }, async (port) => {
    const reply = await converse(port, ["EHLO c.test", "MAIL FROM:<a@example.org>", "RCPT TO:<b@mx.test>", "QUIT"]);
    assert.match(reply, /550 5\.1\.1/);
    assert.equal(greylist.size(), 0);
  });
});

test("the greylist holds at most maxEntries triplets", () => {
  let t = 0;
  const greylist = createGreylist({ maxEntries: 3, now: () => t });
  for (let i = 0; i < 10; i++) {
    t += 1;
    greylist.check("192.0.2.1", `s${i}@example.org`, "r@example.net");
  }
  assert.equal(greylist.size(), 3);
});

test("the rate limiter holds at most maxKeys buckets", () => {
  const limiter = createRateLimiter({ capacity: 2, refillPerSecond: 0.0001, maxKeys: 3, now: () => 0 });
  for (let i = 0; i < 10; i++) limiter.take(`k${i}`);
  assert.ok(limiter.size() <= 3);
});

test("a cap of 0 means no cap", async () => {
  await withServer({ maxConnections: 0, maxConnectionsPerIp: 0 }, async (port) => {
    const held = [await hold(port), await hold(port), await hold(port)];
    try {
      assert.match(await converse(port, ["QUIT"]), /^220 /);
    } finally {
      for (const socket of held) socket.destroy();
    }
  });
});

test("a full mailbox is refused at RCPT with the reply canAccept gives", async () => {
  const canAccept = () => ({ reply: "452 4.2.2 Mailbox full, try again later" });
  await withServer({ canAccept }, async (port) => {
    const reply = await converse(port, ["EHLO c.test", "MAIL FROM:<a@b.test>", "RCPT TO:<x@mx.test>", "QUIT"]);
    assert.match(reply, /\r\n452 4\.2\.2 Mailbox full/);
  });
});

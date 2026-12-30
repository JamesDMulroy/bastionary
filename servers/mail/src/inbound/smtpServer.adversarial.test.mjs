import assert from "node:assert/strict";
import net from "node:net";
import { test } from "node:test";
import { createMemoryStore } from "../store/memoryStore.mjs";
import { createInboundDelivery } from "./deliver.mjs";
import { createInboundSmtpServer } from "./smtpServer.mjs";

async function session(port, chunks) {
  return await new Promise((resolve, reject) => {
    const socket = net.createConnection({ host: "127.0.0.1", port });
    const replies = [];
    const timeout = setTimeout(() => {
      socket.destroy();
      reject(new Error("SMTP adversarial session timed out"));
    }, 3000);
    socket.on("data", (chunk) => replies.push(chunk));
    socket.on("error", reject);
    socket.on("close", () => {
      clearTimeout(timeout);
      resolve(Buffer.concat(replies).toString("utf8"));
    });
    socket.on("connect", async () => {
      for (const chunk of Array.isArray(chunks) ? chunks : [chunks]) {
        socket.write(chunk);
        await new Promise((next) => setImmediate(next));
      }
    });
  });
}

async function runServer(options, action) {
  const server = createInboundSmtpServer(options);
  const { port } = await server.listen(0, "127.0.0.1");
  try {
    return await action(port);
  } finally {
    await server.close();
  }
}

const envelope = [
  "EHLO sender.example",
  "MAIL FROM:<sender@example>",
  "RCPT TO:<local@example>",
  "DATA",
].join("\r\n") + "\r\n";

test("SMTP parser rejects overlong and unterminated command lines without delivery", async () => {
  let deliveries = 0;
  const options = {
    canAccept: () => true,
    deliver: () => { deliveries++; return []; },
    maxCommandLineBytes: 32,
  };
  await runServer(options, async (port) => {
    const reply = await session(port, `EHLO ${"x".repeat(40)}`);
    assert.match(reply, /500 5\.5\.2 Command line too long/);
  });
  await runServer({ ...options, maxCommandLineBytes: 512, idleTimeoutMs: 25 }, async (port) => {
    const reply = await session(port, "EHLO missing-crlf");
    assert.match(reply, /421 4\.4\.2 Idle timeout/);
  });
  assert.equal(deliveries, 0);
});

test("SMTP smuggling guard rejects bare LF in commands and DATA terminators", async () => {
  let deliveries = 0;
  const options = { canAccept: () => true, deliver: () => { deliveries++; return []; } };
  await runServer(options, async (port) => {
    const commandReply = await session(port, "EHLO sender.example\nMAIL FROM:<sender@example>\r\n");
    assert.match(commandReply, /500 5\.5\.2 Bare CR or LF is not permitted/);
  });
  await runServer(options, async (port) => {
    const dataReply = await session(port, `${envelope}Subject: safe\r\n\r\nbody\r\n.\nRSET\r\n`);
    assert.match(dataReply, /500 5\.5\.2 Bare CR or LF is not permitted/);
  });
  assert.equal(deliveries, 0);
});

test("DATA terminator can span chunks; dot-unstuffing is line-exact; pipelined QUIT survives", async () => {
  const delivered = [];
  const options = {
    canAccept: (address) => address === "local@example",
    deliver: (message) => { delivered.push(message); return [{ stored: true }]; },
  };
  await runServer(options, async (port) => {
    const reply = await session(port, [
      `${envelope}Subject: dots\r\n\r\n..leading\r\n.not-a-terminator\r\n.\r`,
      "\nQUIT\r\n",
    ]);
    assert.match(reply, /250 2\.0\.0 Ok: queued 1\/1 delivered/);
    assert.match(reply, /221 2\.0\.0/);
  });
  assert.equal(delivered.length, 1);
  assert.equal(delivered[0].raw, "Subject: dots\r\n\r\n.leading\r\nnot-a-terminator");
});

test("dot transparency does not make an RFC-maximum text line fail its byte limit", async () => {
  const delivered = [];
  await runServer({
    canAccept: () => true,
    deliver: (message) => { delivered.push(message); return [{ stored: true }]; },
  }, async (port) => {
    const maximumLogicalLineOnWire = `..${"a".repeat(997)}`;
    const reply = await session(port, `${envelope}${maximumLogicalLineOnWire}\r\n.\r\nQUIT\r\n`);
    assert.match(reply, /250 2\.0\.0 Ok/);
  });
  assert.equal(Buffer.byteLength(delivered[0].raw) + 2, 1000);
  assert.equal(delivered[0].raw[0], ".");
});

test("command prefixes cannot enter DATA and null reverse-path remains valid", async () => {
  const delivered = [];
  const options = {
    canAccept: () => true,
    deliver: (message) => { delivered.push(message); return [{ stored: true }]; },
  };
  await runServer(options, async (port) => {
    const reply = await session(port, [
      "EHLO sender.example\r\nMAIL FROM:<>\r\nRCPT TO:<local@example>\r\nDATAATTACK\r\n",
      "DATA\r\nSubject: bounce\r\n\r\nbody\r\n.\r\nQUIT\r\n",
    ]);
    assert.match(reply, /500 5\.5\.2 Command unrecognized/);
    assert.match(reply, /250 2\.0\.0 Ok: queued 1\/1 delivered/);
  });
  assert.equal(delivered[0].mailFrom, null);
});

test("oversized DATA lines and messages receive permanent failure and are never delivered", async () => {
  let deliveries = 0;
  const base = { canAccept: () => true, deliver: () => { deliveries++; return []; } };
  await runServer({ ...base, maxDataLineBytes: 64 }, async (port) => {
    const reply = await session(port, `${envelope}Subject: x\r\n\r\n${"a".repeat(65)}\r\n`);
    assert.match(reply, /552 5\.3\.4 Message line too long/);
  });
  await runServer({ ...base, maxMessageBytes: 80 }, async (port) => {
    const reply = await session(port, `${envelope}Subject: x\r\n\r\n${"a".repeat(50)}\r\n${"b".repeat(30)}\r\n`);
    assert.match(reply, /552 5\.3\.4 Message size exceeds/);
  });
  await runServer({ ...base, maxDataLines: 3 }, async (port) => {
    const reply = await session(port, `${envelope}Subject: x\r\n\r\none\r\ntwo\r\n`);
    assert.match(reply, /552 5\.3\.4 Message has too many lines/);
  });
  assert.equal(deliveries, 0);
});

test("malformed MIME is a permanent content rejection and leaves Inbox unchanged", async () => {
  const store = createMemoryStore();
  const account = store.createAccount({ email: "local@example", oidcSubject: "local" });
  const inbox = store.createMailbox(account.id, { name: "Inbox", role: "inbox" });
  const delivery = createInboundDelivery(store);
  await runServer(delivery, async (port) => {
    const reply = await session(port, `${envelope} orphan continuation\r\nSubject: x\r\n\r\nbody\r\n.\r\nQUIT\r\n`);
    assert.match(reply, /550 5\.6\.0 Orphan header continuation/);
  });
  assert.equal(store.queryEmailIds(account.id, { filter: { inMailbox: inbox.id } }).total, 0);
});

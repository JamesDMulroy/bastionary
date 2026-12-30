import assert from "node:assert/strict";
import net from "node:net";
import { test } from "node:test";
import { startCaptureSmtp } from "../dev/captureSmtp.mjs";
import { createMxTransport, createSmtpTransport, isPublicAddress, MAX_REPLY_LINES } from "./smtp.mjs";

const quiet = { warn() {}, info() {}, error() {} };
const raw = "From: me@mail.example.net\r\nTo: you@example.com\r\nSubject: t\r\n\r\nhi\r\n";
const message = { mailFrom: "me@mail.example.net", rcptTo: ["you@example.com"], raw };

test("a server that never ends its reply is cut off", async () => {
  const server = net.createServer((socket) => {
    socket.on("error", () => {});
    socket.write("220-hello\r\n".repeat(MAX_REPLY_LINES + 10));
  });
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  try {
    const transport = createSmtpTransport({ host: "127.0.0.1", port: server.address().port, dkimSigner: null, logger: quiet, timeoutMs: 3000 });
    await assert.rejects(transport.send(message), /reply too long/);
  } finally {
    await new Promise((r) => server.close(r));
  }
});

test("an MX that resolves to a private address is refused", async () => {
  let connected = false;
  const transport = createMxTransport({
    ehloName: "mx.test", dkimSigner: null, logger: quiet,
    resolveMx: async () => [{ exchange: "mx.inside.test", priority: 10 }],
    resolveAddresses: async () => { connected = true; return [{ address: "10.0.0.5" }]; },
  });
  await assert.rejects(transport.send(message), /non-public address 10\.0\.0\.5/);
  assert.ok(connected, "the MX host was resolved");
});

test("an MX given as a loopback IP is refused without resolving", async () => {
  const transport = createMxTransport({
    ehloName: "mx.test", dkimSigner: null, logger: quiet,
    resolveMx: async () => [{ exchange: "127.0.0.1", priority: 10 }],
    resolveAddresses: async () => { throw new Error("should not resolve an IP"); },
  });
  await assert.rejects(transport.send(message), /non-public address 127\.0\.0\.1/);
});

test("allowPrivateTargets lets a test deliver to a local server", async () => {
  const sink = await startCaptureSmtp();
  try {
    const transport = createMxTransport({
      ehloName: "mx.test", dkimSigner: null, logger: quiet, port: sink.port, allowPrivateTargets: true,
      resolveMx: async () => [{ exchange: "127.0.0.1", priority: 10 }],
    });
    await transport.send(message);
    assert.equal(sink.messages.length, 1);
  } finally {
    await sink.close();
  }
});

test("isPublicAddress", () => {
  for (const a of ["8.8.8.8", "2606:4700::1111", "1.1.1.1", "::ffff:8.8.8.8"]) assert.equal(isPublicAddress(a), true, a);
  for (const a of ["127.0.0.1", "10.1.2.3", "172.16.0.1", "192.168.1.1", "169.254.169.254", "100.64.0.1", "0.0.0.0",
    "::1", "fe80::1", "fd00::1", "::ffff:127.0.0.1", "203.0.113.9", "2001:db8::1", "not-an-ip"]) assert.equal(isPublicAddress(a), false, a);
});

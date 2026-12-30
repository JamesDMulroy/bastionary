// End to end: our SMTP client delivers into our inbound server over STARTTLS.
import test from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { createInboundSmtpServer } from "./smtpServer.mjs";
import { createSmtpTransport } from "../transport/smtp.mjs";

function selfSigned() {
  const dir = mkdtempSync(join(tmpdir(), "bm-tls-"));
  try {
    execFileSync("openssl", [
      "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes", "-days", "1",
      "-subj", "/CN=mx.example.test", "-addext", "subjectAltName=DNS:mx.example.test",
      "-keyout", join(dir, "k.pem"), "-out", join(dir, "c.pem"),
    ], { stdio: "ignore" });
    return { key: readFileSync(join(dir, "k.pem")), cert: readFileSync(join(dir, "c.pem")) };
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

let pair = null;
try { pair = selfSigned(); } catch { /* no openssl: skip */ }

test("STARTTLS: mail arrives encrypted and the session state is reset", { skip: !pair && "openssl not available" }, async () => {
  const received = [];
  const server = createInboundSmtpServer({
    hostname: "mx.example.test",
    canAccept: () => true,
    deliver: async (t) => { received.push(t); return t.rcptTo.map(() => ({ stored: true })); },
    tlsOptions: pair,
  });
  const { port } = await server.listen(0, "127.0.0.1");
  try {
    const transport = createSmtpTransport({
      host: "127.0.0.1", port, tls: "starttls", servername: "mx.example.test", ehloName: "client.example.test",
      tlsOptions: { ca: pair.cert },
    });
    const reply = await transport.send({ mailFrom: "a@example.test", rcptTo: ["b@example.test"], raw: "Subject: hi\r\n\r\nbody\r\n" });
    assert.equal(reply.code, 250);
    assert.equal(received.length, 1);
    assert.equal(received[0].tls, true);
    assert.equal(received[0].helo, "client.example.test");
    assert.match(received[0].raw, /body/);
  } finally {
    await server.close();
  }
});

test("STARTTLS is not offered without a certificate", async () => {
  const server = createInboundSmtpServer({ canAccept: () => true, deliver: async () => [] });
  const { port } = await server.listen(0, "127.0.0.1");
  try {
    const transport = createSmtpTransport({ host: "127.0.0.1", port, tls: "starttls", servername: "localhost", ehloName: "c.example.test" });
    await assert.rejects(transport.send({ mailFrom: "a@example.test", rcptTo: ["b@example.test"], raw: "x\r\n" }));
  } finally {
    await server.close();
  }
});

import { test } from "node:test";
import assert from "node:assert/strict";
import net from "node:net";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { readMainConfig, startMailServer } from "./main.mjs";
import { startMockIdp } from "./dev/mockIdp.mjs";
import { startCaptureSmtp } from "./dev/captureSmtp.mjs";
import { createSmtpTransport } from "./transport/smtp.mjs";

const freePort = () => new Promise((resolve) => {
  const s = net.createServer().listen(0, "127.0.0.1", () => {
    const { port } = s.address();
    s.close(() => resolve(port));
  });
});

test("readMainConfig names every missing required setting", () => {
  assert.throws(() => readMainConfig({}), /MAILSERVER_DB, MAILSERVER_HOSTNAME, MAILSERVER_OIDC_ISSUER, MAILSERVER_OIDC_AUDIENCE/);
});

test("readMainConfig parses domains, postmaster and relay", () => {
  const cfg = readMainConfig({
    MAILSERVER_DB: "x.db",
    MAILSERVER_HOSTNAME: "MX.Example.Test",
    MAILSERVER_OIDC_ISSUER: "https://id.example.test",
    MAILSERVER_OIDC_AUDIENCE: "mail",
    MAILSERVER_DOMAINS: "Example.Test, other.test",
    MAILSERVER_RELAY_HOST: "smtp.relay.test",
    MAILSERVER_RELAY_USER: "u",
    MAILSERVER_RELAY_PASSWORD: "p",
  });
  assert.equal(cfg.hostname, "mx.example.test");
  assert.deepEqual(cfg.domains, ["example.test", "other.test"]);
  assert.equal(cfg.postmaster, "postmaster@example.test");
  assert.deepEqual(cfg.relay, { host: "smtp.relay.test", port: 587, auth: { user: "u", pass: "p" }, tls: null });
  assert.equal(cfg.tls, null);
});

test("the server signs people in, receives, sends and serves ManageSieve", async () => {
  const dir = mkdtempSync(join(tmpdir(), "bm-main-"));
  const idp = await startMockIdp({ audience: "mail" });
  const relay = await startCaptureSmtp();
  const [httpPort, smtpPort, sievePort] = [await freePort(), await freePort(), await freePort()];
  const server = await startMailServer({
    MAILSERVER_DB: join(dir, "mail.db"),
    MAILSERVER_HOSTNAME: "mx.example.test",
    MAILSERVER_OIDC_ISSUER: idp.issuer,
    MAILSERVER_OIDC_AUDIENCE: "mail",
    MAILSERVER_JWKS_URI: idp.jwksUri,
    MAILSERVER_DOMAINS: "example.test",
    MAILSERVER_HTTP_HOST: "127.0.0.1",
    MAILSERVER_PORT: String(httpPort),
    MAILSERVER_SMTP_HOST: "127.0.0.1",
    MAILSERVER_SMTP_PORT: String(smtpPort),
    MAILSERVER_SIEVE_HOST: "127.0.0.1",
    MAILSERVER_SIEVE_PORT: String(sievePort),
    MAILSERVER_RELAY_HOST: "127.0.0.1",
    MAILSERVER_RELAY_PORT: String(relay.port),
    MAILSERVER_RELAY_TLS: "none",
  });
  try {
    // 1. Sign-in: a verified user on a served domain gets a mailbox on first use.
    const token = idp.mintToken({ sub: "u-alice", email: "alice@example.test", emailVerified: true, iatMs: Date.now() });
    const session = await fetch(`http://127.0.0.1:${httpPort}/.well-known/jmap`, { headers: { Authorization: `Bearer ${token}` } });
    assert.equal(session.status, 200);
    const alice = server.store.getAccountByEmail("alice@example.test");
    assert.ok(alice, "account provisioned on first sign-in");
    const bad = await fetch(`http://127.0.0.1:${httpPort}/.well-known/jmap`, { headers: { Authorization: "Bearer nope" } });
    assert.equal(bad.status, 401);

    // 2. Receive: a remote server delivers to alice over SMTP.
    const sender = createSmtpTransport({ host: "127.0.0.1", port: smtpPort, tls: "none", dkimSigner: null });
    const raw = "From: Bob <bob@remote.test>\r\nTo: alice@example.test\r\nSubject: hello\r\nMessage-ID: <m1@remote.test>\r\n\r\nHi Alice\r\n";
    const reply = await sender.send({ mailFrom: "bob@remote.test", rcptTo: ["alice@example.test"], raw });
    assert.equal(reply.code, 250);
    assert.equal(server.store.queryEmailIds(alice.id, {}).ids.length, 1);

    // 3. Send: mail for a remote domain leaves through the relay; local mail is filed.
    const out = server.queue.asTransport();
    await out.send({ mailFrom: "alice@example.test", rcptTo: ["carol@remote.test", "alice@example.test"], raw: raw.replace("m1@", "m2@") });
    assert.equal(server.queue.size(), 2);
    const run = await server.queue.runDue();
    assert.equal(run.sent, 2);
    assert.equal(relay.messages.length, 1);
    assert.deepEqual(relay.messages[0].rcptTo, ["carol@remote.test"]);
    assert.equal(server.store.queryEmailIds(alice.id, {}).ids.length, 2);

    // 4. ManageSieve accepts the bearer token as the password, for its own user only.
    const lines = await sieveLogin(sievePort, "alice@example.test", token);
    assert.match(lines, /^OK/m);
    const wrong = await sieveLogin(sievePort, "mallory@example.test", token);
    assert.match(wrong, /^NO/m);
  } finally {
    await server.stop();
    server.store.close?.();
    await relay.close();
    await idp.close();
    rmSync(dir, { recursive: true, force: true });
  }
});

function sieveLogin(port, user, password) {
  return new Promise((resolve, reject) => {
    const sock = net.connect(port, "127.0.0.1");
    let buf = "";
    let sent = false;
    sock.setEncoding("utf8");
    sock.on("data", (d) => {
      buf += d;
      if (!sent && /\r\nOK[^\r\n]*\r\n$/.test(buf)) {
        sent = true;
        buf = "";
        const sasl = Buffer.from(`\0${user}\0${password}`).toString("base64");
        sock.write(`AUTHENTICATE "PLAIN" "${sasl}"\r\n`);
      } else if (sent && /(^|\n)(OK|NO|BYE)[^\r\n]*\r\n$/.test(buf)) {
        sock.end();
        resolve(buf);
      }
    });
    sock.on("error", reject);
    setTimeout(() => reject(new Error(`sieve timeout: ${buf}`)), 5000).unref();
  });
}

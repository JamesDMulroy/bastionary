// Bastionary Mail server: production entrypoint.
//
// Starts the JMAP HTTP API, the inbound SMTP receiver (port 25, STARTTLS when a
// certificate is configured), the outbound delivery queue and, optionally,
// ManageSieve. Everything is configured with MAILSERVER_* environment variables;
// see docs/MAIL.md for the full list and a worked install.
//
// Sign-in is OpenID Connect: the web client gets an ID/access token from your
// Bastionary instance (or any OIDC provider) and sends it as a Bearer token. The
// server verifies it against the issuer's JWKS and maps it to a mailbox account.

import { createServer } from "node:http";
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { createJmapApp } from "./server.mjs";
import { BLOB_GRACE_MS } from "./store/blobs.mjs";
import { readListenConfig } from "./config/listen.mjs";
import { createSqliteStore } from "./store/sqliteStore.mjs";
import { createJwtResolver } from "./auth/jwtResolver.mjs";
import { createInboundDelivery } from "./inbound/deliver.mjs";
import { createInboundSmtpServer } from "./inbound/smtpServer.mjs";
import { createRateLimiter } from "./inbound/rateLimit.mjs";
import { createGreylist } from "./inbound/greylist.mjs";
import { createOutboundQueue } from "./transport/outboundQueue.mjs";
import { createSqliteQueueStorage } from "./transport/sqliteQueueStorage.mjs";
import { createSmtpTransport, createMxTransport } from "./transport/smtp.mjs";
import { createManageSieveServer } from "./rules/manageSieveServer.mjs";
import { wakeSnoozed } from "./rules/snoozeWake.mjs";

const log = (...a) => console.log("[bastionary-mail]", ...a); // eslint-disable-line no-console

// A whole-number setting; empty or missing gives the default, 0 is allowed.
function count(env, name, fallback) {
  const raw = String(env[name] ?? "").trim();
  if (raw === "") return fallback;
  const n = Number(raw);
  if (!Number.isInteger(n) || n < 0) throw new Error(`${name} must be a whole number, got "${raw}"`);
  return n;
}

function oneOf(env, name, allowed, fallback) {
  const value = String(env[name] ?? fallback).trim().toLowerCase();
  if (!allowed.includes(value)) throw new Error(`${name} must be one of: ${allowed.join(", ")}`);
  return value;
}

const flag = (env, name, fallback = false) => {
  const raw = String(env[name] ?? "").trim().toLowerCase();
  if (raw === "") return fallback;
  return ["1", "true", "yes", "on"].includes(raw);
};

export function readMainConfig(env = process.env) {
  const missing = ["MAILSERVER_DB", "MAILSERVER_HOSTNAME", "MAILSERVER_OIDC_ISSUER", "MAILSERVER_OIDC_AUDIENCE"].filter((k) => !env[k]);
  if (missing.length) throw new Error(`missing required setting(s): ${missing.join(", ")}`);
  const domains = String(env.MAILSERVER_DOMAINS ?? "")
    .split(",")
    .map((d) => d.trim().toLowerCase())
    .filter(Boolean);
  const hostname = env.MAILSERVER_HOSTNAME.trim().toLowerCase();
  const relayHost = env.MAILSERVER_RELAY_HOST?.trim() || null;
  return {
    db: env.MAILSERVER_DB,
    hostname,
    domains,
    postmaster: env.MAILSERVER_POSTMASTER || `postmaster@${domains[0] ?? hostname}`,
    oidc: {
      issuer: env.MAILSERVER_OIDC_ISSUER,
      audience: env.MAILSERVER_OIDC_AUDIENCE.split(",").map((v) => v.trim()).filter(Boolean),
      userinfoUri: env.MAILSERVER_USERINFO_URI?.trim() || null,
      jwksUri: env.MAILSERVER_JWKS_URI || null,
    },
    tls: env.MAILSERVER_TLS_CERT && env.MAILSERVER_TLS_KEY
      ? { certPath: env.MAILSERVER_TLS_CERT, keyPath: env.MAILSERVER_TLS_KEY }
      : null,
    relay: relayHost
      ? {
          host: relayHost,
          port: Number(env.MAILSERVER_RELAY_PORT ?? 587),
          auth: env.MAILSERVER_RELAY_USER ? { user: env.MAILSERVER_RELAY_USER, pass: env.MAILSERVER_RELAY_PASSWORD ?? "" } : null,
          tls: env.MAILSERVER_RELAY_TLS || null,
        }
      : null,
    queueIntervalMs: Number(env.MAILSERVER_QUEUE_INTERVAL_MS ?? 30000),
    listen: readListenConfig(env),
    // Abuse limits. Every one has a safe default; see deploy/mail.env.example.
    limits: {
      smtpMaxConnections: count(env, "MAILSERVER_SMTP_MAX_CONNECTIONS", 200),
      smtpMaxPerIp: count(env, "MAILSERVER_SMTP_MAX_PER_IP", 10),
      smtpConnectsPerMinute: count(env, "MAILSERVER_SMTP_CONNECTS_PER_MINUTE", 60),
      greylist: flag(env, "MAILSERVER_GREYLIST"),
      quotaBytes: count(env, "MAILSERVER_QUOTA_MB", 10240) * 1024 * 1024,
      sendPerHour: count(env, "MAILSERVER_SEND_PER_HOUR", 100),
      sendPerDay: count(env, "MAILSERVER_SEND_PER_DAY", 500),
      maxRecipientsPerMessage: count(env, "MAILSERVER_MAX_RECIPIENTS", 50),
      eventStreamsPerAccount: count(env, "MAILSERVER_EVENT_STREAMS_PER_ACCOUNT", 8),
    },
    // X-Forwarded-Proto/Host are believed only from these proxies: "loopback"
    // (the default, for a reverse proxy on the same machine), "none" or "all".
    trustProxy: oneOf(env, "MAILSERVER_TRUST_PROXY", ["none", "loopback", "all"], "loopback"),
  };
}

// Mail for our own accounts is filed directly; everything else goes out through
// the relay (if configured) or straight to the recipient domain's MX. Queue rows
// hold one recipient domain each, so a row is either all local or all remote.
export function createLocalFirstTransport({ delivery, remote }) {
  return {
    kind: "local-first",
    async send({ mailFrom, rcptTo, raw }) {
      if (rcptTo.length > 0 && rcptTo.every((r) => delivery.canAccept(r))) {
        await delivery.deliver({ mailFrom, rcptTo, raw });
        return { code: 250, text: "delivered locally" };
      }
      return remote.send({ mailFrom, rcptTo, raw });
    },
  };
}

// ManageSieve has no OIDC flow, so the client sends its bearer token as the
// password. The token must belong to the account named as the user.
export function createSieveAuthenticator({ store, resolveToken }) {
  return async (user, password) => {
    const accountId = await resolveToken(String(password ?? ""));
    if (!accountId) return null;
    const email = store.getAccount(accountId)?.email ?? "";
    return email.toLowerCase() === String(user ?? "").toLowerCase() ? accountId : null;
  };
}

export async function startMailServer(env = process.env) {
  const cfg = readMainConfig(env);
  const store = createSqliteStore(cfg.db);
  const resolveToken = createJwtResolver({
    issuer: cfg.oidc.issuer,
    audience: cfg.oidc.audience,
    jwksUri: cfg.oidc.jwksUri,
    userinfoUri: cfg.oidc.userinfoUri,
    store,
    autoProvisionDomains: cfg.domains,
  });
  const tlsOptions = cfg.tls
    ? { cert: readFileSync(cfg.tls.certPath), key: readFileSync(cfg.tls.keyPath) }
    : null;

  const remote = cfg.relay
    ? createSmtpTransport({ ...cfg.relay, ehloName: cfg.hostname, env })
    : createMxTransport({ ehloName: cfg.hostname, env });

  // The queue needs the delivery object (local filing, bounces) and delivery
  // needs the queue (forwarding), so wire them through a late-bound reference.
  let queue = null;
  const delivery = createInboundDelivery(store, {
    authservId: cfg.hostname,
    quotaBytes: cfg.limits.quotaBytes,
    forward: ({ mailFrom, rcptTo, raw }) => queue.enqueue({ mailFrom, rcptTo, raw }),
    autoReply: ({ mailFrom, rcptTo, raw }) => queue.enqueue({ mailFrom, rcptTo, raw }),
  });
  queue = createOutboundQueue({
    storage: createSqliteQueueStorage(cfg.db),
    transport: createLocalFirstTransport({ delivery, remote }),
    postmaster: cfg.postmaster,
    // Bounces go to local senders directly; a remote sender gets a null-sender
    // bounce through the queue, which is never bounced again.
    deliverLocal: async ({ to, raw }) => {
      if (delivery.canAccept(to)) return delivery.deliver({ mailFrom: "", rcptTo: [to], raw });
      queue.enqueue({ mailFrom: "", rcptTo: [to], raw });
    },
  });

  const app = createJmapApp({
    store,
    resolveToken,
    transport: queue.asTransport(),
    messageIdDomain: cfg.hostname,
    quotaBytes: cfg.limits.quotaBytes,
    eventStreamsPerAccount: cfg.limits.eventStreamsPerAccount,
    trustProxy: cfg.trustProxy,
    sendLimits: {
      maxRecipientsPerMessage: cfg.limits.maxRecipientsPerMessage,
      perHour: cfg.limits.sendPerHour,
      perDay: cfg.limits.sendPerDay,
    },
  });
  const http = createServer((req, res) => { app(req, res); });
  await new Promise((resolve) => http.listen(cfg.listen.http.port, cfg.listen.http.host, resolve));
  log(`JMAP on ${cfg.listen.http.host}:${http.address().port}`);

  let smtp = null;
  if (cfg.listen.smtp.enabled) {
    smtp = createInboundSmtpServer({
      canAccept: (email) => delivery.canAccept(email),
      deliver: (msg) => delivery.deliver(msg),
      hostname: cfg.hostname,
      tlsOptions,
      maxConnections: cfg.limits.smtpMaxConnections,
      maxConnectionsPerIp: cfg.limits.smtpMaxPerIp,
      connectionLimiter: cfg.limits.smtpConnectsPerMinute
        ? createRateLimiter({ capacity: cfg.limits.smtpConnectsPerMinute, refillPerSecond: cfg.limits.smtpConnectsPerMinute / 60 })
        : null,
      greylist: cfg.limits.greylist ? createGreylist() : null,
    });
    const { port } = await smtp.listen(cfg.listen.smtp.port, cfg.listen.smtp.host);
    log(`SMTP on ${cfg.listen.smtp.host}:${port}${tlsOptions ? " (STARTTLS)" : " (no TLS certificate set)"}`);
  }

  let sieve = null;
  if (cfg.listen.sieve?.enabled) {
    // The client sends its bearer token as the PLAIN password, so plaintext is
    // allowed only on a loopback address.
    if (!tlsOptions && !/^(localhost|127\.\d+\.\d+\.\d+|::1)$/.test(String(cfg.listen.sieve.host))) {
      throw new Error("ManageSieve needs MAILSERVER_TLS_CERT and MAILSERVER_TLS_KEY unless it listens on a loopback address");
    }
    sieve = createManageSieveServer({ store, authenticate: createSieveAuthenticator({ store, resolveToken }), tlsOptions });
    await sieve.listen(cfg.listen.sieve.port, cfg.listen.sieve.host);
    log(`ManageSieve on ${cfg.listen.sieve.host}:${cfg.listen.sieve.port}${tlsOptions ? " (TLS)" : " (plaintext, loopback only)"}`);
  }

  queue.start(cfg.queueIntervalMs);
  // Uploaded blobs that no email refers to are dropped after a day.
  const blobSweep = typeof store.sweepBlobs === "function"
    ? setInterval(() => {
      try {
        const n = store.sweepBlobs(Date.now() - BLOB_GRACE_MS);
        if (n) log(`swept ${n} unused upload(s)`);
      } catch (err) { log(`blob sweep failed: ${err.message}`); }
    }, 60 * 60 * 1000)
    : null;
  blobSweep?.unref();
  // Snoozed mail comes back to the inbox when its time is up (checked each minute).
  const snoozeSweep = setInterval(() => {
    try {
      const n = wakeSnoozed(store);
      if (n) log(`woke ${n} snoozed message(s)`);
    } catch (err) { log(`snooze wake failed: ${err.message}`); }
  }, 60 * 1000);
  snoozeSweep.unref();
  log(`outbound via ${cfg.relay ? `relay ${cfg.relay.host}:${cfg.relay.port}` : "direct MX"}; ${queue.size()} queued`);

  async function stop() {
    queue.stop();
    if (blobSweep) clearInterval(blobSweep);
    clearInterval(snoozeSweep);
    await Promise.all([
      new Promise((resolve) => http.close(resolve)),
      smtp?.close(),
      sieve?.close(),
    ]);
  }
  return { stop, http, smtp, sieve, queue, store };
}

const isMain = !!process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href;
if (isMain) {
  try {
    const server = await startMailServer();
    const shutdown = () => server.stop().then(() => process.exit(0));
    process.on("SIGTERM", shutdown);
    process.on("SIGINT", shutdown);
  } catch (error) {
    console.error(`[bastionary-mail] ${error.message}`); // eslint-disable-line no-console
    process.exit(1);
  }
}

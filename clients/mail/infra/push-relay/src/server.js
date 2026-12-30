// Bastionary Mail push relay: a small daemon you run next to your mail server.
//
// Your mail server (or a JMAP push bridge) calls POST /notify when a mailbox
// changes; the phone apps register their device token with POST /register.
// The relay forwards each notification to APNs (iOS) or FCM (Android).
//
// No dependencies beyond Node itself. Every route except /healthz needs
// `Authorization: Bearer $PUSH_RELAY_SECRET`, and the relay will not start
// without that secret.

import { createServer } from "node:http";
import { createHash, timingSafeEqual } from "node:crypto";
import { pathToFileURL } from "node:url";

export const MAX_BODY_BYTES = 16 * 1024;
export const MAX_DEVICES = 50_000;

const APNS_TOKEN = /^[0-9a-f]{64}$/i;
const FCM_TOKEN = /^[A-Za-z0-9_:\-]{20,4096}$/;
const ACCOUNT_ID = /^[A-Za-z0-9._@\-]{1,256}$/;

function digest(value) {
  return createHash("sha256").update(value).digest();
}

/** Constant-time check of an Authorization header against the secret. */
export function authorized(header, secret) {
  if (typeof header !== "string" || !header.startsWith("Bearer ")) return false;
  return timingSafeEqual(digest(header.slice(7)), digest(secret));
}

/** Returns an error message, or null when the registration is valid. */
export function checkRegistration(body) {
  const { token, platform, accountId } = body ?? {};
  if (platform !== "ios" && platform !== "android") return "platform must be ios or android";
  if (typeof token !== "string") return "token required";
  if (platform === "ios" ? !APNS_TOKEN.test(token) : !FCM_TOKEN.test(token)) return "bad token";
  if (typeof accountId !== "string" || !ACCOUNT_ID.test(accountId)) return "accountId required";
  return null;
}

/**
 * Builds the relay. `send` receives ({ token, platform }, payload) and
 * delivers it; the default picks APNs or FCM.
 */
export function createRelay({ secret, send, maxDevices = MAX_DEVICES } = {}) {
  if (!secret || secret.length < 32) {
    throw new Error("PUSH_RELAY_SECRET must be set to at least 32 characters");
  }
  const devices = new Map(); // token -> { platform, accountId, lastSeen }

  const routes = {
    "POST /register": (body) => {
      const problem = checkRegistration(body);
      if (problem) return [400, { error: problem }];
      if (!devices.has(body.token) && devices.size >= maxDevices) {
        return [503, { error: "device registry full" }];
      }
      devices.set(body.token, {
        platform: body.platform,
        accountId: body.accountId,
        lastSeen: Date.now(),
      });
      return [200, { ok: true }];
    },
    "POST /unregister": (body) => {
      if (typeof body?.token === "string") devices.delete(body.token);
      return [200, { ok: true }];
    },
    // Addressed to one token or one account; there is no broadcast.
    "POST /notify": async (body) => {
      const { token, accountId, payload } = body ?? {};
      if (!payload || typeof payload !== "object") return [400, { error: "payload required" }];
      let targets;
      if (typeof token === "string") {
        const meta = devices.get(token);
        targets = meta ? [{ token, ...meta }] : [];
      } else if (typeof accountId === "string") {
        targets = [...devices].filter(([, m]) => m.accountId === accountId).map(([t, m]) => ({ token: t, ...m }));
      } else {
        return [400, { error: "token or accountId required" }];
      }
      const results = await Promise.allSettled(targets.map((t) => send(t, payload)));
      return [
        200,
        {
          delivered: results.filter((r) => r.status === "fulfilled").length,
          failed: results.filter((r) => r.status === "rejected").length,
        },
      ];
    },
  };

  const server = createServer((req, res) => {
    const reply = (code, data) => {
      res.writeHead(code, { "content-type": "application/json" });
      res.end(JSON.stringify(data));
    };
    const path = (req.url ?? "/").split("?")[0];
    if (req.method === "GET" && path === "/healthz") return reply(200, { ok: true });
    if (!authorized(req.headers.authorization, secret)) return reply(401, { error: "unauthorized" });
    const route = routes[`${req.method} ${path}`];
    if (!route) return reply(404, { error: "not found" });

    const chunks = [];
    let size = 0;
    req.on("data", (chunk) => {
      size += chunk.length;
      if (size > MAX_BODY_BYTES) {
        reply(413, { error: "body too large" });
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on("end", async () => {
      if (res.writableEnded) return;
      let body;
      try {
        body = JSON.parse(Buffer.concat(chunks).toString("utf8") || "{}");
      } catch {
        return reply(400, { error: "invalid JSON" });
      }
      try {
        const [code, data] = await route(body);
        reply(code, data);
      } catch {
        reply(500, { error: "internal error" });
      }
    });
  });

  return { server, devices };
}

async function defaultSend(target, payload) {
  if (target.platform === "ios") {
    const { sendApns } = await import("./apns.js");
    return sendApns(target.token, payload);
  }
  const { sendFcm } = await import("./fcm.js");
  return sendFcm(target.token, payload);
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) {
  const port = Number(process.env.PORT ?? 8787);
  const host = process.env.HOST ?? "127.0.0.1";
  const { server } = createRelay({ secret: process.env.PUSH_RELAY_SECRET, send: defaultSend });
  server.listen(port, host, () => console.log(`push-relay listening on ${host}:${port}`));
}

// Bastionary Mail: the JMAP HTTP surface (RFC 8620 session and API, RFC 8621 mail).
//
// createJmapApp({ store, resolveToken, transport, messageIdDomain }) returns a Node
// request handler that serves:
//   GET  /healthz                 liveness (no auth)
//   GET  /.well-known/jmap        the JMAP session resource (auth)
//   POST /jmap/api                the JMAP method endpoint (auth)
//   GET  /jmap/download/...       blob download (auth)
//   POST /jmap/upload/{accountId} blob upload for attachments (auth)
//   GET  /jmap/eventsource        push of state changes, text/event-stream (auth)
//   /.well-known/caldav, /dav/... CalDAV calendar sync (Basic app password or Bearer)
// Auth is a Bearer token, resolved to an account by the injected resolveToken
// (in production, the OIDC verifier in auth/jwtResolver.mjs).
//
// The production entrypoint, which wires the durable store, sign-in, SMTP and the
// delivery queue, is src/main.mjs. Running this file directly starts a dev server.

import { createServer } from "node:http";
import { pathToFileURL } from "node:url";
import { createHandlers } from "./jmap/handlers.mjs";
import { dispatch } from "./jmap/dispatch.mjs";
import { createCalDav } from "./dav/caldav.mjs";
import { createAppPassword, publicAppPassword } from "./auth/appPassword.mjs";
import { resolveBlob } from "./jmap/blob.mjs";
import { sessionDoc, API_PATH, MAX_BODY_BYTES, MAX_CALLS_IN_REQUEST } from "./session.mjs";
import { cleanMediaType } from "./store/blobs.mjs";
import { wouldExceedQuota, noteUsage } from "./store/quota.mjs";

// Data types the event source reports (RFC 8620 §7.3 StateChange).
const PUSH_TYPES = ["Mailbox", "Email", "Thread", "EmailSubmission"];

function send(res, status, body, extraHeaders = {}) {
  const payload = JSON.stringify(body);
  res.writeHead(status, {
    "Content-Type": "application/json",
    "Cache-Control": "no-store",
    "Content-Length": Buffer.byteLength(payload),
    ...extraHeaders,
  });
  res.end(payload);
}

function bearer(req) {
  const h = req.headers["authorization"];
  if (typeof h !== "string" || !h.startsWith("Bearer ")) return null;
  return h.slice("Bearer ".length).trim() || null;
}

// Is the TCP peer a proxy whose X-Forwarded-* headers we believe? "loopback"
// (the default) trusts only a reverse proxy on the same host; "all" trusts any
// peer (only behind a private network); "none" never trusts the headers.
export function trustsForwardedHeaders(trustProxy, remoteAddress) {
  if (trustProxy === "all") return true;
  if (trustProxy !== "loopback") return false;
  const ip = String(remoteAddress ?? "").replace(/^::ffff:/i, "");
  return ip === "::1" || /^127\./.test(ip);
}

// Build the absolute base URL for this request. Proxy headers are honoured only
// from a trusted proxy, so a client cannot make the session document point its
// API, upload and download URLs at a host of the client's choosing.
function baseUrl(req, trustProxy) {
  const trusted = trustsForwardedHeaders(trustProxy, req.socket?.remoteAddress);
  const first = (v) => String(v ?? "").split(",")[0].trim();
  const proto = (trusted && first(req.headers["x-forwarded-proto"])) || (req.socket?.encrypted ? "https" : "http");
  const host = (trusted && first(req.headers["x-forwarded-host"])) || req.headers["host"] || "localhost";
  return `${proto}://${host}`;
}

// A Content-Disposition value safe for any file name: an ASCII fallback plus the
// RFC 6266 / 5987 UTF-8 form when the name is not plain ASCII.
function contentDisposition(name) {
  const clean = String(name ?? "").replace(/[\x00-\x1f\x7f"\/]+/g, "_").slice(0, 200) || "download";
  const ascii = clean.replace(/[^\x20-\x7e]+/g, "_");
  if (ascii === clean) return `attachment; filename="${ascii}"`;
  return `attachment; filename="${ascii}"; filename*=UTF-8''${encodeURIComponent(clean)}`;
}

function readBytes(req) {
  return new Promise((resolve, reject) => {
    let size = 0;
    const chunks = [];
    req.on("data", (c) => {
      size += c.length;
      if (size > MAX_BODY_BYTES) {
        reject(Object.assign(new Error("request too large"), { statusCode: 413 }));
        req.destroy();
        return;
      }
      chunks.push(c);
    });
    req.on("end", () => resolve(Buffer.concat(chunks)));
    req.on("error", reject);
  });
}

const readBody = async (req) => (await readBytes(req)).toString("utf8");

export function createJmapApp({
  store,
  resolveToken,
  transport = null,
  messageIdDomain,
  pushPollMs = 2000,
  quotaBytes = 0, // per-account storage cap in bytes; 0 = no cap
  eventStreamsPerAccount = 8, // open push streams one account may hold; 0 = no cap
  trustProxy = "loopback", // whose X-Forwarded-* headers to believe: none | loopback | all
  sendLimits = null, // outbound caps, see jmap/methods/submission.mjs
}) {
  const handlers = createHandlers(store, { transport, messageIdDomain, quotaBytes, sendLimits });
  const submission = !!transport; // only advertise send when a transport is wired
  const openStreams = new Map(); // accountId -> open event-source streams
  // The client address for sign-in limits: the proxy's X-Forwarded-For only when trusted.
  const clientIp = (req) => {
    const peer = req.socket?.remoteAddress ?? "";
    if (!trustsForwardedHeaders(trustProxy, peer)) return peer;
    return String(req.headers["x-forwarded-for"] ?? "").split(",")[0].trim() || peer;
  };
  const caldav = createCalDav({ store, resolveToken, clientIp });

  return async function handle(req, res) {
    let url;
    try {
      url = new URL(req.url ?? "/", "http://localhost");
    } catch {
      return send(res, 400, { type: "urn:ietf:params:jmap:error:notRequest", status: 400 });
    }
    const path = url.pathname;

    if (path === "/healthz" || path === "/health") {
      return send(res, 200, { status: "ok", operational: true });
    }

    // CalDAV signs in on its own (app passwords over Basic, for phones and desktop apps).
    if (await caldav(req, res, path)) return;

    // Everything below requires a valid bearer token.
    const token = bearer(req);
    let accountId = null;
    if (token) {
      try {
        accountId = await resolveToken(token);
      } catch {
        // The sign-in provider is unreachable or answered badly: a temporary
        // failure, never a crash of the request handler.
        return send(res, 503, { type: "urn:ietf:params:jmap:error:serverUnavailable", status: 503 }, { "Retry-After": "30" });
      }
    }
    if (!accountId) {
      return send(res, 401, { type: "urn:ietf:params:jmap:error:unauthorized", status: 401 }, {
        "WWW-Authenticate": 'Bearer realm="bastionary-mail"',
      });
    }

    // App passwords: one per phone or desktop calendar app, shown once, revocable.
    if (path === "/account/app-passwords") {
      if (req.method === "GET") {
        return send(res, 200, { list: store.listAppPasswords(accountId).map(publicAppPassword) });
      }
      if (req.method === "POST") {
        let label = "";
        try {
          label = JSON.parse((await readBody(req)) || "{}")?.label ?? "";
        } catch (err) {
          return send(res, err?.statusCode ?? 400, { error: "bad request" });
        }
        try {
          return send(res, 201, createAppPassword(store, accountId, label));
        } catch (err) {
          if (/^limit/.test(err?.message)) return send(res, 409, { error: "too many app passwords" });
          throw err;
        }
      }
      return send(res, 405, { error: "method not allowed" }, { Allow: "GET, POST" });
    }
    if (path.startsWith("/account/app-passwords/") && req.method === "DELETE") {
      let id;
      try {
        id = decodeURIComponent(path.slice("/account/app-passwords/".length));
      } catch {
        return send(res, 400, { error: "bad id" });
      }
      const gone = store.deleteAppPassword(accountId, id);
      caldav.forgetSignIns(); // a revoked password stops working at once, not after the cache
      return gone ? send(res, 200, { removed: id }) : send(res, 404, { error: "not found" });
    }

    if (path === "/.well-known/jmap" && req.method === "GET") {
      return send(res, 200, sessionDoc(store, accountId, baseUrl(req, trustProxy), { submission }));
    }

    if (path === API_PATH && req.method === "POST") {
      let request;
      try {
        request = JSON.parse(await readBody(req));
      } catch (err) {
        const status = err?.statusCode ?? 400;
        return send(res, status, { type: "urn:ietf:params:jmap:error:notRequest", status });
      }
      // RFC 8620 §3.6.1: too many calls is a request-level limit error.
      if (Array.isArray(request?.methodCalls) && request.methodCalls.length > MAX_CALLS_IN_REQUEST) {
        return send(res, 400, { type: "urn:ietf:params:jmap:error:limit", limit: "maxCallsInRequest", status: 400 });
      }
      // ctx.accountId scopes the batch to the authenticated account; handlers reject
      // an args.accountId that isn't this account (defense in depth) via the store.
      const result = await dispatch(request, handlers, { accountId });
      return send(res, 200, result);
    }

    if (path.startsWith("/jmap/upload/") && req.method === "POST") {
      // uploadUrl is /jmap/upload/{accountId} (JMAP §6.1). As with downloads, a
      // foreign path accountId is rejected before anything is stored.
      let pathAccountId;
      try {
        pathAccountId = decodeURIComponent(path.slice("/jmap/upload/".length).replace(/\/+$/, ""));
      } catch {
        return send(res, 400, { type: "urn:ietf:params:jmap:error:notRequest", status: 400 });
      }
      if (pathAccountId !== accountId || typeof store.putBlob !== "function") {
        return send(res, 404, { type: "urn:ietf:params:jmap:error:notFound", status: 404 });
      }
      const declared = Number(req.headers["content-length"]);
      if (Number.isFinite(declared) && declared > MAX_BODY_BYTES) {
        return send(res, 413, { type: "urn:ietf:params:jmap:error:limit", limit: "maxSizeUpload", status: 413 });
      }
      let bytes;
      try {
        bytes = await readBytes(req);
      } catch (err) {
        const status = err?.statusCode ?? 400;
        return send(res, status, { type: status === 413 ? "urn:ietf:params:jmap:error:limit" : "urn:ietf:params:jmap:error:notRequest", status });
      }
      if (wouldExceedQuota(store, accountId, quotaBytes, bytes.length)) {
        return send(res, 413, { type: "urn:ietf:params:jmap:error:limit", limit: "overQuota", status: 413,
          detail: "The account is over its storage quota." });
      }
      const blob = store.putBlob(accountId, { bytes, type: cleanMediaType(req.headers["content-type"]) });
      noteUsage(store, accountId, blob.size);
      return send(res, 201, { accountId, blobId: blob.blobId, type: blob.type, size: blob.size });
    }

    if (path === "/jmap/eventsource" && req.method === "GET") {
      // RFC 8620 §7.3. The server polls the account's states and sends a
      // StateChange event whenever one moves. ping (seconds) sends a keep-alive;
      // closeafter=state ends the stream after the first change.
      const wanted = String(url.searchParams.get("types") ?? "*");
      const types = wanted === "*" || wanted === "" ? PUSH_TYPES : PUSH_TYPES.filter((t) => wanted.split(",").includes(t));
      const closeAfterState = url.searchParams.get("closeafter") === "state";
      const ping = Math.min(Math.max(Number(url.searchParams.get("ping")) || 0, 0), 3600);
      const snapshot = () => Object.fromEntries(types.map((t) => [t, store.stateOf(accountId, t)]));
      // Each stream holds a timer and a socket: cap them per account.
      const open = openStreams.get(accountId) ?? 0;
      if (eventStreamsPerAccount && open >= eventStreamsPerAccount) {
        return send(res, 429, { type: "urn:ietf:params:jmap:error:limit", limit: "eventStreams", status: 429 }, { "Retry-After": "30" });
      }
      openStreams.set(accountId, open + 1);
      let released = false;
      const release = () => {
        if (released) return;
        released = true;
        const n = (openStreams.get(accountId) ?? 1) - 1;
        if (n > 0) openStreams.set(accountId, n);
        else openStreams.delete(accountId);
      };
      let last = snapshot();
      res.writeHead(200, {
        "Content-Type": "text/event-stream",
        "Cache-Control": "no-store",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no",
      });
      res.write(": connected\n\n");
      const timers = [];
      const stop = () => { for (const t of timers) clearInterval(t); timers.length = 0; release(); };
      timers.push(setInterval(() => {
        let current;
        try { current = snapshot(); } catch { stop(); res.end(); return; }
        const changed = Object.fromEntries(Object.entries(current).filter(([t, v]) => last[t] !== v));
        if (!Object.keys(changed).length) return;
        last = current;
        res.write(`event: state\ndata: ${JSON.stringify({ "@type": "StateChange", changed: { [accountId]: changed } })}\n\n`);
        if (closeAfterState) { stop(); res.end(); }
      }, pushPollMs));
      if (ping > 0) {
        timers.push(setInterval(() => res.write(`event: ping\ndata: ${JSON.stringify({ interval: ping })}\n\n`), ping * 1000));
      }
      req.on("close", stop);
      res.on("close", stop);
      return;
    }

    if (path.startsWith("/jmap/download/") && req.method === "GET") {
      // downloadUrl template is /jmap/download/{accountId}/{blobId}/{name}. The
      // segments are URL-encoded by the client (JMAP §6.2). The path accountId
      // MUST equal the token's account — a foreign accountId in the URL is an
      // IDOR attempt and is rejected before any store read (defense in depth;
      // resolveBlob is already account-scoped).
      const segments = path.split("/").slice(3); // after "", "jmap", "download"
      if (segments.length < 2) {
        return send(res, 404, { type: "urn:ietf:params:jmap:error:notFound", status: 404 });
      }
      let pathAccountId;
      let blobId;
      try {
        pathAccountId = decodeURIComponent(segments[0]);
        blobId = decodeURIComponent(segments[1]);
      } catch {
        return send(res, 400, { type: "urn:ietf:params:jmap:error:notRequest", status: 400 });
      }
      if (pathAccountId !== accountId) {
        return send(res, 404, { type: "urn:ietf:params:jmap:error:notFound", status: 404 });
      }
      const blob = resolveBlob(store, accountId, blobId);
      if (!blob) {
        return send(res, 404, { type: "urn:ietf:params:jmap:error:notFound", status: 404 });
      }
      // Filenames flow into a header; contentDisposition strips CR/LF/quote/
      // control chars and forces attachment disposition so an HTML/script body
      // can never render inline.
      let rawName = blobId;
      try { rawName = segments[2] ? decodeURIComponent(segments[2]) : blobId; } catch { /* keep blobId */ }
      res.writeHead(200, {
        "Content-Type": blob.type,
        "Content-Length": blob.bytes.length,
        "Content-Disposition": contentDisposition(rawName),
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
      });
      res.end(blob.bytes);
      return;
    }

    return send(res, 404, { type: "urn:ietf:params:jmap:error:notFound", status: 404 });
  };
}

// --- Local bootstrap (node src/server.mjs) — dev store + dev token -----------------
// Precise entrypoint check: only when THIS file is the process entry. A loose
// endsWith("server.mjs") would also match importers like realmail-server.mjs and
// wrongly boot the dev listener when they merely import createJmapApp.
const isMain = (() => {
  try {
    return import.meta.url === pathToFileURL(process.argv[1] ?? "").href;
  } catch {
    return false;
  }
})();

// Development only: an in-memory store with a demo account and a fixed token
// (dev/seed.mjs). Production starts src/main.mjs instead.
if (isMain) {
  if (process.env.NODE_ENV === "production") {
    console.error("[bastionary-mail] src/server.mjs is the dev server; run src/main.mjs in production"); // eslint-disable-line no-console
    process.exit(1);
  }
  const { createDemoStore, DEV_TOKEN } = await import("./dev/seed.mjs");
  const { store, accountId } = createDemoStore();
  const app = createJmapApp({ store, resolveToken: (t) => (t === DEV_TOKEN ? accountId : null) });
  const port = Number(process.env.PORT ?? process.env.MAILSERVER_PORT ?? 8080);
  createServer((req, res) => { app(req, res); }).listen(port, "127.0.0.1", () => {
    console.log(`[bastionary-mail] dev server on http://127.0.0.1:${port} (token ${DEV_TOKEN})`); // eslint-disable-line no-console
  });
}

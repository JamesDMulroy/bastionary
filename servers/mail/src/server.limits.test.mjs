import assert from "node:assert/strict";
import { test } from "node:test";
import { createServer } from "node:http";
import { createJmapApp, trustsForwardedHeaders } from "./server.mjs";
import { createDemoStore, DEV_TOKEN } from "./dev/seed.mjs";

async function startApp(options = {}, resolver = null) {
  const { store, accountId } = createDemoStore();
  const resolveToken = resolver ?? ((t) => (t === DEV_TOKEN ? accountId : null));
  const app = createJmapApp({ store, resolveToken, ...options });
  const server = createServer((req, res) => { app(req, res); });
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  const { port } = server.address();
  return {
    base: `http://127.0.0.1:${port}`,
    accountId,
    close: () => new Promise((r) => { server.closeAllConnections?.(); server.close(r); }),
  };
}

const auth = { Authorization: `Bearer ${DEV_TOKEN}`, "Content-Type": "application/json" };

test("more than 64 method calls in one request is refused with 400", async () => {
  const app = await startApp();
  try {
    const methodCalls = Array.from({ length: 65 }, (_, i) => ["Core/echo", {}, `c${i}`]);
    const r = await fetch(`${app.base}/jmap/api`, { method: "POST", headers: auth, body: JSON.stringify({ using: ["urn:ietf:params:jmap:core"], methodCalls }) });
    assert.equal(r.status, 400);
    assert.equal((await r.json()).limit, "maxCallsInRequest");
  } finally {
    await app.close();
  }
});

test("a sign-in provider failure gives 503 with Retry-After, not 401", async () => {
  const app = await startApp({}, async () => { throw new Error("issuer down"); });
  try {
    const r = await fetch(`${app.base}/.well-known/jmap`, { headers: auth });
    assert.equal(r.status, 503);
    assert.equal(r.headers.get("retry-after"), "30");
    await r.body?.cancel();
  } finally {
    await app.close();
  }
});

test("an upload past the quota is refused with 413", async () => {
  const app = await startApp({ quotaBytes: 1 });
  try {
    const r = await fetch(`${app.base}/jmap/upload/${app.accountId}`, { method: "POST", headers: { Authorization: auth.Authorization, "Content-Type": "text/plain" }, body: "hello" });
    assert.equal(r.status, 413);
    assert.equal((await r.json()).limit, "overQuota");
  } finally {
    await app.close();
  }
});

test("Email/set create past the quota gives overQuota", async () => {
  const app = await startApp({ quotaBytes: 1 });
  try {
    const mailboxes = await (await fetch(`${app.base}/jmap/api`, { method: "POST", headers: auth, body: JSON.stringify({ using: ["urn:ietf:params:jmap:core", "urn:ietf:params:jmap:mail"], methodCalls: [["Mailbox/get", { accountId: app.accountId }, "m"]] }) })).json();
    const mailboxId = mailboxes.methodResponses[0][1].list[0].id;
    const body = { using: ["urn:ietf:params:jmap:core", "urn:ietf:params:jmap:mail"], methodCalls: [["Email/set", { accountId: app.accountId, create: { c: {
      mailboxIds: { [mailboxId]: true }, subject: "x", from: [{ email: "a@example.com" }],
      textBody: [{ partId: "t", type: "text/plain" }], bodyValues: { t: { value: "hello" } },
    } } }, "e"]] };
    const out = await (await fetch(`${app.base}/jmap/api`, { method: "POST", headers: auth, body: JSON.stringify(body) })).json();
    assert.equal(out.methodResponses[0][1].notCreated.c.type, "overQuota");
  } finally {
    await app.close();
  }
});

test("an account past its push-stream cap gets 429", async () => {
  const app = await startApp({ eventStreamsPerAccount: 1 });
  const first = new AbortController();
  try {
    const open = await fetch(`${app.base}/jmap/eventsource?types=*&closeafter=no&ping=0`, { headers: auth, signal: first.signal });
    assert.equal(open.status, 200);
    const second = await fetch(`${app.base}/jmap/eventsource?types=*&closeafter=no&ping=0`, { headers: auth });
    assert.equal(second.status, 429);
    assert.equal((await second.json()).limit, "eventStreams");
  } finally {
    first.abort();
    await app.close();
  }
});

test("forwarded headers are believed only from the configured proxies", () => {
  assert.equal(trustsForwardedHeaders("none", "127.0.0.1"), false);
  assert.equal(trustsForwardedHeaders("loopback", "127.0.0.1"), true);
  assert.equal(trustsForwardedHeaders("loopback", "::ffff:127.0.0.1"), true);
  assert.equal(trustsForwardedHeaders("loopback", "203.0.113.9"), false);
  assert.equal(trustsForwardedHeaders("all", "203.0.113.9"), true);
});

test("with trustProxy none the session URLs ignore X-Forwarded-Host", async () => {
  const app = await startApp({ trustProxy: "none" });
  try {
    const r = await fetch(`${app.base}/.well-known/jmap`, { headers: { ...auth, "X-Forwarded-Host": "evil.example", "X-Forwarded-Proto": "https" } });
    const session = await r.json();
    assert.ok(!session.apiUrl.includes("evil.example"), session.apiUrl);
  } finally {
    await app.close();
  }
});

import { test } from "node:test";
import assert from "node:assert/strict";
import { authorized, checkRegistration, createRelay } from "../src/server.js";

const SECRET = "s".repeat(40);
const IOS = "a".repeat(64);

async function withRelay(fn, opts = {}) {
  const sent = [];
  const { server } = createRelay({ secret: SECRET, send: async (t) => sent.push(t.token), ...opts });
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  const base = `http://127.0.0.1:${server.address().port}`;
  const call = (path, body, auth = `Bearer ${SECRET}`) =>
    fetch(base + path, { method: "POST", headers: { authorization: auth, "content-type": "application/json" }, body: JSON.stringify(body) });
  try { await fn(call, sent); } finally { server.close(); }
}

test("refuses to start without a strong secret", () => {
  assert.throws(() => createRelay({ secret: "" }));
  assert.throws(() => createRelay({ secret: "short" }));
});

test("checks the bearer secret", () => {
  assert.equal(authorized(`Bearer ${SECRET}`, SECRET), true);
  assert.equal(authorized(`Bearer ${SECRET}x`, SECRET), false);
  assert.equal(authorized(undefined, SECRET), false);
});

test("validates registrations", () => {
  assert.equal(checkRegistration({ token: IOS, platform: "ios", accountId: "a@b" }), null);
  assert.ok(checkRegistration({ token: "../x", platform: "ios", accountId: "a" }));
  assert.ok(checkRegistration({ token: IOS, platform: "web", accountId: "a" }));
  assert.ok(checkRegistration({ token: IOS, platform: "ios" }));
});

test("rejects calls without the secret", () =>
  withRelay(async (call) => {
    assert.equal((await call("/register", {}, "Bearer wrong")).status, 401);
  }));

test("notifies one account only, never everyone", () =>
  withRelay(async (call, sent) => {
    assert.equal((await call("/register", { token: IOS, platform: "ios", accountId: "a" })).status, 200);
    assert.equal((await call("/register", { token: "b".repeat(64), platform: "ios", accountId: "b" })).status, 200);
    assert.equal((await call("/notify", { payload: { x: 1 } })).status, 400);
    const res = await call("/notify", { accountId: "a", payload: { x: 1 } });
    assert.deepEqual(await res.json(), { delivered: 1, failed: 0 });
    assert.deepEqual(sent, [IOS]);
  }));

test("caps the device registry", () =>
  withRelay(async (call) => {
    assert.equal((await call("/register", { token: IOS, platform: "ios", accountId: "a" })).status, 200);
    assert.equal((await call("/register", { token: "c".repeat(64), platform: "ios", accountId: "a" })).status, 503);
  }, { maxDevices: 1 }));

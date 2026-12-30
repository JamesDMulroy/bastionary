// Tests for the Bastionary access SDK. Run: node --test sdk/ts/test/
// A fake fetch records each request and answers with the server's real shapes.
import { test } from "node:test";
import assert from "node:assert/strict";
import { BastionaryClient, BastionaryError } from "../index.js";

function fake(replies) {
  const seen = [];
  const fetch = async (url, init) => {
    seen.push({ url, method: init.method, headers: init.headers, redirect: init.redirect,
                body: init.body === undefined ? undefined : JSON.parse(init.body) });
    const [status, body] = replies.shift();
    const text = typeof body === "string" ? body : JSON.stringify(body);
    return { status, ok: status >= 200 && status < 300, text: async () => text };
  };
  return { fetch, seen };
}

const ok = (data) => [200, { ok: true, command: "X", data }];

test("check unwraps the envelope and sends the API key", async () => {
  const f = fake([ok({ allowed: true, matched_by: "editor", consistency_token: "t1" })]);
  const c = new BastionaryClient("https://auth.example.test/", { apiKey: "bk_synthetic", fetch: f.fetch });
  const d = await c.check("user:1", "viewer", "doc:readme");
  assert.equal(d.allowed, true);
  const r = f.seen[0];
  assert.equal(r.url, "https://auth.example.test/api/authz/v1/check");
  assert.equal(r.method, "POST");
  assert.equal(r.headers["X-API-Key"], "bk_synthetic");
  assert.equal(r.headers["Authorization"], undefined);
  assert.equal(r.headers["Content-Type"], "application/json");
  assert.deepEqual(r.body, { subject: "user:1", action: "viewer", resource: "doc:readme", namespace: "default" });
});

test("bearer token, batch check and list objects", async () => {
  const f = fake([ok({ results: [{ allowed: true }, { allowed: false }], consistency_token: "t" }),
                  ok({ objects: ["doc:a", "doc:b"] })]);
  const c = new BastionaryClient("http://localhost:8400", { token: "jwt.synthetic", fetch: f.fetch });
  const out = await c.batchCheck([{ subject: "user:1", action: "viewer", resource: "doc:a" }]);
  assert.deepEqual(out.results.map((x) => x.allowed), [true, false]);
  assert.equal(f.seen[0].headers["Authorization"], "Bearer jwt.synthetic");
  assert.deepEqual(f.seen[0].body, { checks: [{ subject: "user:1", action: "viewer", resource: "doc:a" }] });
  assert.deepEqual(await c.listObjects("user:1", "viewer", "doc", { limit: 5 }), ["doc:a", "doc:b"]);
  assert.equal(f.seen[1].url, "http://localhost:8400/api/authz/v1/list-objects");
  assert.deepEqual(f.seen[1].body, { subject: "user:1", relation: "viewer", object_type: "doc", namespace: "default", limit: 5 });
});

test("tuple write, read and delete send the server's field names", async () => {
  const f = fake([ok({ consistency_token: "t" }), ok({ tuples: [], total: 0, next_cursor: null }), ok({ deleted: true })]);
  const c = new BastionaryClient("http://h", { fetch: f.fetch });
  await c.writeTuple({ objectType: "doc", objectId: "p", relation: "viewer", subjectType: "user",
                       subjectId: "42", expiresAt: new Date("2027-01-02T03:04:05Z") });
  assert.equal(f.seen[0].url, "http://h/api/fga/write");
  assert.deepEqual(f.seen[0].body, { object_type: "doc", object_id: "p", relation: "viewer", subject_type: "user",
                                     subject_id: "42", namespace: "default", expires_at: "2027-01-02T03:04:05.000Z" });
  await c.readTuples({ objectType: "doc", limit: 10 });
  assert.deepEqual(f.seen[1].body, { object_type: "doc", limit: 10, namespace: "default" });
  assert.equal((await c.deleteTuple({ objectType: "doc", objectId: "p", relation: "viewer",
                                       subjectType: "user", subjectId: "42" })).deleted, true);
  assert.equal(f.seen[2].url, "http://h/api/fga/delete");
});

test("model get, put and validate", async () => {
  const f = fake([ok({ dsl: "model" }), ok({ consistency_token: "t" }), ok({ valid: false, errors: ["x"] })]);
  const c = new BastionaryClient("http://h", { fetch: f.fetch });
  assert.equal((await c.getModel({ namespace: "a b" })).dsl, "model");
  assert.equal(f.seen[0].url, "http://h/api/fga/model?namespace=a%20b");
  assert.equal(f.seen[0].method, "GET");
  assert.equal(f.seen[0].body, undefined);
  await c.putModel("model", { notes: "n" });
  assert.equal(f.seen[1].method, "PUT");
  assert.deepEqual(f.seen[1].body, { dsl: "model", namespace: "default", notes: "n" });
  assert.equal((await c.validateModel("model")).valid, false);
  assert.equal(f.seen[2].url, "http://h/api/fga/model/validate");
});

test("errors carry status, code and message for all three server shapes", async () => {
  const f = fake([
    [403, { ok: false, command: "", error: { code: "forbidden", message: "no" } }],
    [403, { detail: "Permission required: sys.admin" }],
    [422, { detail: "Request validation failed", errors: [{ field: "body.namespace", error: "string_too_long" }] }],
    [502, "<html>bad gateway</html>"],
    [200, { ok: false, command: "", error: { code: "conflict", message: "stale" } }],
    [200, { ok: false }],
  ]);
  const c = new BastionaryClient("http://h", { apiKey: "bk_secret_value", fetch: f.fetch });
  const expect = async (status, code, message) => {
    const e = await c.check("user:1", "viewer", "doc:a").then(() => null, (x) => x);
    assert.ok(e instanceof BastionaryError);
    assert.ok(e instanceof Error);
    assert.equal(e.status, status);
    assert.equal(e.code, code);
    if (message) assert.equal(e.message, message);
    assert.ok(!String(e).includes("bk_secret_value"));
    return e;
  };
  await expect(403, "forbidden", "no");
  await expect(403, "http_403", "Permission required: sys.admin");
  const v = await expect(422, "validation_error", "Request validation failed");
  assert.equal(v.errors[0].field, "body.namespace");
  await expect(502, "bad_response");
  await expect(200, "conflict", "stale");
  await expect(200, "http_200", "request failed");
  assert.ok(f.seen.every((r) => r.redirect === "error"));
});

test("constructor rejects bad base URLs and two credentials", () => {
  assert.throws(() => new BastionaryClient("file:///etc/passwd", { fetch: () => {} }), TypeError);
  assert.throws(() => new BastionaryClient("http://h", { apiKey: "a", token: "b", fetch: () => {} }), TypeError);
});

test("network failures and timeouts become BastionaryError with status 0", async () => {
  const cases = [
    [new TypeError("fetch failed"), "network_error"],
    [Object.assign(new Error("t"), { name: "TimeoutError" }), "timeout"],
    [Object.assign(new Error("a"), { name: "AbortError" }), "timeout"],
  ];
  for (const [err, code] of cases) {
    const c = new BastionaryClient("https://auth.example.test", { apiKey: "bk_secret_value", fetch: async () => { throw err; } });
    const e = await c.check("user:1", "viewer", "doc:a").then(() => null, (x) => x);
    assert.ok(e instanceof BastionaryError);
    assert.equal(e.status, 0);
    assert.equal(e.code, code);
    assert.equal(e.cause, err);
    assert.ok(!String(e).includes("bk_secret_value"));
  }
});

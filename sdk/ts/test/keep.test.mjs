// Tests for the Keep client in the Bastionary SDK (Keep piece 10). Run: node --test sdk/ts/test/
// A fake fetch records each request and answers with the Keep routes' real shapes.
import { test } from "node:test";
import assert from "node:assert/strict";
import { KeepClient, BastionaryError } from "../index.js";

function fake(replies) {
  const seen = [];
  const fetch = async (url, init) => {
    seen.push({ url, method: init.method, headers: init.headers, redirect: init.redirect, body: init.body });
    const [status, body] = replies.shift();
    const bytes = body instanceof Uint8Array ? body : new TextEncoder().encode(typeof body === "string" ? body : JSON.stringify(body));
    return {
      status, ok: status >= 200 && status < 300,
      text: async () => new TextDecoder().decode(bytes),
      arrayBuffer: async () => bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength),
    };
  };
  return { fetch, seen };
}

const base = "https://app.example.test";

test("putObject sends raw bytes, the object type and the token, and refuses redirects", async () => {
  const f = fake([[200, { ok: true, bucket: "photos", key: "2026/cat one.png", size: 3 }]]);
  const c = new KeepClient(base + "/", { token: "synthetic-token", fetch: f.fetch });
  const r = await c.putObject("photos", "2026/cat one.png", new Uint8Array([1, 2, 3]), { contentType: "image/png" });
  assert.equal(r.size, 3);
  const s = f.seen[0];
  assert.equal(s.url, `${base}/api/keep/v1/storage/photos/2026/cat%20one.png`);
  assert.equal(s.method, "PUT");
  assert.equal(s.redirect, "error");
  assert.equal(s.headers["Content-Type"], "image/png");
  assert.equal(s.headers.Authorization, "Bearer synthetic-token");
  assert.deepEqual([...s.body], [1, 2, 3]);
});

test("getObject returns bytes; errors carry the Keep code", async () => {
  const f = fake([[200, new Uint8Array([9, 8])], [404, { error: "NOT_FOUND", message: "object not found" }]]);
  const c = new KeepClient(base, { apiKey: "bk_synthetic", fetch: f.fetch });
  const data = await c.getObject("photos", "a.bin");
  assert.ok(data instanceof Uint8Array);
  assert.deepEqual([...data], [9, 8]);
  assert.equal(f.seen[0].headers["X-API-Key"], "bk_synthetic");
  await assert.rejects(c.getObject("photos", "a.bin"), (e) => e instanceof BastionaryError && e.status === 404 && e.code === "NOT_FOUND");
});

test("query values are encoded, and the tenant goes on every call", async () => {
  const f = fake([[200, { items: [], next_cursor: null }], [200, { entities: [] }]]);
  const c = new KeepClient(base, { token: "t", tenant: "org-7", fetch: f.fetch });
  await c.listKeys("photos", { prefix: "a&tenant=someone-else", limit: 5 });
  const u = new URL(f.seen[0].url);
  assert.equal(u.pathname, "/api/keep/v1/storage/photos");
  assert.equal(u.searchParams.get("prefix"), "a&tenant=someone-else");
  assert.deepEqual(u.searchParams.getAll("tenant"), ["org-7"]);
  assert.equal(u.searchParams.get("limit"), "5");
  await c.state("notes", { entityId: "e1" });
  assert.equal(new URL(f.seen[1].url).searchParams.get("tenant"), "org-7");
});

test("sync push, pull and search use JSON bodies and paths", async () => {
  const f = fake([[200, { accepted: 1, duplicates: 0 }], [200, { deltas: [], cursor: 4 }], [200, { ok: true }], [200, { hits: [] }], [200, { ok: true }]]);
  const c = new KeepClient(base, { token: "t", fetch: f.fetch });
  const delta = { id: "d1", entity_id: "e1", op: "upsert", payload: {}, client_ts: "2026-01-01T00:00:00Z" };
  assert.equal((await c.push("notes", "client-1", [delta])).accepted, 1);
  assert.deepEqual(JSON.parse(f.seen[0].body), { client_id: "client-1", deltas: [delta] });
  assert.equal(f.seen[0].url, `${base}/api/keep/v1/sync/notes/delta`);
  assert.equal(f.seen[0].headers["Content-Type"], "application/json");
  await c.pull("notes", { cursor: 2, limit: 10 });
  assert.equal(f.seen[1].url, `${base}/api/keep/v1/sync/notes/since?cursor=2&limit=10`);
  await c.index("notes", "doc 1", { title: "Green apple" });
  assert.equal(f.seen[2].url, `${base}/api/keep/v1/search/notes/doc%201`);
  assert.equal(f.seen[2].method, "PUT");
  await c.search("notes", "apple", { limit: 3 });
  assert.equal(f.seen[3].url, `${base}/api/keep/v1/search/notes?q=apple&limit=3`);
  assert.equal(await c.unindex("notes", "doc 1"), undefined);
  assert.equal(f.seen[4].method, "DELETE");
});

test("names that could leave the bucket are refused before any request", async () => {
  const f = fake([]);
  const c = new KeepClient(base, { token: "t", fetch: f.fetch });
  await assert.rejects(c.putObject("photos/../x", "k", new Uint8Array()), TypeError);
  await assert.rejects(c.getObject("photos", "../x/k"), TypeError);
  await assert.rejects(c.getObject("photos", "a/./k"), TypeError);
  await assert.rejects(c.getObject("photos", 42), TypeError);
  assert.equal(f.seen.length, 0);
});

test("constructor refuses a bad URL and both credentials", () => {
  assert.throws(() => new KeepClient("ftp://x"), TypeError);
  assert.throws(() => new KeepClient(base, { apiKey: "a", token: "b" }), TypeError);
});

test("share, shares and unshare use /shares and never send a tenant", async () => {
  const share = { kind: "bucket", name: "photos", user_id: "friend-1", relation: "read" };
  const f = fake([[200, share], [200, { items: [share], next_cursor: null }], [200, { deleted: true }],
                  [200, { kind: "all", name: null, user_id: "friend-1", relation: "write" }], [200, { deleted: false }]]);
  const c = new KeepClient(base, { token: "t", tenant: "someone-else", fetch: f.fetch });
  assert.deepEqual(await c.share("bucket", "photos", "friend-1", "read"), share);
  assert.equal(f.seen[0].url, `${base}/api/keep/v1/shares`);
  assert.equal(f.seen[0].method, "POST");
  assert.deepEqual(JSON.parse(f.seen[0].body), share);
  assert.deepEqual((await c.shares({ limit: 10 })).items, [share]);
  assert.equal(f.seen[1].url, `${base}/api/keep/v1/shares?limit=10`);
  assert.deepEqual(await c.unshare("bucket", "photos", "friend-1", "read"), { deleted: true });
  assert.equal(f.seen[2].url, `${base}/api/keep/v1/shares?kind=bucket&name=photos&user_id=friend-1&relation=read`);
  assert.equal(f.seen[2].method, "DELETE");
  await c.share("all", null, "friend-1", "write");
  assert.deepEqual(JSON.parse(f.seen[3].body), { kind: "all", name: null, user_id: "friend-1", relation: "write" });
  await c.unshare("all", null, "friend-1", "write");
  assert.equal(f.seen[4].url, `${base}/api/keep/v1/shares?kind=all&user_id=friend-1&relation=write`);
});

test("share errors carry the Keep code", async () => {
  const f = fake([[400, { error: "BAD_REQUEST", message: "cannot share with yourself", field: "user_id" }]]);
  const c = new KeepClient(base, { token: "t", fetch: f.fetch });
  await assert.rejects(c.share("bucket", "photos", "me", "read"),
    (e) => e instanceof BastionaryError && e.status === 400 && e.code === "BAD_REQUEST");
});

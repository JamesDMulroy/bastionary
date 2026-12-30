import { test } from "node:test";
import assert from "node:assert/strict";
import { createMemoryStore } from "../store/memoryStore.mjs";
import {
  generateAppPassword,
  normalizeAppPassword,
  hashAppPassword,
  verifyAppPasswordHash,
  createAppPassword,
  verifyAppPassword,
  parseBasicAuth,
  publicAppPassword,
  MAX_APP_PASSWORDS,
} from "./appPassword.mjs";

function setup() {
  const store = createMemoryStore();
  store.createAccount({ id: "a1", email: "ann@example.test" });
  store.createAccount({ id: "a2", email: "bob@example.test" });
  return store;
}

test("generated secrets are 24 readable characters in groups of four", () => {
  const seen = new Set();
  for (let i = 0; i < 50; i++) {
    const s = generateAppPassword();
    assert.match(s, /^([a-hjkmnp-z2-9]{4} ){5}[a-hjkmnp-z2-9]{4}$/);
    seen.add(s);
  }
  assert.equal(seen.size, 50);
});

test("normalize strips spaces and case", () => {
  assert.equal(normalizeAppPassword(" AbCd efgh\tJKMN "), "abcdefghjkmn");
});

test("hash verifies only the same secret, and salts differ", () => {
  const h1 = hashAppPassword("abcdabcdabcdabcdabcdabcd");
  const h2 = hashAppPassword("abcdabcdabcdabcdabcdabcd");
  assert.notEqual(h1, h2);
  assert.ok(h1.startsWith("scrypt$"));
  assert.equal(verifyAppPasswordHash("abcdabcdabcdabcdabcdabcd", h1), true);
  assert.equal(verifyAppPasswordHash("abcdabcdabcdabcdabcdabce", h1), false);
  assert.equal(verifyAppPasswordHash("abcdabcdabcdabcdabcdabcd", "garbage"), false);
});

test("create returns the secret once; the store keeps only the hash", () => {
  const store = setup();
  const made = createAppPassword(store, "a1", "Thunderbird");
  assert.equal(made.label, "Thunderbird");
  assert.ok(made.secret);
  const [rec] = store.listAppPasswords("a1");
  assert.ok(!rec.hash.includes(normalizeAppPassword(made.secret)));
  const pub = publicAppPassword(rec);
  assert.equal(pub.hash, undefined);
  assert.equal(pub.id, made.id);
});

test("labels are cleaned and defaulted", () => {
  const store = setup();
  assert.equal(createAppPassword(store, "a1", "").label, "App");
  assert.equal(createAppPassword(store, "a1", "a\u0000b\nc").label.includes("\n"), false);
  assert.ok(createAppPassword(store, "a1", "x".repeat(500)).label.length <= 64);
});

test("verify accepts the right secret typed with spaces or caps, rejects the rest", () => {
  const store = setup();
  const made = createAppPassword(store, "a1", "Phone");
  assert.equal(verifyAppPassword(store, "ann@example.test", made.secret), "a1");
  assert.equal(verifyAppPassword(store, "ANN@example.test", made.secret.toUpperCase()), "a1");
  assert.equal(verifyAppPassword(store, "ann@example.test", made.secret.replace(/ /g, "")), "a1");
  assert.equal(store.listAppPasswords("a1")[0].lastUsedAt > 0, true);
  // Wrong account, wrong secret, unknown user, empty, wrong length.
  assert.equal(verifyAppPassword(store, "bob@example.test", made.secret), null);
  assert.equal(verifyAppPassword(store, "ann@example.test", generateAppPassword()), null);
  assert.equal(verifyAppPassword(store, "nobody@example.test", made.secret), null);
  assert.equal(verifyAppPassword(store, "ann@example.test", ""), null);
  assert.equal(verifyAppPassword(store, "ann@example.test", "short"), null);
});

test("a deleted app password stops working", () => {
  const store = setup();
  const made = createAppPassword(store, "a1", "Laptop");
  assert.equal(store.deleteAppPassword("a1", made.id), true);
  assert.equal(verifyAppPassword(store, "ann@example.test", made.secret), null);
});

test("the per-account limit is enforced", () => {
  const store = setup();
  for (let i = 0; i < MAX_APP_PASSWORDS; i++) createAppPassword(store, "a1", `d${i}`);
  assert.throws(() => createAppPassword(store, "a1", "one too many"));
  assert.ok(createAppPassword(store, "a2", "other account still fine"));
});

test("parseBasicAuth", () => {
  const h = "Basic " + Buffer.from("ann@example.test:ab cd:ef").toString("base64");
  assert.deepEqual(parseBasicAuth(h), { user: "ann@example.test", pass: "ab cd:ef" });
  assert.equal(parseBasicAuth("Bearer x"), null);
  assert.equal(parseBasicAuth("Basic " + Buffer.from("nocolon").toString("base64")), null);
  assert.equal(parseBasicAuth(undefined), null);
});

import assert from "node:assert/strict";
import { generateKeyPairSync, sign as cryptoSign } from "node:crypto";
import { test } from "node:test";
import { createSigner } from "../dev/mockIdp.mjs";
import { createMemoryStore } from "../store/memoryStore.mjs";
import { createJwtResolver } from "./jwtResolver.mjs";

const ISSUER = "https://id.example.test";
const AUD = "bastionary-mail";
const T0 = Date.parse("2026-07-06T12:00:00Z");
const quiet = { warn() {} };

const b64 = (obj) => Buffer.from(JSON.stringify(obj)).toString("base64url");

// Mint a token with any algorithm and claims.
function mint({ alg, kid, privateKey, claims }) {
  const header = { alg, typ: "JWT", ...(kid ? { kid } : {}) };
  const input = `${b64(header)}.${b64(claims)}`;
  const data = Buffer.from(input);
  let sig;
  if (alg === "RS256") sig = cryptoSign("sha256", data, privateKey);
  else if (alg === "ES256") sig = cryptoSign("sha256", data, { key: privateKey, dsaEncoding: "ieee-p1363" });
  else sig = cryptoSign(null, data, privateKey);
  return `${input}.${sig.toString("base64url")}`;
}

const baseClaims = (extra = {}) => ({
  iss: ISSUER,
  aud: AUD,
  sub: "user-1",
  iat: Math.floor(T0 / 1000) - 60,
  exp: Math.floor(T0 / 1000) + 3600,
  ...extra,
});

function keyPair(alg) {
  if (alg === "RS256") return generateKeyPairSync("rsa", { modulusLength: 2048 });
  if (alg === "ES256") return generateKeyPairSync("ec", { namedCurve: "P-256" });
  return generateKeyPairSync("ed25519");
}

function jwksFetch(state) {
  return async (url) => {
    state.calls.push(url);
    return { ok: true, status: 200, json: async () => ({ keys: state.keys }) };
  };
}

function storeWithAccount({ email = "ana@mail.example.test", oidcSubject = null } = {}) {
  const store = createMemoryStore();
  const account = store.createAccount({ email, oidcSubject });
  return { store, account };
}

test("a fixed-key RS256 token resolves to the account keyed on its sub", async () => {
  const signer = createSigner({ issuer: ISSUER, audience: AUD });
  const { store, account } = storeWithAccount({ oidcSubject: "demo" });
  const resolve = createJwtResolver({
    publicKey: signer.publicKeyPem, issuer: ISSUER, audience: AUD, store, now: () => T0, logger: quiet,
    fetch: async () => ({ ok: false, status: 404, json: async () => ({}) }),
  });
  assert.equal(await resolve(signer.mintToken({ sub: "demo", iatMs: T0 - 60_000 })), account.id);
  assert.equal(await resolve(signer.mintToken({ sub: "stranger", iatMs: T0 - 60_000 })), null);
});

for (const alg of ["RS256", "ES256", "EdDSA"]) {
  test(`${alg} tokens verify against the issuer JWKS, selected by kid`, async () => {
    const { publicKey, privateKey } = keyPair(alg);
    const other = keyPair(alg);
    const state = {
      calls: [],
      keys: [
        { ...other.publicKey.export({ format: "jwk" }), kid: "old", use: "sig" },
        { ...publicKey.export({ format: "jwk" }), kid: "k1", use: "sig", alg },
      ],
    };
    const { store, account } = storeWithAccount({ oidcSubject: "user-1" });
    const resolve = createJwtResolver({ issuer: ISSUER, audience: AUD, store, fetch: jwksFetch(state), now: () => T0, logger: quiet });
    assert.equal(await resolve(mint({ alg, kid: "k1", privateKey, claims: baseClaims() })), account.id);
    assert.deepEqual(state.calls, [`${ISSUER}/.well-known/jwks.json`]);
    // Signed by the right key type but a key the issuer never published.
    assert.equal(await resolve(mint({ alg, kid: "k1", privateKey: keyPair(alg).privateKey, claims: baseClaims() })), null);
  });
}

test("an unknown kid triggers one JWKS refresh (key rotation without restart)", async () => {
  const first = keyPair("RS256");
  const second = keyPair("RS256");
  const state = { calls: [], keys: [{ ...first.publicKey.export({ format: "jwk" }), kid: "a" }] };
  let t = T0;
  const { store, account } = storeWithAccount({ oidcSubject: "user-1" });
  const resolve = createJwtResolver({ issuer: ISSUER, audience: AUD, store, fetch: jwksFetch(state), now: () => t, logger: quiet });
  assert.equal(await resolve(mint({ alg: "RS256", kid: "a", privateKey: first.privateKey, claims: baseClaims() })), account.id);
  state.keys.push({ ...second.publicKey.export({ format: "jwk" }), kid: "b" });
  t += 61_000;
  assert.equal(await resolve(mint({ alg: "RS256", kid: "b", privateKey: second.privateKey, claims: baseClaims() })), account.id);
  assert.equal(state.calls.length, 2);
});

test("bad tokens are refused: alg none, HS256, key/alg mismatch, tampering", async () => {
  const { publicKey, privateKey } = keyPair("RS256");
  const ec = keyPair("ES256");
  const state = { calls: [], keys: [{ ...publicKey.export({ format: "jwk" }), kid: "k1" }, { ...ec.publicKey.export({ format: "jwk" }), kid: "e1" }] };
  const { store } = storeWithAccount({ oidcSubject: "user-1" });
  const resolve = createJwtResolver({ issuer: ISSUER, audience: AUD, store, fetch: jwksFetch(state), now: () => T0, logger: quiet });
  assert.equal(await resolve(`${b64({ alg: "none" })}.${b64(baseClaims())}.`), null);
  assert.equal(await resolve(`${b64({ alg: "HS256", kid: "k1" })}.${b64(baseClaims())}.c2ln`), null);
  // RS256 header pointed at the EC key id.
  assert.equal(await resolve(mint({ alg: "RS256", kid: "e1", privateKey, claims: baseClaims() })), null);
  const good = mint({ alg: "RS256", kid: "k1", privateKey, claims: baseClaims() });
  const [h, , s] = good.split(".");
  assert.equal(await resolve(`${h}.${b64(baseClaims({ sub: "someone-else" }))}.${s}`), null);
  assert.equal(await resolve("not-a-token"), null);
  assert.equal(await resolve(undefined), null);
});

test("claims are checked: issuer, audience, exp required, nbf honoured", async () => {
  const { publicKey, privateKey } = keyPair("EdDSA");
  const { store, account } = storeWithAccount({ oidcSubject: "user-1" });
  const resolve = createJwtResolver({ publicKey, issuer: ISSUER, audience: AUD, store, now: () => T0 });
  const tok = (claims) => mint({ alg: "EdDSA", privateKey, claims });
  assert.equal(await resolve(tok(baseClaims({ aud: ["other", AUD] }))), account.id);
  assert.equal(await resolve(tok(baseClaims({ iss: "https://evil.example.test" }))), null);
  assert.equal(await resolve(tok(baseClaims({ aud: "other" }))), null);
  assert.equal(await resolve(tok(baseClaims({ exp: Math.floor(T0 / 1000) - 3600 }))), null);
  const { exp, ...noExp } = baseClaims();
  assert.equal(await resolve(tok(noExp)), null);
  assert.equal(await resolve(tok(baseClaims({ nbf: Math.floor(T0 / 1000) + 600 }))), null);
  assert.equal(await resolve(tok(baseClaims({ sub: "" }))), null);
});

test("first sign-in binds a provisioned account only with a verified email", async () => {
  const { publicKey, privateKey } = keyPair("RS256");
  const { store, account } = storeWithAccount({ email: "Ana@mail.example.test" });
  const resolve = createJwtResolver({ publicKey, issuer: ISSUER, audience: AUD, store, now: () => T0 });
  const tok = (claims) => mint({ alg: "RS256", privateKey, claims: baseClaims(claims) });
  assert.equal(await resolve(tok({ sub: "s-1", email: "ana@mail.example.test", email_verified: false })), null);
  assert.equal(await resolve(tok({ sub: "s-1", email: "ana@mail.example.test" })), null);
  assert.equal(store.getAccount(account.id).oidcSubject, null);
  assert.equal(await resolve(tok({ sub: "s-1", email: "ana@mail.example.test", email_verified: true })), account.id);
  assert.equal(store.getAccount(account.id).oidcSubject, "s-1");
  // Once claimed, a different subject with the same verified email is refused.
  assert.equal(await resolve(tok({ sub: "s-2", email: "ana@mail.example.test", email_verified: true })), null);
  assert.equal(await resolve(tok({ sub: "s-1" })), account.id);
});

test("auto-provisioning creates accounts only for listed domains", async () => {
  const { publicKey, privateKey } = keyPair("RS256");
  const store = createMemoryStore();
  const resolve = createJwtResolver({
    publicKey, issuer: ISSUER, audience: AUD, store, now: () => T0, autoProvisionDomains: ["Mail.Example.test"],
  });
  const tok = (claims) => mint({ alg: "RS256", privateKey, claims: baseClaims(claims) });
  assert.equal(await resolve(tok({ sub: "x", email: "x@elsewhere.test", email_verified: true })), null);
  assert.equal(await resolve(tok({ sub: "n", email: "new@mail.example.test", email_verified: false })), null);
  const id = await resolve(tok({ sub: "n", email: "new@mail.example.test", email_verified: true, name: "New Person" }));
  assert.ok(id);
  assert.equal(store.getAccountBySubject("n").id, id);
  assert.ok(store.mailboxByRole(id, "inbox"));
});

test("an unreachable JWKS fails closed", async () => {
  const { store } = storeWithAccount({ oidcSubject: "user-1" });
  const { privateKey } = keyPair("RS256");
  const resolve = createJwtResolver({
    issuer: ISSUER, audience: AUD, store, now: () => T0, logger: quiet,
    fetch: async () => { throw new Error("offline"); },
  });
  assert.equal(await resolve(mint({ alg: "RS256", kid: "k1", privateKey, claims: baseClaims() })), null);
});

test("any listed audience is accepted (one client id per app)", async () => {
  const { publicKey, privateKey } = keyPair("RS256");
  const { store, account } = storeWithAccount({ oidcSubject: "user-1" });
  const resolve = createJwtResolver({ publicKey, issuer: ISSUER, audience: ["web-client", "mobile-client"], store, now: () => T0 });
  const tok = (aud) => mint({ alg: "RS256", privateKey, claims: baseClaims({ aud }) });
  assert.equal(await resolve(tok("web-client")), account.id);
  assert.equal(await resolve(tok("mobile-client")), account.id);
  assert.equal(await resolve(tok(["other", "mobile-client"])), account.id);
  assert.equal(await resolve(tok("someone-else")), null);
});

// Bastionary's access tokens carry sub, aud and scope, but no email.
function userinfoFetch(state) {
  return async (url, init = {}) => {
    state.calls.push(url);
    if (url.endsWith("/.well-known/openid-configuration")) {
      return { ok: true, status: 200, json: async () => ({ userinfo_endpoint: `${ISSUER}/oidc/userinfo` }) };
    }
    if (url === `${ISSUER}/oidc/userinfo`) {
      const info = state.users[init.headers?.authorization ?? ""];
      return info ? { ok: true, status: 200, json: async () => info } : { ok: false, status: 401, json: async () => ({}) };
    }
    return { ok: false, status: 404, json: async () => ({}) };
  };
}

test("a first-time user with no email in the token is looked up at userinfo", async () => {
  const { publicKey, privateKey } = keyPair("RS256");
  const store = createMemoryStore();
  const state = { calls: [], users: {} };
  const resolve = createJwtResolver({
    publicKey, issuer: ISSUER, audience: AUD, store, now: () => T0, logger: quiet,
    autoProvisionDomains: ["mail.example.test"], fetch: userinfoFetch(state),
  });
  const tok = (sub) => mint({ alg: "RS256", privateKey, claims: baseClaims({ sub, scope: "openid email" }) });

  const good = tok("u-1");
  state.users[`Bearer ${good}`] = { sub: "u-1", email: "Bea@mail.example.test", email_verified: true, name: "Bea" };
  const id = await resolve(good);
  assert.ok(id);
  assert.equal(store.getAccountBySubject("u-1").id, id);
  assert.deepEqual(state.calls, [`${ISSUER}/.well-known/openid-configuration`, `${ISSUER}/oidc/userinfo`]);

  // Bound now: the next request needs no lookup.
  state.calls.length = 0;
  assert.equal(await resolve(tok("u-1")), id);
  assert.deepEqual(state.calls, []);

  // Userinfo answering for another subject, or with an unverified address, is refused.
  const swapped = tok("u-2");
  state.users[`Bearer ${swapped}`] = { sub: "u-9", email: "eve@mail.example.test", email_verified: true };
  assert.equal(await resolve(swapped), null);
  const unverified = tok("u-3");
  state.users[`Bearer ${unverified}`] = { sub: "u-3", email: "cal@mail.example.test", email_verified: false };
  assert.equal(await resolve(unverified), null);
  assert.equal(await resolve(tok("u-4")), null);
  assert.equal(store.getAccountBySubject("u-2"), null);
});

test("a configured userinfo address skips discovery; a failed discovery is not retried at once", async () => {
  const { publicKey, privateKey } = keyPair("RS256");
  const tok = (sub) => mint({ alg: "RS256", privateKey, claims: baseClaims({ sub }) });

  const s1 = { calls: [], users: {} };
  const direct = createJwtResolver({
    publicKey, issuer: ISSUER, audience: AUD, store: createMemoryStore(), now: () => T0, logger: quiet,
    autoProvisionDomains: ["mail.example.test"], userinfoUri: `${ISSUER}/oidc/userinfo`, fetch: userinfoFetch(s1),
  });
  const t = tok("d-1");
  s1.users[`Bearer ${t}`] = { sub: "d-1", email: "dan@mail.example.test", email_verified: true };
  assert.ok(await direct(t));
  assert.deepEqual(s1.calls, [`${ISSUER}/oidc/userinfo`]);

  const s2 = { calls: [] };
  const down = createJwtResolver({
    publicKey, issuer: ISSUER, audience: AUD, store: createMemoryStore(), now: () => T0, logger: quiet,
    fetch: async (url) => { s2.calls.push(url); throw new Error("offline"); },
  });
  assert.equal(await down(tok("x-1")), null);
  assert.equal(await down(tok("x-2")), null);
  assert.equal(s2.calls.length, 1);
});

test("every key fetch carries a timeout signal, so a hung issuer cannot hold a request", async () => {
  const { publicKey, privateKey } = keyPair("RS256");
  const inits = [];
  const keys = [{ ...publicKey.export({ format: "jwk" }), kid: "k1" }];
  const { store } = storeWithAccount({ oidcSubject: "user-1" });
  const resolve = createJwtResolver({
    issuer: ISSUER, audience: AUD, store, now: () => T0, logger: quiet, fetchTimeoutMs: 1234,
    fetch: async (url, init) => { inits.push(init); return { ok: true, status: 200, json: async () => ({ keys }) }; },
  });
  await resolve(mint({ alg: "RS256", kid: "k1", privateKey, claims: baseClaims() }));
  assert.ok(inits.length >= 1);
  for (const init of inits) assert.ok(init.signal instanceof AbortSignal);
});

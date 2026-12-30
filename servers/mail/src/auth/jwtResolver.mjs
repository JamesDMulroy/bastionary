// Bearer-token resolver: verify an OIDC access token from the configured issuer
// (normally your Bastionary) and map it to a local mail account.
//
// Keys come from the issuer's JWKS (`<issuer>/.well-known/jwks.json` by default),
// cached and refreshed when a token names a key id we have not seen, so key
// rotation on the issuer needs no restart here. A fixed `publicKey` can be given
// instead (tests, air-gapped setups). Accepted algorithms: RS256, ES256, EdDSA;
// the key type must match the algorithm, and "none"/HMAC are always refused.
//
// Account lookup is by the token's `sub`. On a first sign-in, an account that was
// provisioned by email (no subject yet) is bound to the `sub`, but only when the
// token says the email is verified. With `autoProvisionDomains`, a verified user
// on one of those domains gets a new account with the default mailboxes.
//
// The server is handed `resolveToken(token) -> Promise<accountId|null>` and never
// learns how tokens are minted. Dependency-free (node:crypto + fetch).

import { createPublicKey, verify as cryptoVerify } from "node:crypto";
import { provisionAccounts } from "../provision/accounts.mjs";

const decodeSegment = (seg) => JSON.parse(Buffer.from(seg, "base64url").toString("utf8"));
const CLOCK_SKEW_MS = 30_000;
const MIN_REFETCH_MS = 60_000;

function keyMatchesAlg(key, alg) {
  const type = key.asymmetricKeyType;
  if (alg === "RS256") return type === "rsa";
  if (alg === "ES256") return type === "ec" && key.asymmetricKeyDetails?.namedCurve === "prime256v1";
  if (alg === "EdDSA") return type === "ed25519";
  return false;
}

function verifySignature(alg, key, data, sig) {
  if (alg === "RS256") return cryptoVerify("sha256", data, key, sig);
  if (alg === "ES256") return cryptoVerify("sha256", data, { key, dsaEncoding: "ieee-p1363" }, sig);
  if (alg === "EdDSA") return cryptoVerify(null, data, key, sig);
  return false;
}

function keysFromJwks(doc) {
  const out = [];
  for (const jwk of Array.isArray(doc?.keys) ? doc.keys : []) {
    if (jwk.use && jwk.use !== "sig") continue;
    try {
      out.push({ kid: jwk.kid ?? null, alg: jwk.alg ?? null, key: createPublicKey({ key: jwk, format: "jwk" }) });
    } catch {
      // Skip keys this runtime cannot load.
    }
  }
  return out;
}

/**
 * @param {object} cfg
 * @param {string} cfg.issuer      expected `iss`
 * @param {string|string[]} cfg.audience  accepted `aud` values (one per client: web, mobile)
 * @param {object} cfg.store       mail store (getAccountBySubject, getAccountByEmail, setAccountSubject, ...)
 * @param {string|import("node:crypto").KeyObject} [cfg.publicKey]  fixed key instead of JWKS
 * @param {string} [cfg.jwksUri]   defaults to `<issuer>/.well-known/jwks.json`
 * @param {string[]} [cfg.autoProvisionDomains]  create accounts for verified users on these domains
 * @param {string} [cfg.userinfoUri]  where to look up the email of a first-time user whose access
 *   token carries none; defaults to the issuer's discovered `userinfo_endpoint`
 * @param {typeof fetch} [cfg.fetch]
 * @param {() => number} [cfg.now]
 * @returns {(token:string)=>Promise<string|null>}
 */
export function createJwtResolver({
  issuer,
  audience,
  store,
  publicKey = null,
  jwksUri = null,
  autoProvisionDomains = [],
  userinfoUri = null,
  fetch: fetchImpl = globalThis.fetch,
  now = () => Date.now(),
  jwksMaxAgeMs = 10 * 60_000,
  logger = console,
  fetchTimeoutMs = 10_000,
}) {
  // A sign-in provider that hangs must not hold requests open forever.
  const timed = (init) => ({ ...init, signal: AbortSignal.timeout(fetchTimeoutMs) });
  const audiences = (Array.isArray(audience) ? audience : [audience]).filter(Boolean);
  if (!issuer || !audiences.length) throw new Error("jwtResolver: issuer and audience are required");
  const staticKeys = publicKey
    ? [{ kid: null, alg: null, key: typeof publicKey === "string" ? createPublicKey(publicKey) : publicKey }]
    : null;
  const uri = jwksUri ?? `${String(issuer).replace(/\/+$/, "")}/.well-known/jwks.json`;
  const provisionDomains = new Set(autoProvisionDomains.map((d) => String(d).toLowerCase()));

  let cached = [];
  let fetchedAt = 0;
  let inflight = null;

  async function loadKeys(force) {
    if (staticKeys) return staticKeys;
    const age = now() - fetchedAt;
    if (cached.length && age < jwksMaxAgeMs && !force) return cached;
    if (force && age < MIN_REFETCH_MS && cached.length) return cached;
    if (!inflight) {
      inflight = (async () => {
        try {
          const res = await fetchImpl(uri, timed({ headers: { accept: "application/json" } }));
          if (!res.ok) throw new Error(`HTTP ${res.status}`);
          const keys = keysFromJwks(await res.json());
          if (keys.length) {
            cached = keys;
            fetchedAt = now();
          }
        } catch (err) {
          logger.warn?.(`[auth] could not fetch JWKS from ${uri}: ${err.message}`);
        } finally {
          inflight = null;
        }
      })();
    }
    await inflight;
    return cached;
  }

  async function verifyToken(token) {
    if (typeof token !== "string") return null;
    const parts = token.split(".");
    if (parts.length !== 3) return null;
    const [h, p, s] = parts;
    let header;
    let claims;
    try {
      header = decodeSegment(h);
      claims = decodeSegment(p);
    } catch {
      return null;
    }
    const alg = header?.alg;
    if (alg !== "RS256" && alg !== "ES256" && alg !== "EdDSA") return null;
    const kid = typeof header.kid === "string" ? header.kid : null;
    const data = Buffer.from(`${h}.${p}`);
    const sig = Buffer.from(s, "base64url");

    const candidates = (keys) =>
      keys.filter((k) => (!kid || !k.kid || k.kid === kid) && (!k.alg || k.alg === alg) && keyMatchesAlg(k.key, alg));
    let keys = candidates(await loadKeys(false));
    if (!keys.length && !staticKeys) keys = candidates(await loadKeys(true));
    const ok = keys.some((k) => {
      try {
        return verifySignature(alg, k.key, data, sig);
      } catch {
        return false;
      }
    });
    if (!ok) return null;

    if (claims?.iss !== issuer) return null;
    const aud = claims.aud;
    if (!(Array.isArray(aud) ? aud.some((a) => audiences.includes(a)) : audiences.includes(aud))) return null;
    const t = now();
    if (typeof claims.exp !== "number" || claims.exp * 1000 <= t - CLOCK_SKEW_MS) return null;
    if (typeof claims.nbf === "number" && claims.nbf * 1000 > t + CLOCK_SKEW_MS) return null;
    if (typeof claims.sub !== "string" || claims.sub.length === 0) return null;
    return claims;
  }

  // Many providers (Bastionary among them) put the email only in the ID token
  // and at userinfo, not in the access token. Ask userinfo once, on a user's
  // first sign-in; after that the account is found by `sub`.
  let discovered;
  let discoveryFailedAt = -Infinity;
  async function userinfoEndpoint() {
    if (userinfoUri) return userinfoUri;
    if (discovered === undefined && now() - discoveryFailedAt >= 60_000) {
      discovered = null;
      try {
        const res = await fetchImpl(`${String(issuer).replace(/\/+$/, "")}/.well-known/openid-configuration`, timed({
          headers: { accept: "application/json" },
        }));
        if (res.ok) discovered = (await res.json())?.userinfo_endpoint ?? null;
      } catch (err) {
        logger.warn?.(`[auth] could not read OIDC discovery for ${issuer}: ${err.message}`);
      }
      if (!discovered) {
        discovered = undefined;
        discoveryFailedAt = now();
      }
    }
    return discovered ?? null;
  }

  async function withUserinfo(token, claims) {
    if (typeof claims.email === "string" && claims.email) return claims;
    const endpoint = await userinfoEndpoint();
    if (!endpoint) return claims;
    try {
      const res = await fetchImpl(endpoint, timed({ headers: { accept: "application/json", authorization: `Bearer ${token}` } }));
      if (!res.ok) return claims;
      const info = await res.json();
      if (info?.sub !== claims.sub) return claims;
      return { ...claims, email: info.email, email_verified: info.email_verified, name: claims.name ?? info.name };
    } catch (err) {
      logger.warn?.(`[auth] userinfo lookup failed: ${err.message}`);
      return claims;
    }
  }

  async function accountFor(token, verified) {
    const bySub = store.getAccountBySubject(verified.sub);
    if (bySub) return bySub.id;
    const claims = await withUserinfo(token, verified);
    const email = typeof claims.email === "string" ? claims.email.trim().toLowerCase() : "";
    if (!email || claims.email_verified !== true) return null;
    const byEmail = store.getAccountByEmail?.(email);
    if (byEmail) {
      // Bind only an account nobody has claimed yet, and only by its primary address.
      if (byEmail.oidcSubject || (byEmail.email ?? "").toLowerCase() !== email) return null;
      store.setAccountSubject(byEmail.id, claims.sub);
      return byEmail.id;
    }
    const domain = email.slice(email.lastIndexOf("@") + 1);
    if (!provisionDomains.has(domain)) return null;
    const [made] = provisionAccounts(store, [
      { email, displayName: typeof claims.name === "string" ? claims.name : null, oidcSubject: claims.sub },
    ]);
    return made?.accountId ?? null;
  }

  return async function resolveToken(token) {
    const claims = await verifyToken(token);
    return claims ? accountFor(token, claims) : null;
  };
}

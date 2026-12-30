// App passwords: long random secrets a person makes in settings for a calendar
// or mail app that cannot do OIDC (Apple Calendar, Thunderbird, DAVx5). They
// sign in with Basic auth as "<email>:<app password>". Only a scrypt hash is
// stored; the secret is shown once, when it is made.

import { randomBytes, scryptSync, timingSafeEqual } from "node:crypto";

// No 0/o, 1/l/i: easy to read back and type on a phone.
const ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789";
const SECRET_CHARS = 24; // ~119 bits
const SCRYPT = { N: 16384, r: 8, p: 1, maxmem: 64 * 1024 * 1024 };
const KEY_LEN = 32;
export const MAX_APP_PASSWORDS = 25;

/** A new secret, grouped in fours for display: "abcd efgh ...". */
export function generateAppPassword() {
  const out = [];
  // Rejection sampling keeps every character equally likely.
  const limit = 256 - (256 % ALPHABET.length);
  while (out.length < SECRET_CHARS) {
    for (const b of randomBytes(SECRET_CHARS * 2)) {
      if (b < limit && out.length < SECRET_CHARS) out.push(ALPHABET[b % ALPHABET.length]);
    }
  }
  return out.join("").replace(/(.{4})(?=.)/g, "$1 ");
}

/** Spaces and case do not matter when typing it back. */
export function normalizeAppPassword(text) {
  return String(text ?? "").replace(/\s+/g, "").toLowerCase();
}

export function hashAppPassword(secret) {
  const salt = randomBytes(16);
  const key = scryptSync(normalizeAppPassword(secret), salt, KEY_LEN, SCRYPT);
  return `scrypt$${SCRYPT.N}$${SCRYPT.r}$${SCRYPT.p}$${salt.toString("base64")}$${key.toString("base64")}`;
}

export function verifyAppPasswordHash(secret, stored) {
  const parts = String(stored ?? "").split("$");
  if (parts.length !== 6 || parts[0] !== "scrypt") return false;
  const [, n, r, p, saltB64, keyB64] = parts;
  const want = Buffer.from(keyB64, "base64");
  if (want.length !== KEY_LEN) return false;
  let got;
  try {
    got = scryptSync(normalizeAppPassword(secret), Buffer.from(saltB64, "base64"), KEY_LEN, {
      N: Number(n), r: Number(r), p: Number(p), maxmem: SCRYPT.maxmem,
    });
  } catch {
    return false;
  }
  return timingSafeEqual(got, want);
}

/** Make one for an account; returns the record without the hash, plus the secret (shown once). */
export function createAppPassword(store, accountId, label) {
  const name = String(label ?? "").replace(/[\u0000-\u001f\u007f]/g, "").trim().slice(0, 64) || "App";
  if (store.listAppPasswords(accountId).length >= MAX_APP_PASSWORDS) {
    throw new Error("limit: too many app passwords");
  }
  const secret = generateAppPassword();
  const rec = store.addAppPassword(accountId, { label: name, hash: hashAppPassword(secret) });
  return { id: rec.id, label: rec.label, createdAt: rec.createdAt, lastUsedAt: null, secret };
}

const DUMMY_HASH = hashAppPassword("x".repeat(SECRET_CHARS));

/** The account a Basic "email:secret" pair signs in, or null. */
export function verifyAppPassword(store, email, secret) {
  const plain = normalizeAppPassword(secret);
  if (plain.length !== SECRET_CHARS) return null;
  const account = store.getAccountByEmail(String(email ?? "").trim());
  if (!account) {
    // Same work as a real check, so timing does not tell which emails exist.
    verifyAppPasswordHash(plain, DUMMY_HASH);
    return null;
  }
  for (const rec of store.listAppPasswords(account.id)) {
    if (verifyAppPasswordHash(plain, rec.hash)) {
      store.touchAppPassword(account.id, rec.id, Date.now());
      return account.id;
    }
  }
  return null;
}

/** Parse an Authorization: Basic header into { user, pass } or null. */
export function parseBasicAuth(header) {
  const m = /^Basic\s+([A-Za-z0-9+/=]+)\s*$/i.exec(String(header ?? ""));
  if (!m) return null;
  const text = Buffer.from(m[1], "base64").toString("utf8");
  const i = text.indexOf(":");
  if (i < 1) return null;
  return { user: text.slice(0, i), pass: text.slice(i + 1) };
}

/** Public view of a stored record: never the hash. */
export const publicAppPassword = (rec) => ({
  id: rec.id, label: rec.label, createdAt: rec.createdAt, lastUsedAt: rec.lastUsedAt ?? null,
});

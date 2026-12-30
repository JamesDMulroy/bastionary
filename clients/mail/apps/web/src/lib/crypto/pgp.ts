// apps/web/src/lib/crypto/pgp.ts
//
// Built-in PGP crypto layer — typed wrapper around openpgp.js for
// encrypt / decrypt / sign / verify, plus a per-mailbox key store.
//
// The actual cryptographic primitives live in `openpgp` (openpgp.js).
// This module is the thin adapter that:
//   1. Provides typed `KeyRecord` / `EncryptedMessage` / `SignedMessage`
//      shapes the REST routes and the compose UI bind to,
//   2. Provides a per-mailbox `PgpKeyStore` (in-memory; production
//      swaps for the Bastionary tenant-store adapter),
//   3. Lazily imports `openpgp` when an actual crypto operation runs —
//      so that a deploy without the dep can still load the rest of the
//      app, list keys, and surface a clear `openpgp_not_installed`
//      error from the affected operation rather than failing the
//      module's import graph,
//   4. Exposes pure-string armored-message detection so callers can
//      route inbound mail to the verify/decrypt path without booting
//      the crypto runtime.
//
// References:
//   RFC 4880  - OpenPGP Message Format
//   RFC 3156  - MIME Security with OpenPGP (multipart/encrypted, multipart/signed)
//   RFC 9580  - OpenPGP refresh (informative — fingerprint formats)
//
// Pairs with the existing scaffold at `crypto/openpgp.ts` (cleartext
// signature framework, dash-escape, expiry validation, key reports).
// This file is the *operational* surface — the scaffold remains for
// pure-string framework operations that don't need a crypto runtime.
//
// Created 2026-05-04 to back the Built-in PGP Crypto feature.

// ── Types ────────────────────────────────────────────────────────────────────

export type PgpKeyKind = "public" | "private";

export interface KeyRecord {
  /** Stable id within the per-mailbox store (random; not the fingerprint). */
  id: string;
  /** Owner mailbox id — equals the OIDC `sub` of the session that imported the key. */
  ownerId: string;
  /** Key kind. Private keys are stored armored as the user supplied them; we never derive a private key from a public one. */
  kind: PgpKeyKind;
  /** ASCII-armored key block (RFC 4880 §6.2). */
  armored: string;
  /** Best-effort fingerprint (40-hex SHA-1 v4 or 64-hex SHA-256 v6). May be empty if openpgp.js isn't available at import time. */
  fingerprint: string;
  /** Best-effort primary user id (`Name <email>`). May be empty. */
  userId: string;
  /** ISO timestamp the key was added to the store. */
  importedAtIso: string;
}

export interface EncryptResult {
  ok: true;
  armored: string;
  /** Fingerprints of the recipient public keys actually used. */
  recipients: string[];
}

export interface DecryptResult {
  ok: true;
  plaintext: string;
  /** Fingerprint of the private key that decrypted, if known. */
  decryptedBy?: string;
}

export interface SignResult {
  ok: true;
  /** ASCII-armored detached signature (RFC 4880 §11.3) or full signed message — caller chooses. */
  signature: string;
  signerFingerprint?: string;
}

export interface VerifyResult {
  ok: true;
  valid: boolean;
  signerFingerprints: string[];
  plaintext?: string;
}

export type PgpFailure = { ok: false; reason: PgpFailureKind; detail?: string };

export type PgpFailureKind =
  | "openpgp_not_installed"
  | "key_not_found"
  | "no_private_key"
  | "no_public_key"
  | "invalid_armor"
  | "decrypt_failed"
  | "verify_failed"
  | "internal_error";

// ── Armored-block detection (no crypto runtime needed) ───────────────────────

const RE_BEGIN_BLOCK =
  /^-----BEGIN PGP (MESSAGE|SIGNED MESSAGE|SIGNATURE|PUBLIC KEY BLOCK|PRIVATE KEY BLOCK)-----$/m;

export type ArmoredBlockKind =
  | "message"
  | "signed-message"
  | "signature"
  | "public-key"
  | "private-key";

/**
 * Detect the kind of armored OpenPGP block a string contains. Returns
 * `null` if no armor is present. This is pure string scanning — does
 * not require openpgp.js to be installed.
 */
export function detectArmoredBlock(text: string): ArmoredBlockKind | null {
  const m = RE_BEGIN_BLOCK.exec(text.replace(/\r\n/g, "\n"));
  if (!m) return null;
  switch (m[1]) {
    case "MESSAGE":
      return "message";
    case "SIGNED MESSAGE":
      return "signed-message";
    case "SIGNATURE":
      return "signature";
    case "PUBLIC KEY BLOCK":
      return "public-key";
    case "PRIVATE KEY BLOCK":
      return "private-key";
    default:
      return null;
  }
}

/**
 * Validate that an armored key block has matching BEGIN/END headers.
 * Pure string check — does not parse packets.
 */
export function isWellFormedArmoredKey(armored: string, expectedKind: PgpKeyKind): boolean {
  const t = armored.replace(/\r\n/g, "\n");
  const label = expectedKind === "private" ? "PRIVATE" : "PUBLIC";
  const marker = (edge: "BEGIN" | "END") => `-----${edge} PGP ${label} KEY BLOCK-----`;
  const bi = t.indexOf(marker("BEGIN"));
  const ei = t.indexOf(marker("END"));
  return bi !== -1 && ei !== -1 && ei > bi;
}

// ── openpgp.js lazy loader ───────────────────────────────────────────────────

interface OpenpgpLib {
  readKey(opts: { armoredKey: string }): Promise<OpenpgpKey>;
  readPrivateKey(opts: { armoredKey: string }): Promise<OpenpgpKey>;
  readMessage(opts: { armoredMessage: string }): Promise<OpenpgpMessage>;
  readSignature(opts: { armoredSignature: string }): Promise<OpenpgpSignature>;
  createMessage(opts: { text: string }): Promise<OpenpgpMessage>;
  createCleartextMessage(opts: { text: string }): Promise<OpenpgpCleartextMessage>;
  encrypt(opts: {
    message: OpenpgpMessage;
    encryptionKeys: OpenpgpKey | OpenpgpKey[];
    signingKeys?: OpenpgpKey | OpenpgpKey[];
    format?: "armored" | "binary";
  }): Promise<string>;
  decrypt(opts: {
    message: OpenpgpMessage;
    decryptionKeys: OpenpgpKey | OpenpgpKey[];
    verificationKeys?: OpenpgpKey | OpenpgpKey[];
  }): Promise<{
    data: string;
    signatures?: Array<{ keyID: { toHex(): string }; verified: Promise<boolean> }>;
  }>;
  sign(opts: {
    message: OpenpgpMessage | OpenpgpCleartextMessage;
    signingKeys: OpenpgpKey | OpenpgpKey[];
    detached?: boolean;
    format?: "armored";
  }): Promise<string>;
  verify(opts: {
    message: OpenpgpMessage | OpenpgpCleartextMessage;
    verificationKeys: OpenpgpKey | OpenpgpKey[];
    signature?: OpenpgpSignature;
  }): Promise<{
    data: string;
    signatures: Array<{ keyID: { toHex(): string }; verified: Promise<boolean> }>;
  }>;
}

interface OpenpgpKey {
  getFingerprint(): string;
  getUserIDs(): string[];
  isPrivate(): boolean;
  toPublic(): OpenpgpKey;
}

interface OpenpgpMessage {
  armor(): string;
}

interface OpenpgpCleartextMessage {
  armor(): string;
}

interface OpenpgpSignature {
  armor(): string;
}

let openpgpModulePromise: Promise<OpenpgpLib | null> | null = null;

async function loadOpenpgp(): Promise<OpenpgpLib | null> {
  if (openpgpModulePromise) return openpgpModulePromise;
  openpgpModulePromise = (async () => {
    try {
      // Variable specifier defeats webpack/turbopack static module
      // analysis so a missing dep does not fail the build graph —
      // only the runtime call surfaces `openpgp_not_installed`.
      const specifier = "openpgp";
      const mod = (await import(/* webpackIgnore: true */ /* @vite-ignore */ specifier)) as unknown;
      return (
        (mod && typeof mod === "object"
          ? ((mod as { default?: OpenpgpLib }).default ?? (mod as OpenpgpLib))
          : null) ?? null
      );
    } catch {
      return null;
    }
  })();
  return openpgpModulePromise;
}

/** Test-only — reset the cached lazy import so tests can stub. */
export function _resetOpenpgpLoaderForTests(): void {
  openpgpModulePromise = null;
}

// ── Key fingerprint extraction (best effort) ─────────────────────────────────

async function readArmoredKeyMeta(
  armored: string,
  kind: PgpKeyKind,
): Promise<{ fingerprint: string; userId: string }> {
  const lib = await loadOpenpgp();
  if (!lib) return { fingerprint: "", userId: "" };
  try {
    const key =
      kind === "private"
        ? await lib.readPrivateKey({ armoredKey: armored })
        : await lib.readKey({ armoredKey: armored });
    const userIds = key.getUserIDs();
    return { fingerprint: key.getFingerprint().toUpperCase(), userId: userIds[0] ?? "" };
  } catch {
    return { fingerprint: "", userId: "" };
  }
}

// ── Per-mailbox key store ────────────────────────────────────────────────────

export interface PgpKeyStore {
  list(ownerId: string): KeyRecord[];
  get(ownerId: string, id: string): KeyRecord | null;
  import(
    ownerId: string,
    kind: PgpKeyKind,
    armored: string,
  ): Promise<{ ok: true; record: KeyRecord } | PgpFailure>;
  remove(ownerId: string, id: string): boolean;
  export(ownerId: string, id: string): string | null;
}

class InMemoryPgpKeyStore implements PgpKeyStore {
  private byOwner = new Map<string, KeyRecord[]>();

  list(ownerId: string): KeyRecord[] {
    return [...(this.byOwner.get(ownerId) ?? [])];
  }

  get(ownerId: string, id: string): KeyRecord | null {
    return this.byOwner.get(ownerId)?.find((k) => k.id === id) ?? null;
  }

  async import(
    ownerId: string,
    kind: PgpKeyKind,
    armored: string,
  ): Promise<{ ok: true; record: KeyRecord } | PgpFailure> {
    if (!isWellFormedArmoredKey(armored, kind)) {
      return { ok: false, reason: "invalid_armor", detail: `expected ${kind} key block` };
    }
    const meta = await readArmoredKeyMeta(armored, kind);
    const id = `key_${randomId()}`;
    const record: KeyRecord = {
      id,
      ownerId,
      kind,
      armored,
      fingerprint: meta.fingerprint,
      userId: meta.userId,
      importedAtIso: new Date().toISOString(),
    };
    const list = this.byOwner.get(ownerId) ?? [];
    list.push(record);
    this.byOwner.set(ownerId, list);
    return { ok: true, record };
  }

  remove(ownerId: string, id: string): boolean {
    const list = this.byOwner.get(ownerId);
    if (!list) return false;
    const next = list.filter((k) => k.id !== id);
    if (next.length === list.length) return false;
    this.byOwner.set(ownerId, next);
    return true;
  }

  export(ownerId: string, id: string): string | null {
    return this.get(ownerId, id)?.armored ?? null;
  }
}

let defaultStore: PgpKeyStore = new InMemoryPgpKeyStore();

export function getDefaultPgpKeyStore(): PgpKeyStore {
  return defaultStore;
}

export function _setDefaultPgpKeyStoreForTests(store: PgpKeyStore | null): void {
  defaultStore = store ?? new InMemoryPgpKeyStore();
}

function randomId(): string {
  const c = (globalThis as unknown as { crypto?: Crypto }).crypto;
  if (c?.randomUUID) return c.randomUUID().replace(/-/g, "").slice(0, 16);
  if (c?.getRandomValues) {
    const buf = new Uint8Array(8);
    c.getRandomValues(buf);
    return Array.from(buf, (b) => b.toString(16).padStart(2, "0")).join("");
  }
  return Math.random().toString(36).slice(2, 18);
}

// ── Crypto operations ────────────────────────────────────────────────────────

async function loadKey(lib: OpenpgpLib, record: KeyRecord): Promise<OpenpgpKey | null> {
  try {
    return record.kind === "private"
      ? await lib.readPrivateKey({ armoredKey: record.armored })
      : await lib.readKey({ armoredKey: record.armored });
  } catch {
    return null;
  }
}

export interface EncryptArgs {
  plaintext: string;
  recipientKeyIds: string[];
  signerKeyId?: string;
  ownerId: string;
  store?: PgpKeyStore;
}

export async function encryptToRecipients(args: EncryptArgs): Promise<EncryptResult | PgpFailure> {
  const lib = await loadOpenpgp();
  if (!lib) return { ok: false, reason: "openpgp_not_installed" };
  const store = args.store ?? defaultStore;
  if (args.recipientKeyIds.length === 0)
    return { ok: false, reason: "no_public_key", detail: "at least one recipient key required" };

  try {
    const recipientKeys: OpenpgpKey[] = [];
    const recipientFingerprints: string[] = [];
    for (const kid of args.recipientKeyIds) {
      const rec = store.get(args.ownerId, kid);
      if (!rec) return { ok: false, reason: "key_not_found", detail: kid };
      const key = await loadKey(lib, rec);
      if (!key) return { ok: false, reason: "invalid_armor", detail: kid };
      recipientKeys.push(rec.kind === "private" ? key.toPublic() : key);
      recipientFingerprints.push(rec.fingerprint || key.getFingerprint().toUpperCase());
    }
    let signingKeys: OpenpgpKey[] | undefined;
    if (args.signerKeyId) {
      const rec = store.get(args.ownerId, args.signerKeyId);
      if (!rec) return { ok: false, reason: "key_not_found", detail: args.signerKeyId };
      if (rec.kind !== "private")
        return { ok: false, reason: "no_private_key", detail: args.signerKeyId };
      const key = await loadKey(lib, rec);
      if (!key) return { ok: false, reason: "invalid_armor", detail: args.signerKeyId };
      signingKeys = [key];
    }

    const message = await lib.createMessage({ text: args.plaintext });
    const armored = await lib.encrypt({
      message,
      encryptionKeys: recipientKeys,
      signingKeys,
      format: "armored",
    });
    return { ok: true, armored, recipients: recipientFingerprints };
  } catch (err) {
    return { ok: false, reason: "internal_error", detail: (err as Error).message };
  }
}

export interface DecryptArgs {
  armoredMessage: string;
  privateKeyId: string;
  ownerId: string;
  store?: PgpKeyStore;
}

export async function decryptMessage(args: DecryptArgs): Promise<DecryptResult | PgpFailure> {
  const lib = await loadOpenpgp();
  if (!lib) return { ok: false, reason: "openpgp_not_installed" };
  const store = args.store ?? defaultStore;
  const rec = store.get(args.ownerId, args.privateKeyId);
  if (!rec) return { ok: false, reason: "key_not_found", detail: args.privateKeyId };
  if (rec.kind !== "private")
    return { ok: false, reason: "no_private_key", detail: args.privateKeyId };

  try {
    const key = await loadKey(lib, rec);
    if (!key) return { ok: false, reason: "invalid_armor", detail: args.privateKeyId };
    const message = await lib.readMessage({ armoredMessage: args.armoredMessage });
    const result = await lib.decrypt({ message, decryptionKeys: key });
    return {
      ok: true,
      plaintext: result.data,
      decryptedBy: rec.fingerprint || key.getFingerprint().toUpperCase(),
    };
  } catch (err) {
    return { ok: false, reason: "decrypt_failed", detail: (err as Error).message };
  }
}

export interface SignArgs {
  plaintext: string;
  signerKeyId: string;
  ownerId: string;
  detached?: boolean;
  store?: PgpKeyStore;
}

export async function signMessage(args: SignArgs): Promise<SignResult | PgpFailure> {
  const lib = await loadOpenpgp();
  if (!lib) return { ok: false, reason: "openpgp_not_installed" };
  const store = args.store ?? defaultStore;
  const rec = store.get(args.ownerId, args.signerKeyId);
  if (!rec) return { ok: false, reason: "key_not_found", detail: args.signerKeyId };
  if (rec.kind !== "private")
    return { ok: false, reason: "no_private_key", detail: args.signerKeyId };

  try {
    const key = await loadKey(lib, rec);
    if (!key) return { ok: false, reason: "invalid_armor", detail: args.signerKeyId };
    const message = args.detached
      ? await lib.createMessage({ text: args.plaintext })
      : await lib.createCleartextMessage({ text: args.plaintext });
    const signature = await lib.sign({
      message,
      signingKeys: key,
      detached: args.detached === true,
      format: "armored",
    });
    return {
      ok: true,
      signature,
      signerFingerprint: rec.fingerprint || key.getFingerprint().toUpperCase(),
    };
  } catch (err) {
    return { ok: false, reason: "internal_error", detail: (err as Error).message };
  }
}

export interface VerifyArgs {
  /** For attached cleartext signatures, the signed message body. For detached, the original plaintext. */
  plaintextOrSigned: string;
  /** Optional detached armored signature (RFC 4880 §11.3). When omitted, `plaintextOrSigned` must be a cleartext-signed message. */
  detachedSignature?: string;
  publicKeyIds: string[];
  ownerId: string;
  store?: PgpKeyStore;
}

export async function verifySignature(args: VerifyArgs): Promise<VerifyResult | PgpFailure> {
  const lib = await loadOpenpgp();
  if (!lib) return { ok: false, reason: "openpgp_not_installed" };
  const store = args.store ?? defaultStore;
  if (args.publicKeyIds.length === 0)
    return { ok: false, reason: "no_public_key", detail: "at least one verification key required" };

  try {
    const verificationKeys: OpenpgpKey[] = [];
    for (const kid of args.publicKeyIds) {
      const rec = store.get(args.ownerId, kid);
      if (!rec) return { ok: false, reason: "key_not_found", detail: kid };
      const key = await loadKey(lib, rec);
      if (!key) return { ok: false, reason: "invalid_armor", detail: kid };
      verificationKeys.push(rec.kind === "private" ? key.toPublic() : key);
    }
    if (args.detachedSignature) {
      const message = await lib.createMessage({ text: args.plaintextOrSigned });
      const signature = await lib.readSignature({ armoredSignature: args.detachedSignature });
      const result = await lib.verify({ message, verificationKeys, signature });
      const verifications = await Promise.allSettled(result.signatures.map((s) => s.verified));
      const allValid =
        verifications.length > 0 &&
        verifications.every((v) => v.status === "fulfilled" && v.value === true);
      return {
        ok: true,
        valid: allValid,
        signerFingerprints: result.signatures.map((s) => s.keyID.toHex().toUpperCase()),
      };
    }
    const message = await lib.readMessage({ armoredMessage: args.plaintextOrSigned });
    const result = await lib.verify({ message, verificationKeys });
    const verifications = await Promise.allSettled(result.signatures.map((s) => s.verified));
    const allValid =
      verifications.length > 0 &&
      verifications.every((v) => v.status === "fulfilled" && v.value === true);
    return {
      ok: true,
      valid: allValid,
      signerFingerprints: result.signatures.map((s) => s.keyID.toHex().toUpperCase()),
      plaintext: result.data,
    };
  } catch (err) {
    return { ok: false, reason: "verify_failed", detail: (err as Error).message };
  }
}

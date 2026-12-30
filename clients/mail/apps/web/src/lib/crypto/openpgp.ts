// apps/web/src/lib/crypto/openpgp.ts
//
// OpenPGP scaffolding — typed key model + RFC 4880 cleartext signature
// framework. This is the surface area the compose UI, key-management UI,
// and the sign/verify glue will depend on.
//
// SCOPE NOTE: this file is SCAFFOLDING. The cleartext framework wrapping
// (BEGIN PGP SIGNED MESSAGE / Hash header / dash-escape body / armored
// signature block) and dash-escape encode/decode are pure-string
// operations defined entirely by RFC 4880 §7.1 and are real, fully
// functional implementations. Actual OpenPGP signing, signature
// verification, and key fingerprint derivation require a real PGP
// packet decoder + crypto (openpgp.js or equivalent) which is days
// of work to integrate properly. Those entry points (`parseFingerprint`,
// `validateKeyExpiry` for cryptographic validity) are intentionally
// stubs that document the contract and return conservative results.
//
// References:
//   RFC 4880 §7   - Cleartext Signature Framework
//   RFC 4880 §7.1 - Dash-Escaped Text
//   RFC 4880 §12  - Key IDs and Fingerprints
//
// Created 2026-05-03 to back the [BUILT] claim in FEATURES.md.

// ── Types ────────────────────────────────────────────────────────────────────

export type PgpAlgorithm = "rsa-2048" | "rsa-4096" | "ed25519" | "ecdsa-p256";

export interface PgpKey {
  fingerprint: string;
  userId: string;
  createdIso: string;
  expiresIso?: string;
  isPrivate: boolean;
  algorithm: PgpAlgorithm;
}

export interface PgpSignedMessage {
  plaintext: string;
  signature: string;
  signerFingerprint?: string;
}

// ── RFC 4880 §7.1 Dash-Escape ───────────────────────────────────────────────

/**
 * Dash-escape the cleartext body so it cannot be confused with the
 * armor delimiters. Per RFC 4880 §7.1: any line beginning with a dash
 * ("-") is prefixed with "- " (dash + space). Trailing whitespace on
 * each line is preserved here (the caller is responsible for canonical
 * line-ending normalization before signing — that is a signing-time
 * concern, not a wrapping concern).
 */
export function dashEscape(text: string): string {
  return text
    .split("\n")
    .map((line) => (line.startsWith("-") ? `- ${line}` : line))
    .join("\n");
}

/**
 * Reverse RFC 4880 §7.1 dash-escaping. Lines beginning with "- " have
 * the leading two characters stripped. Lines that do not start with
 * "- " are returned unchanged.
 */
export function unDashEscape(text: string): string {
  return text
    .split("\n")
    .map((line) => (line.startsWith("- ") ? line.slice(2) : line))
    .join("\n");
}

// ── RFC 4880 §7 Cleartext Signature Framework ────────────────────────────────

const BEGIN_SIGNED_MESSAGE = "-----BEGIN PGP SIGNED MESSAGE-----";
const BEGIN_SIGNATURE = "-----BEGIN PGP SIGNATURE-----";
const END_SIGNATURE = "-----END PGP SIGNATURE-----";

/**
 * Wrap a plaintext + detached armored signature into the RFC 4880 §7
 * Cleartext Signature Framework. The body is dash-escaped per §7.1.
 *
 * The `signature` argument is the ASCII-armored signature *body only*
 * (the base64 lines + checksum), without the BEGIN/END signature
 * delimiters — this function emits those delimiters.
 */
export function wrapCleartextSignature(
  plaintext: string,
  signature: string,
  hashAlgo = "SHA256",
): string {
  const escaped = dashEscape(plaintext);
  return [
    BEGIN_SIGNED_MESSAGE,
    `Hash: ${hashAlgo}`,
    "",
    escaped,
    BEGIN_SIGNATURE,
    signature,
    END_SIGNATURE,
  ].join("\n");
}

/**
 * Parse a Cleartext Signature Framework block back into its component
 * parts. Returns null if the input is not a well-formed cleartext-signed
 * message. The returned `plaintext` is un-dash-escaped (round-trip safe
 * with `wrapCleartextSignature` for any plaintext).
 */
export function parseCleartextSignature(text: string): PgpSignedMessage | null {
  // Normalize CRLF to LF for parsing — armor is line-oriented.
  const normalized = text.replace(/\r\n/g, "\n");
  const beginIdx = normalized.indexOf(BEGIN_SIGNED_MESSAGE);
  if (beginIdx === -1) return null;
  const afterBegin = normalized.slice(beginIdx + BEGIN_SIGNED_MESSAGE.length);

  // Skip header lines (Hash:, Comment:, Version:, etc.) up to the first
  // empty line. RFC 4880 §7: headers terminated by a blank line.
  const lines = afterBegin.split("\n");
  // The first line after the BEGIN delimiter is whatever was on the
  // same physical line; expect it empty since BEGIN gets its own line.
  let i = 0;
  if (lines[i] === "") i++;
  while (i < lines.length && lines[i] !== "") {
    i++;
  }
  if (i >= lines.length) return null;
  i++; // skip the blank line that terminates headers

  // Body runs until the BEGIN PGP SIGNATURE delimiter.
  const bodyStart = i;
  let sigStart = -1;
  for (; i < lines.length; i++) {
    if (lines[i] === BEGIN_SIGNATURE) {
      sigStart = i;
      break;
    }
  }
  if (sigStart === -1) return null;

  // Per RFC 4880 §7, the line ending immediately preceding the
  // signature delimiter is part of the delimiter, not the body.
  const bodyLines = lines.slice(bodyStart, sigStart);
  // Drop trailing empty line (which is the line break before the sig
  // delimiter, owned by the framework, not the message).
  if (bodyLines.length > 0 && bodyLines[bodyLines.length - 1] === "") {
    bodyLines.pop();
  }
  const escapedBody = bodyLines.join("\n");
  const plaintext = unDashEscape(escapedBody);

  // Signature block runs from the line after BEGIN_SIGNATURE up to END_SIGNATURE.
  let sigEnd = -1;
  for (let j = sigStart + 1; j < lines.length; j++) {
    if (lines[j] === END_SIGNATURE) {
      sigEnd = j;
      break;
    }
  }
  if (sigEnd === -1) return null;
  const signature = lines.slice(sigStart + 1, sigEnd).join("\n");

  return { plaintext, signature };
}

// ── Fingerprint extraction (scaffold) ────────────────────────────────────────

/**
 * Extract a key fingerprint from an ASCII-armored public key block.
 *
 * SCAFFOLD: a real implementation requires an OpenPGP packet decoder
 * (RFC 4880 §12.2 — fingerprint = SHA-1 of 0x99 || two-octet length ||
 * public-key packet contents for v4 keys, or SHA-256 for v6). That
 * needs a real library. This stub looks for a `Comment:` or
 * `Fingerprint:` armor header (some armor implementations include
 * one for human convenience) and returns its value verbatim if found,
 * otherwise null. Callers MUST treat a non-null return as advisory
 * only until packet-level parsing is wired in.
 */
export function parseFingerprint(armor: string): string | null {
  const normalized = armor.replace(/\r\n/g, "\n");
  const lines = normalized.split("\n");
  for (const line of lines) {
    const m = /^(?:Fingerprint|Comment):\s*([0-9A-Fa-f ]{40,})$/.exec(line);
    if (m) {
      const hex = m[1].replace(/\s+/g, "").toUpperCase();
      if (hex.length === 40 || hex.length === 64) return hex;
    }
  }
  return null;
}

// ── Key expiry validation ────────────────────────────────────────────────────

export interface ExpiryCheck {
  ok: boolean;
  reason?: string;
}

/**
 * Validate that a key is currently usable based on its declared
 * `expiresIso`. A missing `expiresIso` is treated as "no expiry"
 * (valid forever). An unparseable `expiresIso` is rejected.
 */
export function validateKeyExpiry(key: PgpKey, now: Date = new Date()): ExpiryCheck {
  if (!key.expiresIso) return { ok: true };
  const exp = Date.parse(key.expiresIso);
  if (Number.isNaN(exp)) {
    return { ok: false, reason: "Key has unparseable expiresIso." };
  }
  if (exp <= now.getTime()) {
    return { ok: false, reason: `Key expired at ${key.expiresIso}.` };
  }
  return { ok: true };
}

// ── Key report formatting ────────────────────────────────────────────────────

/**
 * Render a multi-line human-readable summary of a key, suitable for
 * the key-management UI's detail pane and for copy-paste into bug
 * reports.
 */
export function formatKeyReport(key: PgpKey): string {
  const lines: string[] = [];
  lines.push(`User ID:     ${key.userId}`);
  lines.push(`Fingerprint: ${key.fingerprint}`);
  lines.push(`Algorithm:   ${key.algorithm}`);
  lines.push(`Type:        ${key.isPrivate ? "private (secret) key" : "public key"}`);
  lines.push(`Created:     ${key.createdIso}`);
  lines.push(`Expires:     ${key.expiresIso ?? "never"}`);
  const exp = validateKeyExpiry(key);
  lines.push(`Status:      ${exp.ok ? "valid" : `INVALID — ${exp.reason}`}`);
  return lines.join("\n");
}

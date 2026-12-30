// apps/web/src/lib/mail/openpgpMime.ts
//
// OpenPGP/MIME envelope helpers (stub). Builds the multipart/encrypted (RFC
// 3156 §4) and multipart/signed (RFC 3156 §5) shells used by PGP/MIME, and
// exposes parsers for the protocol/micalg parameters and the ASCII-armored
// block (RFC 4880 §6.2).
//
// IMPORTANT: this module does NOT perform real OpenPGP (RFC 4880) encryption
// or signing. The body is a placeholder so the rest of the BastionaryMail
// send pipeline (compose → MIME builder → SMTP) can be wired end-to-end. A
// future iteration will swap the placeholder for a real OpenPGP message via
// WebCrypto / a Rust-WASM OpenPGP module.
//
// Pure TS strict, no new deps.
//
// Created 2026-05-03.

import { encodeBase64Mime } from "./attachments.js";

export interface PGPMimeResult {
  mime: string;
  headers: Record<string, string>;
}

export interface PGPMimeHeaderInfo {
  isEncrypted: boolean;
  isSigned: boolean;
  protocol?: string;
  micalg?: string;
}

// ── Boundary generator ───────────────────────────────────────────────────────

function randomBoundary(prefix: string): string {
  // 16 hex chars from Math.random — adequate for boundary uniqueness; no
  // cryptographic guarantees needed (RFC 2046 §5.1.1 only requires that the
  // boundary not appear in any encapsulated part, which base64/armored output
  // never produces).
  let s = "";
  for (let i = 0; i < 4; i += 1) {
    s += Math.floor(Math.random() * 0xffffffff)
      .toString(16)
      .padStart(8, "0");
  }
  return `----=_BastionaryMail_${prefix}_${s}`;
}

// ── Encoders ─────────────────────────────────────────────────────────────────

function utf8Bytes(s: string): Uint8Array {
  if (typeof TextEncoder !== "undefined") return new TextEncoder().encode(s);
  return Uint8Array.from(s, (c) => c.charCodeAt(0) & 0xff);
}

// ── Build: multipart/encrypted (RFC 3156 §4) ────────────────────────────────

/**
 * Build an RFC 3156 §4 multipart/encrypted shell around `innerMime`.
 *
 * Layout:
 *   Content-Type: multipart/encrypted; protocol="application/pgp-encrypted";
 *                 boundary="..."
 *
 *   --boundary
 *   Content-Type: application/pgp-encrypted
 *   Content-Description: PGP/MIME version identification
 *
 *   Version: 1
 *   --boundary
 *   Content-Type: application/octet-stream; name="encrypted.asc"
 *   Content-Description: OpenPGP encrypted message
 *   Content-Disposition: inline; filename="encrypted.asc"
 *
 *   <ASCII-armored OpenPGP message>
 *   --boundary--
 *
 * The armored block is a placeholder: a base64 of the inner MIME wrapped in
 * `-----BEGIN PGP MESSAGE-----` armor (RFC 4880 §6.2 framing only — NOT a
 * valid OpenPGP packet stream).
 */
export function buildPGPMimeEncryptedMultipart(
  innerMime: string,
  recipientPublicKeyArmored: string,
): PGPMimeResult {
  // Touch the key arg so strict TS doesn't flag it as unused — and so future
  // wiring matches the real signature.
  void recipientPublicKeyArmored;

  const boundary = randomBoundary("pgpenc");
  const protocol = "application/pgp-encrypted";

  const innerB64 = encodeBase64Mime(utf8Bytes(innerMime));
  const armored = [
    "-----BEGIN PGP MESSAGE-----",
    "Version: BastionaryMail-Stub",
    "",
    innerB64,
    "-----END PGP MESSAGE-----",
  ].join("\r\n");

  const versionPart = [
    `--${boundary}`,
    `Content-Type: ${protocol}`,
    "Content-Description: PGP/MIME version identification",
    "",
    "Version: 1",
  ].join("\r\n");

  const payloadPart = [
    `--${boundary}`,
    'Content-Type: application/octet-stream; name="encrypted.asc"',
    "Content-Description: OpenPGP encrypted message",
    'Content-Disposition: inline; filename="encrypted.asc"',
    "",
    armored,
  ].join("\r\n");

  const closing = `--${boundary}--`;

  const body = `${versionPart}\r\n${payloadPart}\r\n${closing}\r\n`;

  const contentType = `multipart/encrypted; protocol="${protocol}"; boundary="${boundary}"`;
  const headers: Record<string, string> = {
    "MIME-Version": "1.0",
    "Content-Type": contentType,
    "X-BastionaryMail-PGP-Stub": "true",
  };

  const headerLines = [
    "MIME-Version: 1.0",
    `Content-Type: ${contentType}`,
    "X-BastionaryMail-PGP-Stub: true",
  ].join("\r\n");

  const mime = `${headerLines}\r\n\r\n${body}`;
  return { mime, headers };
}

// ── Build: multipart/signed (RFC 3156 §5) ───────────────────────────────────

/**
 * Build an RFC 3156 §5 multipart/signed shell around `innerMime`.
 *
 * micalg=pgp-sha256 matches the SHOULD recommendation in RFC 3156 §5 (the
 * real value is computed from the OpenPGP hash algorithm used for the
 * signature; pgp-sha256 is the modern default).
 */
export function buildPGPMimeSignedMultipart(
  innerMime: string,
  signerPublicKeyArmored: string,
): PGPMimeResult {
  void signerPublicKeyArmored;

  const boundary = randomBoundary("pgpsig");
  const protocol = "application/pgp-signature";
  const micalg = "pgp-sha256";

  const placeholderSig = [
    "-----BEGIN PGP SIGNATURE-----",
    "Version: BastionaryMail-Stub",
    "",
    "iQEzBAEBCAAdFiEEBastionaryMailStubSignaturePlaceholderAAAAA=",
    "=AAAA",
    "-----END PGP SIGNATURE-----",
  ].join("\r\n");

  const signedPart = innerMime;

  const sigPart = [
    `--${boundary}`,
    `Content-Type: ${protocol}; name="signature.asc"`,
    "Content-Description: OpenPGP digital signature",
    'Content-Disposition: attachment; filename="signature.asc"',
    "",
    placeholderSig,
  ].join("\r\n");

  const body = `--${boundary}\r\n${signedPart}\r\n${sigPart}\r\n--${boundary}--\r\n`;

  const contentType = `multipart/signed; protocol="${protocol}"; micalg=${micalg}; boundary="${boundary}"`;
  const headers: Record<string, string> = {
    "MIME-Version": "1.0",
    "Content-Type": contentType,
    "X-BastionaryMail-PGP-Stub": "true",
  };

  const headerLines = [
    "MIME-Version: 1.0",
    `Content-Type: ${contentType}`,
    "X-BastionaryMail-PGP-Stub: true",
  ].join("\r\n");

  const mime = `${headerLines}\r\n\r\n${body}`;
  return { mime, headers };
}

// ── Parse: top-level Content-Type for PGP/MIME ──────────────────────────────

/**
 * Inspect the top-level headers of `mime` and detect whether it is a PGP/MIME
 * encrypted (multipart/encrypted) or signed (multipart/signed) container, and
 * extract `protocol`/`micalg` per RFC 3156.
 */
export function parsePGPMimeHeaders(mime: string): PGPMimeHeaderInfo {
  const sep = mime.indexOf("\r\n\r\n");
  const altSep = mime.indexOf("\n\n");
  let headerEnd = -1;
  if (sep >= 0 && (altSep < 0 || sep <= altSep)) headerEnd = sep;
  else if (altSep >= 0) headerEnd = altSep;
  const headerText = headerEnd >= 0 ? mime.slice(0, headerEnd) : mime;
  // Unfold continuation lines (RFC 5322 §2.2.3).
  const unfolded = headerText.replace(/\r?\n[ \t]+/g, " ");
  const ctMatch = unfolded.match(/^Content-Type\s*:\s*([^\r\n]+)/im);
  if (!ctMatch) return { isEncrypted: false, isSigned: false };
  const ctLine = ctMatch[1]!.trim();
  const head = ctLine.split(";")[0]!.trim().toLowerCase();
  const isEncrypted = head === "multipart/encrypted";
  const isSigned = head === "multipart/signed";
  if (!isEncrypted && !isSigned) {
    return { isEncrypted: false, isSigned: false };
  }
  const protoMatch = ctLine.match(/protocol\s*=\s*("([^"]+)"|([^\s;]+))/i);
  const protocol = protoMatch
    ? (protoMatch[2] ?? protoMatch[3] ?? "").trim().toLowerCase()
    : undefined;
  const micMatch = ctLine.match(/micalg\s*=\s*("([^"]+)"|([^\s;]+))/i);
  const micalg = micMatch ? (micMatch[2] ?? micMatch[3] ?? "").trim().toLowerCase() : undefined;
  // Only flag as PGP-flavored if the protocol matches.
  const pgpProto =
    protocol === "application/pgp-encrypted" || protocol === "application/pgp-signature";
  if (!pgpProto && (isEncrypted || isSigned)) {
    return {
      isEncrypted: false,
      isSigned: false,
      protocol,
      micalg,
    };
  }
  return {
    isEncrypted: isEncrypted && protocol === "application/pgp-encrypted",
    isSigned: isSigned && protocol === "application/pgp-signature",
    protocol,
    micalg,
  };
}

// ── Parse: ASCII-armored OpenPGP block (RFC 4880 §6.2) ──────────────────────

/**
 * Extract the first ASCII-armored OpenPGP message block from `text`. Returns
 * the full block (including BEGIN/END framing lines) or null if absent.
 *
 * RFC 4880 §6.2 framing: `-----BEGIN PGP MESSAGE-----` ... `-----END PGP
 * MESSAGE-----`. We do not validate the radix-64 body, the optional header
 * lines, or the CRC-24 checksum here — that is the job of the OpenPGP
 * decoder.
 */
export function extractPGPArmoredBlock(text: string): string | null {
  const begin = text.indexOf("-----BEGIN PGP MESSAGE-----");
  if (begin < 0) return null;
  const endMarker = "-----END PGP MESSAGE-----";
  const endIdx = text.indexOf(endMarker, begin);
  if (endIdx < 0) return null;
  return text.slice(begin, endIdx + endMarker.length);
}

// ── Inline smoke test (typecheck-only) ──────────────────────────────────────

if (process.env.NODE_ENV === "test") {
  // Compile-time-only smoke shape; never runs in app code paths.
  const enc = buildPGPMimeEncryptedMultipart("Subject: t\r\n\r\nbody", "");
  const sig = buildPGPMimeSignedMultipart("Subject: t\r\n\r\nbody", "");
  const info1: PGPMimeHeaderInfo = parsePGPMimeHeaders(enc.mime);
  const info2: PGPMimeHeaderInfo = parsePGPMimeHeaders(sig.mime);
  const armored: string | null = extractPGPArmoredBlock(enc.mime);
  void info1;
  void info2;
  void armored;
}

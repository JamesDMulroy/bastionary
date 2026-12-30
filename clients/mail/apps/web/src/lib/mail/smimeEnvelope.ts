// apps/web/src/lib/mail/smimeEnvelope.ts
//
// S/MIME envelope helpers (stub). Wraps an inner MIME body in the application/
// pkcs7-mime envelope shell defined by RFC 5751 §3.4.2 (Creating an
// Enveloped-only Message) and exposes the multipart/signed protocol params
// from RFC 5751 §3.4.3 for detached signatures.
//
// IMPORTANT: this module does NOT perform real CMS (RFC 5652) encryption or
// signing. The body is a base64 placeholder of the inner MIME so the rest of
// the BastionaryMail send pipeline (compose → MIME builder → SMTP) can be
// wired end-to-end. A future iteration will swap the placeholder for a real
// CMS EnvelopedData blob produced via WebCrypto / a Rust-WASM CMS module.
//
// Pure TS strict, no new deps.
//
// Created 2026-05-03.

import { encodeBase64Mime } from "./attachments.js";

export interface SMIMEEnvelopeResult {
  mime: string;
  contentType: string;
}

export interface SMIMEEnvelopeParseResult {
  isSMIME: boolean;
  smimeType?: string;
  body: string;
}

/**
 * Build an S/MIME enveloped-data MIME shell around `innerMime`.
 *
 * RFC 5751 §3.4.2 mandates:
 *   Content-Type: application/pkcs7-mime; smime-type=enveloped-data;
 *                 name="smime.p7m"
 *   Content-Transfer-Encoding: base64
 *   Content-Disposition: attachment; filename="smime.p7m"
 *
 * The body MUST be base64-encoded CMS EnvelopedData; this stub instead
 * base64-encodes the inner MIME unchanged. Callers MUST treat the output as
 * non-confidential until the real CMS path lands.
 */
export function buildSMIMEEnvelopeStub(
  innerMime: string,
  recipientCertPem: string,
): SMIMEEnvelopeResult {
  // Touch the cert arg so strict TS doesn't flag it as unused — and so future
  // wiring already matches the real signature.
  void recipientCertPem;

  const utf8 =
    typeof TextEncoder !== "undefined"
      ? new TextEncoder().encode(innerMime)
      : Uint8Array.from(innerMime, (c) => c.charCodeAt(0) & 0xff);
  const body = encodeBase64Mime(utf8);

  const contentType = 'application/pkcs7-mime; smime-type=enveloped-data; name="smime.p7m"';
  const headers = [
    "MIME-Version: 1.0",
    `Content-Type: ${contentType}`,
    "Content-Transfer-Encoding: base64",
    'Content-Disposition: attachment; filename="smime.p7m"',
    "X-BastionaryMail-SMIME-Stub: true",
  ].join("\r\n");

  const mime = `${headers}\r\n\r\n${body}\r\n`;
  return { mime, contentType };
}

/**
 * Detect an S/MIME envelope part and return its raw base64 body. Returns
 * `isSMIME: false` if the top-level Content-Type isn't application/pkcs7-mime
 * or application/x-pkcs7-mime (legacy).
 */
export function parseSMIMEEnvelopePart(mime: string): SMIMEEnvelopeParseResult {
  const sep = mime.indexOf("\r\n\r\n");
  const altSep = mime.indexOf("\n\n");
  let headerEnd = -1;
  let sepLen = 0;
  if (sep >= 0 && (altSep < 0 || sep <= altSep)) {
    headerEnd = sep;
    sepLen = 4;
  } else if (altSep >= 0) {
    headerEnd = altSep;
    sepLen = 2;
  }
  if (headerEnd < 0) return { isSMIME: false, body: "" };
  const headerText = mime.slice(0, headerEnd).replace(/\r?\n[ \t]+/g, " ");
  const body = mime.slice(headerEnd + sepLen);
  const ctMatch = headerText.match(/^Content-Type\s*:\s*([^\r\n]+)/im);
  if (!ctMatch) return { isSMIME: false, body };
  const ctLine = ctMatch[1]!.trim();
  const head = ctLine.split(";")[0]!.trim().toLowerCase();
  const isPkcs7 = head === "application/pkcs7-mime" || head === "application/x-pkcs7-mime";
  if (!isPkcs7) return { isSMIME: false, body };
  const stMatch = ctLine.match(/smime-type\s*=\s*("([^"]+)"|([^\s;]+))/i);
  const smimeType = stMatch ? (stMatch[2] ?? stMatch[3] ?? "").trim() : undefined;
  return { isSMIME: true, smimeType, body };
}

/**
 * Headers for the outer multipart/signed wrapper used by S/MIME detached
 * signatures, per RFC 5751 §3.4.3. The boundary is filled in by the multipart
 * builder; callers merge these with the builder's output.
 *
 * Note: micalg=sha-256 matches the SHOULD recommendation in RFC 5751 §3.4.3.2
 * for new deployments. The signature part itself is content-type
 * application/pkcs7-signature and is added by the signing module.
 */
export function detachedSignaturePartHeaders(): Record<string, string> {
  return {
    "Content-Type": 'multipart/signed; protocol="application/pkcs7-signature"; micalg=sha-256',
    "MIME-Version": "1.0",
  };
}

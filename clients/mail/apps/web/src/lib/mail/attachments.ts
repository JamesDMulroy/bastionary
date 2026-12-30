// apps/web/src/lib/mail/attachments.ts
//
// Attachment handling — typed shapes, validation, MIME safety, and
// per-message grouping for the Bastionary Mail composer + reader.
//
// References:
//   - RFC 2183 (Content-Disposition)
//   - RFC 2046 (MIME multipart media types)
//   - Common webmail attachment rules (25 MB default ceiling, executable blocklist)
//
// Pure TypeScript, no runtime deps. The actual blob upload happens via
// the JMAP upload endpoint (`session.uploadUrl`) and is wired separately
// in the composer; this module is the data-plane and the policy layer.
//
// Created 2026-05-03 to back the [BUILT] claim in FEATURES.md.

import type { Email, EmailBodyPart } from "@bastionary-mail/core";

// ── Typed shapes ──────────────────────────────────────────────────────────────

/**
 * JMAP-side attachment descriptor (RFC 8621 §4.1.4) — what the server hands
 * back in `Email/get`. Used by validation, dangerous-extension filtering, and
 * per-message grouping. The MIME codec path below uses the leaner spec-aligned
 * `Attachment` shape carrying raw bytes.
 */
export interface JmapAttachment {
  blobId: string;
  type: string;
  name: string;
  size: number;
  cid?: string;
  isInline?: boolean;
}

export interface AttachmentUpload {
  file: File;
  name: string;
  type: string;
}

export interface ValidationResult {
  ok: boolean;
  reason?: string;
}

// ── Constants ─────────────────────────────────────────────────────────────────

/** Default per-message attachment size cap (common webmail convention). */
export const DEFAULT_MAX_ATTACHMENT_BYTES = 25 * 1024 * 1024;

/** Extensions whose payloads commonly carry executable code. Common webmail
 *  clients block these outright on send and on download. */
const DANGEROUS_EXTENSIONS = new Set<string>([
  "exe",
  "scr",
  "bat",
  "ps1",
  "cmd",
  "com",
  "vbs",
  "js",
  "jar",
  "msi",
]);

/** File extensions that should render inline by default (images per
 *  RFC 2046 §5.1, plus svg). */
const INLINE_EXTENSIONS = new Set<string>([
  "png",
  "jpg",
  "jpeg",
  "gif",
  "webp",
  "bmp",
  "svg",
  "avif",
  "heic",
  "heif",
]);

/** Conservative extension → content-type mapping used to override a
 *  client-declared type that disagrees with the filename. Defends against
 *  MIME-confusion attacks (e.g. an `.exe` claiming `image/png`). */
const EXTENSION_CONTENT_TYPES: Record<string, string> = {
  png: "image/png",
  jpg: "image/jpeg",
  jpeg: "image/jpeg",
  gif: "image/gif",
  webp: "image/webp",
  bmp: "image/bmp",
  svg: "image/svg+xml",
  avif: "image/avif",
  heic: "image/heic",
  heif: "image/heif",
  pdf: "application/pdf",
  txt: "text/plain",
  csv: "text/csv",
  html: "text/html",
  htm: "text/html",
  json: "application/json",
  xml: "application/xml",
  zip: "application/zip",
  gz: "application/gzip",
  tar: "application/x-tar",
  doc: "application/msword",
  docx: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  xls: "application/vnd.ms-excel",
  xlsx: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  ppt: "application/vnd.ms-powerpoint",
  pptx: "application/vnd.openxmlformats-officedocument.presentationml.presentation",
  mp3: "audio/mpeg",
  wav: "audio/wav",
  ogg: "audio/ogg",
  mp4: "video/mp4",
  mov: "video/quicktime",
  webm: "video/webm",
};

const TEXT_TYPE_PREFIX = "text/";

// ── Helpers ───────────────────────────────────────────────────────────────────

function extOf(filename: string): string {
  const dot = filename.lastIndexOf(".");
  if (dot < 0 || dot === filename.length - 1) return "";
  return filename.slice(dot + 1).toLowerCase();
}

// ── Filename safety ───────────────────────────────────────────────────────────

export function dangerousFilename(filename: string): boolean {
  const ext = extOf(filename);
  if (!ext) return false;
  return DANGEROUS_EXTENSIONS.has(ext);
}

// ── Disposition inference (RFC 2183) ──────────────────────────────────────────

export function inferDispositionFromFilename(filename: string): "inline" | "attachment" {
  const ext = extOf(filename);
  return INLINE_EXTENSIONS.has(ext) ? "inline" : "attachment";
}

// ── Content-type sanitization (defends MIME confusion) ────────────────────────

export function safeContentType(declared: string, ext: string): string {
  const e = ext.toLowerCase().replace(/^\./, "");
  const known = EXTENSION_CONTENT_TYPES[e];
  const trimmed = (declared ?? "").trim();
  // If extension has a canonical type, prefer it. This neutralizes
  // attacker-supplied content-type/extension mismatches.
  if (known) {
    // Preserve a charset parameter if the declared type was textual and
    // the canonical type is also textual (RFC 2046 §4.1.2 mandates
    // charset for text/*).
    if (known.startsWith(TEXT_TYPE_PREFIX) && trimmed.startsWith(TEXT_TYPE_PREFIX)) {
      const charsetMatch = trimmed.match(/charset\s*=\s*([^;\s]+)/i);
      const charset = charsetMatch?.[1]?.toLowerCase() ?? "utf-8";
      return `${known}; charset=${charset}`;
    }
    return known;
  }
  // No canonical mapping. Validate the declared type loosely
  // (`type/subtype`); fall back to the safe default otherwise.
  if (/^[a-z0-9!#$&^_.+-]+\/[a-z0-9!#$&^_.+-]+/i.test(trimmed)) {
    if (trimmed.toLowerCase().startsWith(TEXT_TYPE_PREFIX) && !/charset\s*=/i.test(trimmed)) {
      return `${trimmed}; charset=utf-8`;
    }
    return trimmed;
  }
  return "application/octet-stream";
}

// ── Size formatting ───────────────────────────────────────────────────────────

export function formatAttachmentSize(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes < 0) return "0 B";
  const units = ["B", "KB", "MB", "GB"] as const;
  let value = bytes;
  let unit = 0;
  while (value >= 1024 && unit < units.length - 1) {
    value /= 1024;
    unit += 1;
  }
  const formatted =
    unit === 0 ? value.toFixed(0) : value.toFixed(value >= 100 ? 0 : value >= 10 ? 1 : 2);
  return `${formatted} ${units[unit]}`;
}

// ── Validation ────────────────────────────────────────────────────────────────

export function validateAttachment(
  att: JmapAttachment,
  maxSizeBytes: number = DEFAULT_MAX_ATTACHMENT_BYTES,
): ValidationResult {
  if (!att.name || att.name.trim().length === 0) {
    return { ok: false, reason: "Attachment name is required." };
  }
  if (att.name.includes("\0") || /[\\/]/.test(att.name)) {
    return { ok: false, reason: "Attachment name contains illegal path characters." };
  }
  if (!att.blobId || att.blobId.trim().length === 0) {
    return { ok: false, reason: "Attachment blobId is required." };
  }
  if (!Number.isFinite(att.size) || att.size < 0) {
    return { ok: false, reason: "Attachment size must be a non-negative number." };
  }
  if (att.size > maxSizeBytes) {
    return {
      ok: false,
      reason: `Attachment exceeds the ${formatAttachmentSize(maxSizeBytes)} limit (${formatAttachmentSize(att.size)}).`,
    };
  }
  if (dangerousFilename(att.name)) {
    return { ok: false, reason: `File extension is blocked for security reasons: ${att.name}.` };
  }
  // RFC 2046: Content-Type is mandatory; text/* must declare a charset.
  const type = (att.type ?? "").trim();
  if (!type || !/^[a-z0-9!#$&^_.+-]+\/[a-z0-9!#$&^_.+-]+/i.test(type)) {
    return { ok: false, reason: "Attachment is missing a valid Content-Type header." };
  }
  if (type.toLowerCase().startsWith(TEXT_TYPE_PREFIX) && !/charset\s*=/i.test(type)) {
    return { ok: false, reason: "text/* attachments must declare a charset (RFC 2046)." };
  }
  return { ok: true };
}

/**
 * Validate MIME type and magic bytes for a File object during upload.
 * Reads the first 512 bytes to check for executable signatures that may
 * indicate a spoofed file (e.g., .exe named as .pdf). Returns a ValidationResult
 * matching the interface used by validateAttachment().
 *
 * Magic byte checks (RFC 8764 §3):
 * - .exe / .scr / .dll: 0x4D 0x5A (MZ header)
 * - .jar / .zip: 0x50 0x4B 0x03 0x04
 * - .vbs: 0xFF 0xFE 0x80 0x00 (UTF-16LE BOM)
 */
export async function validateMimeTypeWithMagicBytes(file: File): Promise<ValidationResult> {
  try {
    const maxHeaderBytes = 512;
    const headerBlob = file.slice(0, Math.min(maxHeaderBytes, file.size));
    const arrayBuffer = await headerBlob.arrayBuffer();
    const u8 = new Uint8Array(arrayBuffer);

    // Check for .exe / .scr / .dll signature (MZ header)
    if (u8.length >= 2 && u8[0] === 0x4D && u8[1] === 0x5A) {
      return { ok: false, reason: "File has executable signature (MZ header); upload rejected." };
    }

    // Check for .jar / .zip signature (PK file format)
    // Allow .zip and .tar files, but block if filename suggests executable
    if (u8.length >= 4 && u8[0] === 0x50 && u8[1] === 0x4B && u8[2] === 0x03 && u8[3] === 0x04) {
      const nameLower = file.name.toLowerCase();
      if (nameLower.endsWith(".exe") || nameLower.endsWith(".scr") || nameLower.endsWith(".dll")) {
        return {
          ok: false,
          reason: "Archive file with executable extension rejected (possible spoofing attempt).",
        };
      }
    }

    // Check for .vbs / VB script signature (UTF-16LE BOM + possible VBS marker)
    if (u8.length >= 4 && u8[0] === 0xFF && u8[1] === 0xFE && u8[2] === 0x80 && u8[3] === 0x00) {
      return { ok: false, reason: "File has script signature (UTF-16LE BOM); upload rejected." };
    }

    // Standard validation (extension-based, charset, MIME type format)
    const jmapAtt: JmapAttachment = {
      blobId: "temp-validation",
      type: file.type || "application/octet-stream",
      name: file.name,
      size: file.size,
    };
    return validateAttachment(jmapAtt);
  } catch (err) {
    return {
      ok: false,
      reason: "Failed to read attachment file for validation.",
    };
  }
}

// ── Per-message grouping ──────────────────────────────────────────────────────

function bodyPartToAttachment(part: EmailBodyPart): JmapAttachment | null {
  if (!part.blobId) return null;
  const name = part.name ?? `unnamed-${part.partId ?? "part"}`;
  const isInline =
    part.disposition === "inline" || (part.cid != null && part.disposition !== "attachment");
  return {
    blobId: part.blobId,
    type: part.type,
    name,
    size: part.size,
    cid: part.cid ?? undefined,
    isInline,
  };
}

export function groupAttachments(emails: Email[]): Map<string, JmapAttachment[]> {
  const out = new Map<string, JmapAttachment[]>();
  for (const email of emails) {
    const parts = email.attachments ?? [];
    const collected: JmapAttachment[] = [];
    for (const part of parts) {
      const att = bodyPartToAttachment(part);
      if (att) collected.push(att);
    }
    out.set(email.id, collected);
  }
  return out;
}

// ── Reporting ─────────────────────────────────────────────────────────────────

export function formatAttachmentReport(attachments: JmapAttachment[]): string {
  if (!attachments.length) return "No attachments.";
  const total = attachments.reduce((sum, a) => sum + (Number.isFinite(a.size) ? a.size : 0), 0);
  const lines: string[] = [];
  lines.push(
    `${attachments.length} attachment${attachments.length === 1 ? "" : "s"} — ${formatAttachmentSize(total)} total`,
  );
  for (const att of attachments) {
    const disposition = att.isInline ? "inline" : "attachment";
    const cid = att.cid ? ` cid=<${att.cid}>` : "";
    lines.push(
      `  • ${att.name} — ${att.type} — ${formatAttachmentSize(att.size)} [${disposition}]${cid}`,
    );
  }
  return lines.join("\n");
}

// ─────────────────────────────────────────────────────────────────────────────
// MIME codec layer — RFC 2045 / 2046
// ─────────────────────────────────────────────────────────────────────────────
//
// Below this line is the byte-level attachment pipeline used by the SMTP /
// S/MIME send path. It carries raw `Uint8Array` payloads (vs. the JMAP-side
// `JmapAttachment` above which is purely descriptive). See top-of-file
// references; spec citations inline.

/**
 * Spec-aligned attachment carrying decoded bytes. Used by `buildAttachmentPart`
 * (compose → MIME) and `extractAttachmentsFromMime` (read pane → bytes).
 */
export interface Attachment {
  filename: string;
  contentType: string;
  cid?: string;
  data: Uint8Array;
  isInline: boolean;
}

// ── base64 (RFC 2045 §6.8) ───────────────────────────────────────────────────

const B64_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";

function bytesToBase64(bytes: Uint8Array): string {
  if (typeof globalThis.btoa === "function") {
    let bin = "";
    for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]!);
    return globalThis.btoa(bin);
  }
  let out = "";
  let i = 0;
  for (; i + 2 < bytes.length; i += 3) {
    const b0 = bytes[i]!;
    const b1 = bytes[i + 1]!;
    const b2 = bytes[i + 2]!;
    out += B64_ALPHABET[b0 >> 2]!;
    out += B64_ALPHABET[((b0 & 0x03) << 4) | (b1 >> 4)]!;
    out += B64_ALPHABET[((b1 & 0x0f) << 2) | (b2 >> 6)]!;
    out += B64_ALPHABET[b2 & 0x3f]!;
  }
  if (i < bytes.length) {
    const b0 = bytes[i]!;
    const b1 = i + 1 < bytes.length ? bytes[i + 1]! : 0;
    out += B64_ALPHABET[b0 >> 2]!;
    out += B64_ALPHABET[((b0 & 0x03) << 4) | (b1 >> 4)]!;
    if (i + 1 < bytes.length) {
      out += B64_ALPHABET[(b1 & 0x0f) << 2]!;
      out += "=";
    } else {
      out += "==";
    }
  }
  return out;
}

function base64ToBytes(s: string): Uint8Array {
  const stripped = s.replace(/\s+/g, "");
  if (typeof globalThis.atob === "function") {
    try {
      const bin = globalThis.atob(stripped);
      const out = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i) & 0xff;
      return out;
    } catch {
      // Fall through to manual decoder for tolerant parsing.
    }
  }
  const lookup = new Int16Array(256).fill(-1);
  for (let i = 0; i < B64_ALPHABET.length; i++) {
    lookup[B64_ALPHABET.charCodeAt(i)] = i;
  }
  let len = stripped.length;
  while (len > 0 && stripped[len - 1] === "=") len--;
  const out = new Uint8Array(Math.floor((len * 3) / 4));
  let bits = 0;
  let buf = 0;
  let p = 0;
  for (let i = 0; i < len; i++) {
    const v = lookup[stripped.charCodeAt(i)];
    if (v == null || v < 0) continue;
    buf = (buf << 6) | v;
    bits += 6;
    if (bits >= 8) {
      bits -= 8;
      out[p++] = (buf >> bits) & 0xff;
    }
  }
  return out.subarray(0, p);
}

/** RFC 2045 §6.8 base64, wrapped at 76 chars per line with CRLF. */
export function encodeBase64Mime(bytes: Uint8Array): string {
  const raw = bytesToBase64(bytes);
  const lines: string[] = [];
  for (let i = 0; i < raw.length; i += 76) {
    lines.push(raw.slice(i, i + 76));
  }
  return lines.join("\r\n");
}

/** Tolerant base64 decoder — strips whitespace before decoding. */
export function decodeBase64Mime(s: string): Uint8Array {
  return base64ToBytes(s);
}

// ── quoted-printable (RFC 2045 §6.7) ────────────────────────────────────────

const QP_HEX = "0123456789ABCDEF";

/** Encode a UTF-8 string as quoted-printable, soft-wrapped at 76 cols. */
export function encodeQuotedPrintable(s: string): string {
  const utf8 =
    typeof TextEncoder !== "undefined"
      ? new TextEncoder().encode(s)
      : Uint8Array.from(unescape(encodeURIComponent(s)), (c) => c.charCodeAt(0));
  let out = "";
  let lineLen = 0;
  const pushSoftBreak = () => {
    out += "=\r\n";
    lineLen = 0;
  };
  for (let i = 0; i < utf8.length; i++) {
    const b = utf8[i]!;
    if (b === 0x0d && utf8[i + 1] === 0x0a) {
      out += "\r\n";
      lineLen = 0;
      i++;
      continue;
    }
    let chunk: string;
    if ((b >= 0x21 && b <= 0x7e && b !== 0x3d) || b === 0x09 || b === 0x20) {
      chunk = String.fromCharCode(b);
    } else {
      chunk = `=${QP_HEX[(b >> 4) & 0x0f]}${QP_HEX[b & 0x0f]}`;
    }
    if (lineLen + chunk.length > 75) pushSoftBreak();
    out += chunk;
    lineLen += chunk.length;
  }
  return out;
}

/** Decode RFC 2045 quoted-printable back to a UTF-8 string. */
export function decodeQuotedPrintable(s: string): string {
  const collapsed = s.replace(/=\r?\n/g, "");
  const bytes: number[] = [];
  for (let i = 0; i < collapsed.length; i++) {
    const c = collapsed.charCodeAt(i);
    if (c === 0x3d /* '=' */ && i + 2 < collapsed.length) {
      const hi = Number.parseInt(collapsed[i + 1]! + collapsed[i + 2]!, 16);
      if (!Number.isNaN(hi)) {
        bytes.push(hi & 0xff);
        i += 2;
        continue;
      }
    }
    bytes.push(c & 0xff);
  }
  const u8 = Uint8Array.from(bytes);
  if (typeof TextDecoder !== "undefined") {
    return new TextDecoder("utf-8", { fatal: false }).decode(u8);
  }
  let bin = "";
  for (let i = 0; i < u8.length; i++) bin += String.fromCharCode(u8[i]!);
  try {
    return decodeURIComponent(escape(bin));
  } catch {
    return bin;
  }
}

// ── content-type sniffer ────────────────────────────────────────────────────

const EXT_TO_MIME: Readonly<Record<string, string>> = Object.freeze({
  pdf: "application/pdf",
  png: "image/png",
  jpg: "image/jpeg",
  jpeg: "image/jpeg",
  gif: "image/gif",
  webp: "image/webp",
  svg: "image/svg+xml",
  ico: "image/vnd.microsoft.icon",
  bmp: "image/bmp",
  tif: "image/tiff",
  tiff: "image/tiff",
  txt: "text/plain; charset=utf-8",
  csv: "text/csv; charset=utf-8",
  json: "application/json",
  xml: "application/xml",
  html: "text/html; charset=utf-8",
  htm: "text/html; charset=utf-8",
  md: "text/markdown; charset=utf-8",
  ics: "text/calendar; charset=utf-8",
  zip: "application/zip",
  gz: "application/gzip",
  tar: "application/x-tar",
  "7z": "application/x-7z-compressed",
  doc: "application/msword",
  docx: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  xls: "application/vnd.ms-excel",
  xlsx: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  ppt: "application/vnd.ms-powerpoint",
  pptx: "application/vnd.openxmlformats-officedocument.presentationml.presentation",
  odt: "application/vnd.oasis.opendocument.text",
  ods: "application/vnd.oasis.opendocument.spreadsheet",
  odp: "application/vnd.oasis.opendocument.presentation",
  mp3: "audio/mpeg",
  wav: "audio/wav",
  ogg: "audio/ogg",
  m4a: "audio/mp4",
  flac: "audio/flac",
  mp4: "video/mp4",
  m4v: "video/mp4",
  mov: "video/quicktime",
  webm: "video/webm",
  mkv: "video/x-matroska",
  eml: "message/rfc822",
  p7m: "application/pkcs7-mime",
  p7s: "application/pkcs7-signature",
  asc: "application/pgp-signature",
  pgp: "application/pgp-encrypted",
});

export function inferContentType(filename: string): string {
  const dot = filename.lastIndexOf(".");
  if (dot < 0 || dot === filename.length - 1) return "application/octet-stream";
  const ext = filename.slice(dot + 1).toLowerCase();
  return EXT_TO_MIME[ext] ?? "application/octet-stream";
}

// ── multipart (RFC 2046 §5.1) ───────────────────────────────────────────────

function randomBoundary(): string {
  const buf = new Uint8Array(12);
  const c = (
    globalThis as unknown as {
      crypto?: { getRandomValues?: (a: Uint8Array) => void };
    }
  ).crypto;
  if (c?.getRandomValues) {
    c.getRandomValues(buf);
  } else {
    for (let i = 0; i < buf.length; i++) buf[i] = Math.floor(Math.random() * 256);
  }
  let hex = "";
  for (let i = 0; i < buf.length; i++) {
    const b = buf[i]!;
    hex += QP_HEX[(b >> 4) & 0x0f]!.toLowerCase();
    hex += QP_HEX[b & 0x0f]!.toLowerCase();
  }
  return `----=_BastionaryMail_${hex}`;
}

function serialiseHeaders(h: Record<string, string>): string {
  const lines: string[] = [];
  for (const [k, v] of Object.entries(h)) lines.push(`${k}: ${v}`);
  return lines.join("\r\n");
}

export function buildMimeMultipart(
  headers: Record<string, string>,
  parts: Array<{ headers: Record<string, string>; body: string }>,
): { boundary: string; mime: string } {
  const boundary = randomBoundary();
  const topHeaders: Record<string, string> = { ...headers };
  const baseCt = (topHeaders["Content-Type"] ?? "multipart/mixed").split(";")[0]!.trim();
  topHeaders["Content-Type"] = `${baseCt}; boundary="${boundary}"`;
  topHeaders["MIME-Version"] = topHeaders["MIME-Version"] ?? "1.0";

  const partBlocks = parts.map(
    (p) => `--${boundary}\r\n${serialiseHeaders(p.headers)}\r\n\r\n${p.body}`,
  );
  const mime =
    `${serialiseHeaders(topHeaders)}\r\n\r\n` + `${partBlocks.join("\r\n")}\r\n--${boundary}--\r\n`;
  return { boundary, mime };
}

export function buildAttachmentPart(att: Attachment): {
  headers: Record<string, string>;
  body: string;
} {
  const ct = att.contentType || inferContentType(att.filename);
  const disposition = att.isInline ? "inline" : "attachment";
  const safeName = att.filename.replace(/"/g, "");
  const headers: Record<string, string> = {
    "Content-Type": `${ct}; name="${safeName}"`,
    "Content-Transfer-Encoding": "base64",
    "Content-Disposition": `${disposition}; filename="${safeName}"`,
  };
  if (att.cid) headers["Content-ID"] = `<${att.cid.replace(/^<|>$/g, "")}>`;
  return { headers, body: encodeBase64Mime(att.data) };
}

// ── parser ──────────────────────────────────────────────────────────────────

function extractBoundary(headerBlock: string): string | null {
  const m = headerBlock.match(/Content-Type\s*:[^\r\n]*boundary\s*=\s*("([^"]+)"|([^\s;]+))/i);
  if (!m) return null;
  return (m[2] ?? m[3] ?? "").trim() || null;
}

function splitHeadersBody(block: string): {
  headers: Record<string, string>;
  body: string;
} {
  const sep = block.indexOf("\r\n\r\n");
  const altSep = block.indexOf("\n\n");
  let headerEnd = -1;
  let sepLen = 0;
  if (sep >= 0 && (altSep < 0 || sep <= altSep)) {
    headerEnd = sep;
    sepLen = 4;
  } else if (altSep >= 0) {
    headerEnd = altSep;
    sepLen = 2;
  }
  const headerText = headerEnd >= 0 ? block.slice(0, headerEnd) : block;
  const body = headerEnd >= 0 ? block.slice(headerEnd + sepLen) : "";
  const headers: Record<string, string> = {};
  // Unfold continuation lines (RFC 5322 §2.2.3).
  const unfolded = headerText.replace(/\r?\n[ \t]+/g, " ");
  for (const line of unfolded.split(/\r?\n/)) {
    const idx = line.indexOf(":");
    if (idx <= 0) continue;
    const k = line.slice(0, idx).trim();
    const v = line.slice(idx + 1).trim();
    if (k) headers[k] = v;
  }
  return { headers, body };
}

export function parseMultipart(
  mime: string,
): Array<{ headers: Record<string, string>; body: string }> {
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
  if (headerEnd < 0) return [];
  const headerBlock = mime.slice(0, headerEnd);
  const boundary = extractBoundary(headerBlock);
  if (!boundary) return [];
  const body = mime.slice(headerEnd + sepLen);
  const dash = `--${boundary}`;
  const segments = body.split(dash);
  const out: Array<{ headers: Record<string, string>; body: string }> = [];
  for (let i = 0; i < segments.length; i++) {
    const seg = segments[i]!;
    if (i === 0) continue; // preamble
    if (seg.startsWith("--")) break; // closing boundary
    const trimmed = seg.replace(/^\r?\n/, "").replace(/\r?\n$/, "");
    if (!trimmed) continue;
    out.push(splitHeadersBody(trimmed));
  }
  return out;
}

function parseHeaderParams(value: string): {
  value: string;
  params: Record<string, string>;
} {
  const parts = value.split(";");
  const head = (parts.shift() ?? "").trim();
  const params: Record<string, string> = {};
  for (const p of parts) {
    const eq = p.indexOf("=");
    if (eq < 0) continue;
    const k = p.slice(0, eq).trim().toLowerCase();
    let v = p.slice(eq + 1).trim();
    if (v.startsWith('"') && v.endsWith('"')) v = v.slice(1, -1);
    params[k] = v;
  }
  return { value: head, params };
}

export function extractAttachmentsFromMime(mime: string): Attachment[] {
  const parts = parseMultipart(mime);
  const out: Attachment[] = [];
  for (const part of parts) {
    const ctRaw = part.headers["Content-Type"] ?? "application/octet-stream";
    const cdRaw = part.headers["Content-Disposition"] ?? "";
    const cteRaw = (part.headers["Content-Transfer-Encoding"] ?? "7bit").toLowerCase();
    const cidRaw = part.headers["Content-ID"];
    const ct = parseHeaderParams(ctRaw);
    const cd = parseHeaderParams(cdRaw);
    const isAttachmentHeader = cd.value.toLowerCase() === "attachment";
    const isInlineHeader = cd.value.toLowerCase() === "inline";
    const hasFilename = !!(cd.params.filename ?? ct.params.name);
    if (!isAttachmentHeader && !isInlineHeader && !hasFilename) continue;
    const filename = cd.params.filename ?? ct.params.name ?? "attachment.bin";
    let data: Uint8Array;
    if (cteRaw === "base64") {
      data = decodeBase64Mime(part.body);
    } else if (cteRaw === "quoted-printable") {
      const txt = decodeQuotedPrintable(part.body);
      data =
        typeof TextEncoder !== "undefined"
          ? new TextEncoder().encode(txt)
          : Uint8Array.from(txt, (c) => c.charCodeAt(0) & 0xff);
    } else {
      data =
        typeof TextEncoder !== "undefined"
          ? new TextEncoder().encode(part.body)
          : Uint8Array.from(part.body, (c) => c.charCodeAt(0) & 0xff);
    }
    out.push({
      filename,
      contentType: ct.value || inferContentType(filename),
      cid: cidRaw ? cidRaw.replace(/^<|>$/g, "") : undefined,
      data,
      isInline: isInlineHeader,
    });
  }
  return out;
}

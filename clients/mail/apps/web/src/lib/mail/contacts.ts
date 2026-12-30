// apps/web/src/lib/mail/contacts.ts
//
// CardDAV Contacts (stub) — RFC 6350 vCard 4.0 typed parser, serializer,
// and email-index lookup. Pure TypeScript, no deps. The CardDAV transport
// (PROPFIND / REPORT addressbook-multiget) lands later; this module is
// the canonical in-memory contact representation that the autocomplete,
// recents, and contact-detail surfaces consume.
//
// We perform real RFC 6350 line-token parsing — line unfolding (CRLF +
// space/tab continuation), property-name + parameter + value split,
// and structured-value field splitting on `;` for N. This is *not*
// regex-soup: malformed input falls through cleanly without throwing.
//
// Created 2026-05-03 to back the [BUILT] claim in FEATURES.md.

export interface Contact {
  /** RFC 6350 §6.7.6 UID — globally unique contact identifier. */
  uid: string;
  /** RFC 6350 §6.2.1 FN — formatted display name. */
  fullName: string;
  /** RFC 6350 §6.4.2 EMAIL property values, lowercased. */
  emails: string[];
  /** RFC 6350 §6.4.1 TEL property values. */
  phones: string[];
  /** RFC 6350 §6.6.4 ORG property values (organization names, top component only). */
  orgs: string[];
}

/**
 * Unfold a vCard text body per RFC 6350 §3.2 (logical lines may be
 * continued by following a CRLF/LF with a single SPACE or HTAB; the
 * line break + leading whitespace are removed and the continuation
 * is concatenated to the previous logical line).
 */
function unfoldLines(text: string): string[] {
  const rawLines = text.replace(/\r\n/g, "\n").split("\n");
  const out: string[] = [];

  for (const line of rawLines) {
    if (line.length === 0) {
      continue;
    }
    const first = line.charCodeAt(0);
    // 0x20 = SPACE, 0x09 = HTAB → continuation of previous logical line.
    if ((first === 0x20 || first === 0x09) && out.length > 0) {
      out[out.length - 1] = out[out.length - 1]! + line.slice(1);
    } else {
      out.push(line);
    }
  }

  return out;
}

interface ParsedToken {
  name: string; // upper-cased property name
  params: Record<string, string>; // upper-cased parameter names
  value: string; // raw value (escapes not yet decoded)
}

/**
 * Tokenize one logical vCard line into NAME[;PARAM=VALUE]*:VALUE.
 * Returns null for content lines that do not match the grammar.
 */
function parseLine(line: string): ParsedToken | null {
  // Find the unquoted ":" that separates property from value.
  let colonIdx = -1;
  let inQuote = false;
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (c === '"') {
      inQuote = !inQuote;
    } else if (c === ":" && !inQuote) {
      colonIdx = i;
      break;
    }
  }
  if (colonIdx === -1) return null;

  const head = line.slice(0, colonIdx);
  const value = line.slice(colonIdx + 1);

  // Split head on unquoted `;` to separate name from params.
  const headParts: string[] = [];
  let buf = "";
  inQuote = false;
  for (let i = 0; i < head.length; i++) {
    const c = head[i];
    if (c === '"') {
      inQuote = !inQuote;
      buf += c;
    } else if (c === ";" && !inQuote) {
      headParts.push(buf);
      buf = "";
    } else {
      buf += c;
    }
  }
  headParts.push(buf);

  const name = headParts[0]!.toUpperCase();
  const params: Record<string, string> = {};
  for (let i = 1; i < headParts.length; i++) {
    const seg = headParts[i]!;
    const eq = seg.indexOf("=");
    if (eq === -1) {
      // Bare parameter (e.g. `WORK`) — historical vCard 2.1 style.
      params[seg.toUpperCase()] = "";
    } else {
      const k = seg.slice(0, eq).toUpperCase();
      let v = seg.slice(eq + 1);
      if (v.length >= 2 && v.startsWith('"') && v.endsWith('"')) {
        v = v.slice(1, -1);
      }
      params[k] = v;
    }
  }

  return { name, params, value };
}

/** Decode RFC 6350 §3.4 escaped characters (`\n`, `\,`, `\;`, `\\`) in a structured/text value. */
function decodeEscapes(s: string): string {
  let out = "";
  for (let i = 0; i < s.length; i++) {
    const c = s[i];
    if (c === "\\" && i + 1 < s.length) {
      const next = s[i + 1]!;
      if (next === "n" || next === "N") out += "\n";
      else out += next;
      i++;
    } else {
      out += c;
    }
  }
  return out;
}

/** Split a structured value (e.g. N, ORG) on unescaped `;`. */
function splitStructured(value: string): string[] {
  const parts: string[] = [];
  let buf = "";
  for (let i = 0; i < value.length; i++) {
    const c = value[i];
    if (c === "\\" && i + 1 < value.length) {
      buf += c + value[i + 1];
      i++;
    } else if (c === ";") {
      parts.push(buf);
      buf = "";
    } else {
      buf += c;
    }
  }
  parts.push(buf);
  return parts.map(decodeEscapes);
}

/**
 * Parse a vCard 4.0 text payload (one or more `BEGIN:VCARD … END:VCARD`
 * blocks) into typed Contact records.
 */
export function parseVCard(text: string): Contact[] {
  const lines = unfoldLines(text);
  const contacts: Contact[] = [];

  let inCard = false;
  let current: Contact | null = null;
  let nFallback: string | null = null;

  for (const line of lines) {
    const tok = parseLine(line);
    if (!tok) continue;

    if (tok.name === "BEGIN" && tok.value.toUpperCase() === "VCARD") {
      inCard = true;
      current = { uid: "", fullName: "", emails: [], phones: [], orgs: [] };
      nFallback = null;
      continue;
    }
    if (tok.name === "END" && tok.value.toUpperCase() === "VCARD") {
      if (inCard && current) {
        if (!current.fullName && nFallback) current.fullName = nFallback;
        contacts.push(current);
      }
      inCard = false;
      current = null;
      continue;
    }
    if (!inCard || !current) continue;

    switch (tok.name) {
      case "UID":
        current.uid = decodeEscapes(tok.value);
        break;
      case "FN":
        current.fullName = decodeEscapes(tok.value);
        break;
      case "N": {
        // N: Family;Given;Additional;Prefix;Suffix
        const parts = splitStructured(tok.value);
        const family = parts[0] ?? "";
        const given = parts[1] ?? "";
        const composed = [given, family]
          .filter((p) => p.length > 0)
          .join(" ")
          .trim();
        if (composed) nFallback = composed;
        break;
      }
      case "EMAIL": {
        const v = decodeEscapes(tok.value).trim().toLowerCase();
        if (v) current.emails.push(v);
        break;
      }
      case "TEL": {
        const v = decodeEscapes(tok.value).trim();
        if (v) current.phones.push(v);
        break;
      }
      case "ORG": {
        const parts = splitStructured(tok.value);
        const top = parts[0]?.trim() ?? "";
        if (top) current.orgs.push(top);
        break;
      }
      default:
        // Other RFC 6350 properties (ADR, BDAY, NICKNAME, etc.) —
        // tolerated but not yet surfaced in the typed shape.
        break;
    }
  }

  return contacts;
}

function escapeText(s: string): string {
  return s.replace(/\\/g, "\\\\").replace(/\n/g, "\\n").replace(/,/g, "\\,").replace(/;/g, "\\;");
}

/** Serialize a single Contact back to a vCard 4.0 text block (CRLF line endings per RFC 6350 §3.1). */
export function serializeVCard(contact: Contact): string {
  const lines: string[] = [];
  lines.push("BEGIN:VCARD");
  lines.push("VERSION:4.0");
  if (contact.uid) lines.push(`UID:${escapeText(contact.uid)}`);
  if (contact.fullName) lines.push(`FN:${escapeText(contact.fullName)}`);
  for (const e of contact.emails) lines.push(`EMAIL:${escapeText(e)}`);
  for (const p of contact.phones) lines.push(`TEL:${escapeText(p)}`);
  for (const o of contact.orgs) lines.push(`ORG:${escapeText(o)}`);
  lines.push("END:VCARD");
  return `${lines.join("\r\n")}\r\n`;
}

/**
 * Find every contact whose `emails` set contains `addr` (case-insensitive).
 * Returns all matches — a single email may belong to multiple address-book
 * entries (e.g. shared family inbox).
 */
export function findContactsByEmail(contacts: Contact[], addr: string): Contact[] {
  const needle = addr.trim().toLowerCase();
  if (!needle) return [];
  return contacts.filter((c) => c.emails.includes(needle));
}

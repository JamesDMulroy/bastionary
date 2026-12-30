import { simpleParser } from "mailparser";
import type { AddressObject, ParsedMail } from "mailparser";
import { sanitizeHtml } from "./sanitize";

export interface ParsedAddress {
  name: string;
  address: string;
}

export interface ParsedAttachment {
  filename: string;
  contentType: string;
  size: number;
  contentId: string | null;
  content: Buffer;
}

export interface ParsedMimeMessage {
  messageId: string | null;
  subject: string;
  from: ParsedAddress[];
  to: ParsedAddress[];
  cc: ParsedAddress[];
  bcc: ParsedAddress[];
  date: Date | null;
  inReplyTo: string | null;
  references: string[];
  text: string;
  html: string | null;
  attachments: ParsedAttachment[];
}

function normalizeAddresses(input?: AddressObject | AddressObject[]): ParsedAddress[] {
  if (!input) return [];
  const arr = Array.isArray(input) ? input : [input];
  const out: ParsedAddress[] = [];
  for (const obj of arr) {
    for (const entry of obj.value) {
      if (entry.address) {
        out.push({ name: entry.name || "", address: entry.address });
      }
    }
  }
  return out;
}

function normalizeReferences(input?: string | string[]): string[] {
  if (!input) {
    return [];
  }
  if (typeof input === "string") {
    return [input];
  }
  return input;
}

/**
 * Parse MIME message from raw RFC 5822 email format.
 *
 * CHARSET HANDLING:
 * - mailparser v3.7.1+ automatically detects and respects declared charset in MIME headers
 * - Content-Type: text/plain; charset=ISO-8859-1 is decoded via iconv-lite
 * - UTF-8 is default and assumed for missing charset declarations
 * - Encoding attacks (null-byte injection, UTF-7 abuse) are mitigated:
 *   1. mailparser rejects invalid UTF-8 sequences
 *   2. HTML content is sanitized via isomorphic-dompurify
 *   3. Attachment filenames are sanitized in caller via sanitizeFilename()
 *
 * @param raw - RFC 5822 email source (string or Buffer)
 * @returns Parsed message with normalized headers, bodies, and attachments
 */
export async function parseMime(raw: string | Buffer): Promise<ParsedMimeMessage> {
  const mail: ParsedMail = await simpleParser(raw);
  return {
    messageId: mail.messageId ?? null,
    subject: mail.subject || "",
    from: normalizeAddresses(mail.from),
    to: normalizeAddresses(mail.to),
    cc: normalizeAddresses(mail.cc),
    bcc: normalizeAddresses(mail.bcc),
    date: mail.date ?? null,
    inReplyTo: mail.inReplyTo ?? null,
    references: normalizeReferences(mail.references),
    text: mail.text || "",
    html: typeof mail.html === "string" && mail.html.length > 0 ? sanitizeHtml(mail.html) : null,
    attachments: mail.attachments.map((attachment) => ({
      filename: attachment.filename || "",
      contentType: attachment.contentType,
      size: attachment.size,
      contentId: attachment.contentId || null,
      content: attachment.content,
    })),
  };
}

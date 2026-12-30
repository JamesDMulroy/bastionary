// JMAP Email view: maps a stored email record to the RFC 8621 Email shape
// (body parts, bodyValues, header projections).

import { toIso, listMap } from "./common.mjs";

// Build the RFC 8621 body view (parts + bodyValues) from the stored text/html
// strings and the attachment list (each attachment is a stored blob).
export function bodyView(e, fetchText, fetchHtml) {
  const parts = [];
  let textPart = null;
  let htmlPart = null;
  if (e.textBody != null) {
    textPart = {
      partId: "text", blobId: `${e.id}-text`, size: Buffer.byteLength(e.textBody),
      headers: null, name: null, type: "text/plain", charset: "utf-8",
      disposition: null, cid: null, language: null, location: null, subParts: null,
    };
    parts.push(textPart);
  }
  if (e.htmlBody != null) {
    htmlPart = {
      partId: "html", blobId: `${e.id}-html`, size: Buffer.byteLength(e.htmlBody),
      headers: null, name: null, type: "text/html", charset: "utf-8",
      disposition: null, cid: null, language: null, location: null, subParts: null,
    };
    parts.push(htmlPart);
  }
  const multipart = (type, subParts) => ({
    partId: null, blobId: null, size: 0, headers: null, name: null,
    type, charset: null, disposition: null, cid: null,
    language: null, location: null, subParts,
  });
  const body =
    parts.length === 0 ? null
    : parts.length === 1 ? parts[0]
    : multipart("multipart/alternative", parts);
  const attachments = (e.attachments ?? []).map((a, i) => ({
    partId: `att${i + 1}`, blobId: a.blobId, size: a.size ?? 0,
    headers: null, name: a.name ?? null, type: a.type, charset: null,
    disposition: a.disposition ?? "attachment", cid: a.cid ?? null,
    language: null, location: null, subParts: null,
  }));
  const bodyStructure = attachments.length
    ? multipart("multipart/mixed", [...(body ? [body] : []), ...attachments])
    : body;

  const bodyValues = {};
  if (fetchText && textPart) bodyValues[textPart.partId] = { value: e.textBody, isEncodingProblem: false, isTruncated: false };
  if (fetchHtml && htmlPart) bodyValues[htmlPart.partId] = { value: e.htmlBody, isEncodingProblem: false, isTruncated: false };

  return {
    bodyStructure,
    textBody: textPart ? [textPart] : htmlPart ? [htmlPart] : [],
    htmlBody: htmlPart ? [htmlPart] : textPart ? [textPart] : [],
    attachments,
    bodyValues,
  };
}

export function projectedHeader(e, property) {
  const match = String(property).match(/^header:([^:]+):asText(?::all)?$/i);
  if (!match || match[1].toLowerCase() !== "authentication-results") return undefined;
  const values = Array.isArray(e.authenticationResults) ? e.authenticationResults : [];
  return /:all$/i.test(property) ? [...values] : (values[0] ?? null);
}

// Map a stored email record to a JMAP Email. `properties` (when a non-empty array)
// projects the output; supported header:* properties are derived from durable data.
export function toJmapEmail(e, opts = {}) {
  const { properties, fetchTextBodyValues = false, fetchHTMLBodyValues = false } = opts;
  const body = bodyView(e, fetchTextBodyValues, fetchHTMLBodyValues);
  const full = {
    id: e.id,
    blobId: e.blobId ?? `${e.id}-raw`,
    threadId: e.threadId ?? null,
    mailboxIds: listMap(e.mailboxIds),
    keywords: listMap(e.keywords),
    size: e.size ?? 0,
    receivedAt: toIso(e.receivedAt),
    sentAt: toIso(e.sentAt),
    messageId: e.messageId ? [e.messageId] : null,
    inReplyTo: e.inReplyTo ? [e.inReplyTo] : null,
    references: e.references && e.references.length ? e.references : null,
    sender: e.sender ?? null,
    from: e.from ?? [],
    to: e.to ?? [],
    cc: e.cc ?? null,
    bcc: e.bcc ?? null,
    replyTo: e.replyTo ?? null,
    subject: e.subject ?? null,
    preview: e.preview ?? "",
    hasAttachment: !!e.hasAttachment,
    bodyStructure: body.bodyStructure,
    textBody: body.textBody,
    htmlBody: body.htmlBody,
    attachments: body.attachments,
    bodyValues: body.bodyValues,
  };
  if (!Array.isArray(properties) || properties.length === 0) return full;
  const out = { id: e.id };
  for (const p of properties) {
    const header = projectedHeader(e, p);
    out[p] = p in full ? full[p] : header === undefined ? null : header;
  }
  return out;
}

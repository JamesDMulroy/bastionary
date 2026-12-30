import { toEpoch } from "./common.mjs";
import { attachmentMeta } from "../store/blobs.mjs";

// Apply a JMAP Email/set patch to derive the next keywords[] + mailboxIds[].
export function applyEmailPatch(current, patch) {
  let keywords = new Set(current.keywords ?? []);
  let mailboxIds = new Set(current.mailboxIds ?? []);
  for (const [key, val] of Object.entries(patch ?? {})) {
    if (key === "keywords" && val && typeof val === "object") {
      keywords = new Set(Object.entries(val).filter(([, v]) => v).map(([k]) => k));
    } else if (key === "mailboxIds" && val && typeof val === "object") {
      mailboxIds = new Set(Object.entries(val).filter(([, v]) => v).map(([k]) => k));
    } else if (key.startsWith("keywords/")) {
      const k = key.slice("keywords/".length);
      if (val) keywords.add(k); else keywords.delete(k);
    } else if (key.startsWith("mailboxIds/")) {
      const m = key.slice("mailboxIds/".length);
      if (val) mailboxIds.add(m); else mailboxIds.delete(m);
    }
  }
  return { keywords: [...keywords], mailboxIds: [...mailboxIds] };
}

// Extract a body part's string value from an EmailSetCreate (textBody/htmlBody
// reference partIds; bodyValues carries the actual text).
export function bodyString(props, parts) {
  const partId = Array.isArray(parts) && parts[0] ? parts[0].partId : null;
  const v = partId && props.bodyValues ? props.bodyValues[partId] : null;
  return v && typeof v.value === "string" ? v.value : null;
}

// Thrown when an EmailSetCreate/patch names a blob the account does not hold.
export class InvalidAttachmentError extends Error {
  constructor(message) {
    super(message);
    this.name = "InvalidAttachmentError";
    this.properties = ["attachments"];
  }
}

const MAX_ATTACHMENTS = 100;

// Resolve client attachment parts ({blobId, name, type, disposition, cid}) against
// the account's stored blobs; size and type come from the stored blob.
export function resolveAttachments(list, getBlob) {
  if (list == null) return [];
  if (!Array.isArray(list) || list.length > MAX_ATTACHMENTS) throw new InvalidAttachmentError("attachments must be a list of at most 100 parts");
  return list.map((part) => {
    const blob = part && typeof part.blobId === "string" && getBlob ? getBlob(part.blobId) : null;
    if (!blob) throw new InvalidAttachmentError(`unknown blobId ${String(part?.blobId ?? "")}`.slice(0, 120));
    return attachmentMeta({
      blobId: part.blobId,
      name: part.name ?? null,
      type: part.type || blob.type,
      size: blob.size,
      disposition: part.disposition,
      cid: part.cid ?? null,
    });
  });
}

// Translate a client EmailSetCreate (or full-body update patch) into store content
// fields. keywords/mailboxIds are handled separately by applyEmailPatch. getBlob
// (blobId => {type,size}|null) checks that every attachment is a stored blob.
export function contentFromProps(props, getBlob = null) {
  const fields = {};
  for (const k of ["subject", "from", "to", "cc", "bcc", "sender", "replyTo", "inReplyTo", "references"]) {
    if (props[k] !== undefined) fields[k] = props[k];
  }
  const text = bodyString(props, props.textBody);
  const html = bodyString(props, props.htmlBody);
  if (text !== null) fields.textBody = text;
  if (html !== null) fields.htmlBody = html;
  if (props.attachments !== undefined) {
    fields.attachments = resolveAttachments(props.attachments, getBlob);
    fields.hasAttachment = fields.attachments.length > 0;
  }
  return fields;
}

// True when an Email/set update patch carries message CONTENT (compose autosave/edit)
// as opposed to a pure keyword/mailbox flag change.
export function hasContent(patch) {
  return ["subject", "from", "to", "cc", "bcc", "sender", "replyTo", "textBody", "htmlBody", "bodyValues", "attachments"]
    .some((k) => k in (patch ?? {}));
}

// Normalize a client EmailQueryFilter (ISO dates, aliases) to the numeric core filter.
export function normalizeFilter(filter) {
  if (!filter || typeof filter !== "object") return filter;
  if (typeof filter.operator === "string") {
    return { operator: filter.operator, conditions: (filter.conditions ?? []).map(normalizeFilter) };
  }
  const c = { ...filter };
  if (c.before !== undefined) c.before = toEpoch(c.before);
  if (c.after !== undefined) c.after = toEpoch(c.after);
  if (c.body !== undefined && c.text === undefined) { c.text = c.body; delete c.body; }
  return c;
}

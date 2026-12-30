// Shared rules for uploaded and received blobs (attachments), used by both stores.
//
// A blob is a byte string owned by one account. Uploads (POST /jmap/upload) and
// received attachments each get a fresh random blobId. An email record lists the
// blobs it uses in `attachments`; a blob no email refers to is removed by
// sweepBlobs once it is older than the grace period (an upload not yet sent).

import { randomBytes } from "node:crypto";

// Uploaded blobs not used by any email are kept this long before a sweep removes them.
export const BLOB_GRACE_MS = 24 * 60 * 60 * 1000;

// "B" + 24 hex characters. No hyphen, so it never collides with the derived
// `<emailId>-text|html|raw` ids that jmap/blob.mjs serves.
export function newBlobId() {
  return `B${randomBytes(12).toString("hex")}`;
}

const SAFE_TYPE = /^[a-z0-9][a-z0-9!#$&^_.+-]*\/[a-z0-9][a-z0-9!#$&^_.+-]*$/i;

// A media type safe to store and later send in a header: type/subtype only.
export function cleanMediaType(value) {
  const base = String(value ?? "").split(";")[0].trim().toLowerCase();
  return SAFE_TYPE.test(base) && base.length <= 127 ? base : "application/octet-stream";
}

// A file name safe to store and later send in a header.
export function cleanFileName(value) {
  if (value == null) return null;
  const name = String(value).replace(/[\x00-\x1f\x7f"\\/]+/g, "_").trim().slice(0, 200);
  return name || null;
}

// The attachment metadata kept on an email record.
export function attachmentMeta({ blobId, name = null, type, size, disposition = "attachment", cid = null }) {
  return {
    blobId: String(blobId),
    name: cleanFileName(name),
    type: cleanMediaType(type),
    size: Number(size) || 0,
    disposition: disposition === "inline" ? "inline" : "attachment",
    cid: cid ? String(cid).replace(/[<>\s]/g, "").slice(0, 200) || null : null,
  };
}

// Every blobId any of these email records refers to.
export function referencedBlobIds(emails) {
  const ids = new Set();
  for (const e of emails) for (const a of e.attachments ?? []) ids.add(a.blobId);
  return ids;
}

// Store the parsed attachments of a received or imported message and return the
// metadata list for createEmail. A store without blob support keeps none.
export function storeParsedAttachments(store, accountId, attachments, now = Date.now()) {
  if (typeof store.putBlob !== "function") return [];
  return (attachments ?? []).map((a) => {
    const blob = store.putBlob(accountId, { bytes: a.bytes, type: a.type, now });
    return attachmentMeta({ ...blob, name: a.name, disposition: a.disposition, cid: a.cid });
  });
}

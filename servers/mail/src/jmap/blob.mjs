// Blob download resolver (JMAP RFC 8620 §6.2 downloadUrl).
//
// The handlers advertise stable blobIds derived from an email's id:
//   `<emailId>-text`  -> the text/plain body part (utf-8)
//   `<emailId>-html`  -> the text/html body part (utf-8)
//   `<emailId>-raw`   -> the whole message rebuilt as RFC 5322 MIME
// and stored blobs (uploads and received attachments, `B<hex>` ids) by id.
// (a stored email whose record carries an explicit `blobId` uses that verbatim
// for the raw form). This module maps a requested blobId back to bytes + a
// content type so `GET /jmap/download/...` serves it. Pure w.r.t. the injected
// store; account scoping is the caller's responsibility (the server binds the
// token's account and rejects a foreign path accountId before calling here).

import { buildMime } from "../mime/build.mjs";

// Split a blobId into its emailId + suffix. emailIds contain hyphens
// (e.g. "em-1"), so split on the LAST hyphen and require a known suffix.
const KNOWN_SUFFIXES = new Set(["text", "html", "raw"]);

export function parseBlobId(blobId) {
  const id = String(blobId ?? "");
  const dash = id.lastIndexOf("-");
  if (dash <= 0) return null;
  const suffix = id.slice(dash + 1);
  if (!KNOWN_SUFFIXES.has(suffix)) {
    // A stored record may carry an explicit blobId that isn't our derived form;
    // treat the whole thing as an emailId requesting the raw message.
    return { emailId: id, suffix: "raw", explicit: true };
  }
  return { emailId: id.slice(0, dash), suffix, explicit: false };
}

/**
 * Resolve a blobId to `{ bytes: Buffer, type: string }` within one account, or
 * null when the blob does not exist / the email carries no such part. The store
 * scopes getEmails by accountId, so an emailId from another account resolves to
 * nothing here.
 */
export function resolveBlob(store, accountId, blobId) {
  // Uploaded files and received attachments are stored blobs.
  if (typeof store.getBlob === "function") {
    const stored = store.getBlob(accountId, String(blobId ?? ""));
    if (stored) return { bytes: stored.bytes, type: stored.type };
  }
  const parsed = parseBlobId(blobId);
  if (!parsed) return null;
  // An explicit stored blobId is matched against the record's own blobId first.
  let email = store.getEmails(accountId, [parsed.emailId])[0] ?? null;
  if (!email && parsed.explicit) {
    // Fall back: locate the email whose stored blobId equals the request.
    const ids = store.queryEmailIds(accountId, {}).ids;
    email = store.getEmails(accountId, ids).find((e) => e.blobId === blobId) ?? null;
  }
  if (!email) return null;

  if (parsed.suffix === "text") {
    if (email.textBody == null) return null;
    return { bytes: Buffer.from(email.textBody, "utf8"), type: "text/plain; charset=utf-8" };
  }
  if (parsed.suffix === "html") {
    if (email.htmlBody == null) return null;
    return { bytes: Buffer.from(email.htmlBody, "utf8"), type: "text/html; charset=utf-8" };
  }
  // raw: rebuild the RFC 5322 message deterministically from the stored record.
  try {
    const getBlob = (id) => store.getBlob?.(accountId, id) ?? null;
    return { bytes: Buffer.from(buildMime(email, { getBlob }), "utf8"), type: "message/rfc822" };
  } catch {
    return null; // an attachment blob is gone; there is no faithful raw form
  }
}

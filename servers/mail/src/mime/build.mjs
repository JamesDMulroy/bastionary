// RFC 5322 message builder — turns a stored Email record into a raw wire message for
// SMTP submission. Pure + deterministic (no clock/random; the Date header comes from
// the record's sentAt, the boundary from its Message-ID). Handles UTF-8 via RFC 2047
// encoded-words in headers and base64 bodies, and text/plain, text/html, or a
// multipart/alternative of both, wrapped in multipart/mixed with any attachments.

const CRLF = "\r\n";
const hasNonAscii = (s) => /[^\x00-\x7F]/.test(s ?? "");
const b64 = (s) => Buffer.from(s, "utf8").toString("base64");
// Header values can originate in JMAP input. Never let CR/LF/NUL in a value
// become a second wire header when the message is submitted.
const cleanHeader = (value) => String(value ?? "").replace(/[\x00-\x1f\x7f]+/g, " ").trim();

// RFC 2047 encoded-word for a header value containing non-ASCII (whole-value encode).
const encodeWord = (s) => {
  const clean = cleanHeader(s);
  return hasNonAscii(clean) ? `=?UTF-8?B?${b64(clean)}?=` : clean;
};

// Fold a base64 blob into 76-char lines (RFC 2045).
const wrap76 = (s) => s.match(/.{1,76}/g)?.join(CRLF) ?? "";

function formatAddress(addr) {
  const email = cleanHeader(addr?.email);
  const name = addr?.name == null ? null : cleanHeader(addr.name);
  if (!name) return email;
  // Encode the display name if non-ASCII; otherwise quote it when it has specials.
  const display = hasNonAscii(name) ? encodeWord(name) : /[",<>@]/.test(name) ? `"${name.replace(/"/g, '\\"')}"` : name;
  return `${display} <${email}>`;
}

const formatAddressList = (arr) => (Array.isArray(arr) ? arr : []).map(formatAddress).join(", ");

const DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const p2 = (n) => String(n).padStart(2, "0");

// RFC 5322 date in UTC, e.g. "Tue, 06 Jul 2026 09:00:00 +0000". Deterministic.
function formatDate(ms) {
  const d = new Date(typeof ms === "number" && Number.isFinite(ms) ? ms : 0);
  return `${DAYS[d.getUTCDay()]}, ${p2(d.getUTCDate())} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()} ` +
    `${p2(d.getUTCHours())}:${p2(d.getUTCMinutes())}:${p2(d.getUTCSeconds())} +0000`;
}

function textPart(type, value) {
  return [
    `Content-Type: ${type}; charset=utf-8`,
    "Content-Transfer-Encoding: base64",
    "",
    wrap76(b64(value ?? "")),
  ].join(CRLF);
}

// A quoted MIME parameter; non-ASCII values use RFC 2231 (name*=UTF-8''...).
function mimeParam(key, value) {
  const clean = cleanHeader(value).replace(/["\\]/g, "_");
  if (!hasNonAscii(clean)) return `${key}="${clean}"`;
  const pct = encodeURIComponent(clean).replace(/['()*]/g, (c) => `%${c.charCodeAt(0).toString(16).toUpperCase()}`);
  return `${key}*=UTF-8''${pct}`;
}

const SAFE_TYPE = /^[a-z0-9][a-z0-9!#$&^_.+-]*\/[a-z0-9][a-z0-9!#$&^_.+-]*$/i;

function attachmentPart(att, bytes) {
  const type = SAFE_TYPE.test(att.type ?? "") ? att.type : "application/octet-stream";
  const disposition = att.disposition === "inline" ? "inline" : "attachment";
  const lines = [
    `Content-Type: ${type}${att.name ? `; ${mimeParam("name", att.name)}` : ""}`,
    `Content-Disposition: ${disposition}${att.name ? `; ${mimeParam("filename", att.name)}` : ""}`,
    "Content-Transfer-Encoding: base64",
  ];
  const cid = cleanHeader(att.cid).replace(/[<>\s]/g, "");
  if (cid) lines.push(`Content-ID: <${cid}>`);
  lines.push("", wrap76(Buffer.from(bytes).toString("base64")));
  return lines.join(CRLF);
}

// The displayed body as one entity: its own Content-* header lines plus body.
function bodyEntity(text, html, boundary) {
  if (text != null && html != null) {
    return {
      headers: [`Content-Type: multipart/alternative; boundary="${boundary}"`],
      body: [
        `--${boundary}`,
        textPart("text/plain", text),
        `--${boundary}`,
        textPart("text/html", html),
        `--${boundary}--`,
        "",
      ].join(CRLF),
    };
  }
  const type = html != null ? "text/html" : "text/plain";
  return {
    headers: [`Content-Type: ${type}; charset=utf-8`, "Content-Transfer-Encoding: base64"],
    body: wrap76(b64(html ?? text ?? "")),
  };
}

// iMIP (RFC 6047): an invite travels as a text/calendar part with the iTIP method,
// beside a plain-text summary, so Gmail, Outlook and Apple Mail show RSVP buttons.
const IMIP_METHODS = new Set(["REQUEST", "REPLY", "CANCEL"]);
function calendarOf(c) {
  if (c == null) return null;
  const method = String(c.method ?? "").toUpperCase();
  if (!IMIP_METHODS.has(method) || typeof c.ics !== "string" || !c.ics) {
    throw new Error("calendar needs a method of REQUEST, REPLY or CANCEL and ics text");
  }
  return { method, ics: c.ics };
}

function calendarEntity(text, cal, boundary) {
  return {
    headers: [`Content-Type: multipart/alternative; boundary="${boundary}"`],
    body: [
      `--${boundary}`,
      textPart("text/plain", text),
      `--${boundary}`,
      [
        `Content-Type: text/calendar; charset=utf-8; method=${cal.method}`,
        "Content-Transfer-Encoding: base64",
        "",
        wrap76(b64(cal.ics)),
      ].join(CRLF),
      `--${boundary}--`,
      "",
    ].join(CRLF),
  };
}

/**
 * @param {object} email  stored record: from/to/cc[], subject, textBody/htmlBody
 *   (strings), attachments[] ({blobId,name,type,disposition,cid}), messageId,
 *   inReplyTo, references[], sentAt (epoch ms); calendar ({method, ics}) makes it
 *   an iMIP message: text plus text/calendar, and the ics again as invite.ics
 * @param {object} [opts]
 * @param {(blobId: string) => ({bytes: Buffer}|null)} [opts.getBlob]  attachment bytes;
 *   required when the email has attachments (a missing blob throws, so a message
 *   is never sent without the files the sender attached)
 * @returns {string} raw RFC 5322 message (CRLF line endings)
 */
export function buildMime(email, opts = {}) {
  const headers = [];
  const push = (name, value) => {
    if (value != null && value !== "") headers.push(`${name}: ${cleanHeader(value)}`);
  };

  push("From", formatAddressList(email.from));
  push("To", formatAddressList(email.to));
  if (email.cc?.length) push("Cc", formatAddressList(email.cc));
  push("Subject", encodeWord(email.subject ?? ""));
  push("Date", formatDate(email.sentAt ?? email.receivedAt));
  push("Message-ID", email.messageId);
  if (email.inReplyTo) push("In-Reply-To", email.inReplyTo);
  if (email.references?.length) push("References", email.references.join(" "));
  push("MIME-Version", "1.0");

  const tag = (email.messageId ?? "b").replace(/[^A-Za-z0-9]/g, "").slice(0, 24) || "b";
  const cal = calendarOf(email.calendar);
  const entity = cal
    ? calendarEntity(email.textBody ?? "", cal, `=_bm_${tag}`)
    : bodyEntity(email.textBody ?? null, email.htmlBody ?? null, `=_bm_${tag}`);
  const attachments = Array.isArray(email.attachments) ? email.attachments : [];
  if (!attachments.length && !cal) {
    for (const line of entity.headers) headers.push(line);
    return `${headers.join(CRLF)}${CRLF}${CRLF}${entity.body}`;
  }

  const mixed = `=_bmx_${tag}`;
  const parts = [`--${mixed}`, `${entity.headers.join(CRLF)}${CRLF}${CRLF}${entity.body}`];
  for (const att of attachments) {
    const blob = opts.getBlob ? opts.getBlob(att.blobId) : null;
    if (!blob) throw new Error(`attachment blob ${att.blobId} is not available`);
    parts.push(`--${mixed}`, attachmentPart(att, blob.bytes));
  }
  if (cal) {
    // The same invite as a file, for clients that only look at attachments.
    parts.push(`--${mixed}`, attachmentPart({ name: "invite.ics", type: "application/ics" }, Buffer.from(cal.ics, "utf8")));
  }
  parts.push(`--${mixed}--`, "");
  headers.push(`Content-Type: multipart/mixed; boundary="${mixed}"`);
  return `${headers.join(CRLF)}${CRLF}${CRLF}${parts.join(CRLF)}`;
}

export { formatAddress, formatAddressList, formatDate };

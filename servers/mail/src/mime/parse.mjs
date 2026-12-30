// Bounded RFC 5322 / MIME parser for messages accepted by inbound SMTP. It is
// intentionally small, but it treats untrusted structure defensively: headers,
// nesting, and part counts are capped; boundary delimiters only match whole
// lines; attachment bodies are never mistaken for the displayed text body and
// are returned as decoded bytes for the blob store.

const DEFAULT_LIMITS = Object.freeze({
  maxBytes: 50 * 1024 * 1024,
  maxHeaderBytes: 256 * 1024,
  maxHeaderLineBytes: 998,
  maxHeaders: 1000,
  maxLines: 1_000_000,
  maxDepth: 20,
  maxParts: 1000,
});

export class MimeParseError extends Error {
  constructor(message) {
    super(message);
    this.name = "MimeParseError";
    this.smtpCode = 550;
    this.smtpMessage = `5.6.0 ${message}`;
  }
}

const reject = (message) => { throw new MimeParseError(message); };
const stripWs = (value) => value.replace(/[\r\n\t ]+/g, "");
const cleanHeaderText = (value) => String(value ?? "").replace(/[\x00-\x08\x0a-\x1f\x7f]+/g, " ");

function bufEnc(charset) {
  const normalized = (charset || "utf-8").toLowerCase();
  if (normalized.includes("utf-8") || normalized.includes("utf8") || normalized.includes("us-ascii") || normalized.includes("ascii")) return "utf8";
  if (normalized.includes("8859-1") || normalized.includes("latin1") || normalized.includes("windows-1252") || normalized.includes("cp1252")) return "latin1";
  return "utf8";
}

function decodeBase64(value, charset = "utf-8") {
  const compact = stripWs(value);
  if (!/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(compact)) return "";
  return Buffer.from(compact, "base64").toString(bufEnc(charset));
}

function decodeQuotedPrintable(value, charset = "utf-8", isWord = false) {
  const soft = value.replace(/=\r?\n/g, "");
  const bytes = [];
  for (let i = 0; i < soft.length; i++) {
    const ch = soft[i];
    if (ch === "=" && /^[0-9A-Fa-f]{2}$/.test(soft.slice(i + 1, i + 3))) {
      bytes.push(parseInt(soft.slice(i + 1, i + 3), 16));
      i += 2;
    } else if (isWord && ch === "_") {
      bytes.push(0x20);
    } else {
      const encoded = Buffer.from(ch, "utf8");
      bytes.push(...encoded);
    }
  }
  return Buffer.from(bytes).toString(bufEnc(charset));
}

export function decodeHeaderValue(value) {
  if (!value || !value.includes("=?")) return cleanHeaderText(value);
  const decoded = value.replace(/=\?([^?]+)\?([BbQq])\?([^?]*)\?=/g, (original, charset, encoding, text) => {
    try {
      return encoding.toUpperCase() === "B" ? decodeBase64(text, charset) : decodeQuotedPrintable(text, charset, true);
    } catch {
      return original;
    }
  }).replace(/\?=\s+=\?/g, "?==?");
  return cleanHeaderText(decoded);
}

function splitHeadersBody(raw, limits) {
  const match = raw.match(/\r?\n\r?\n/);
  if (!match) {
    if (raw === "") return { headerBlock: "", body: "" };
    return reject("Message has no header/body separator");
  }
  const headerBlock = raw.slice(0, match.index);
  if (Buffer.byteLength(headerBlock, "utf8") > limits.maxHeaderBytes) reject("Header block too large");
  return { headerBlock, body: raw.slice(match.index + match[0].length) };
}

function parseHeaders(headerBlock, limits) {
  const headers = [];
  const lines = headerBlock === "" ? [] : headerBlock.split(/\r?\n/);
  for (const line of lines) {
    if (Buffer.byteLength(line, "utf8") > limits.maxHeaderLineBytes) reject("Header line too long");
    if (/^[ \t]/.test(line)) {
      if (!headers.length) reject("Orphan header continuation");
      headers[headers.length - 1][1] += ` ${line.trim()}`;
      continue;
    }
    const colon = line.indexOf(":");
    if (colon <= 0) reject("Malformed header field");
    const name = line.slice(0, colon);
    if (!/^[!#$%&'*+\-.^_`|~0-9A-Za-z]+$/.test(name)) reject("Invalid header field name");
    headers.push([name, cleanHeaderText(line.slice(colon + 1).trim())]);
    if (headers.length > limits.maxHeaders) reject("Too many header fields");
  }
  return headers;
}

const headerGet = (headers, name) => {
  const normalized = String(name ?? "").toLowerCase();
  const hit = headers.find(([field]) => field.toLowerCase() === normalized);
  return hit ? hit[1] : null;
};

function splitParameters(value) {
  const parts = [];
  let current = "";
  let quoted = false;
  let escaped = false;
  for (const char of value) {
    if (escaped) {
      current += char;
      escaped = false;
    } else if (char === "\\" && quoted) {
      current += char;
      escaped = true;
    } else if (char === '"') {
      quoted = !quoted;
      current += char;
    } else if (char === ";" && !quoted) {
      parts.push(current);
      current = "";
    } else {
      current += char;
    }
  }
  parts.push(current);
  return parts;
}

function parseContentType(value) {
  if (!value) return { type: "text/plain", params: {} };
  const [typePart, ...rest] = splitParameters(value);
  const params = {};
  for (const segment of rest) {
    const equals = segment.indexOf("=");
    if (equals === -1) continue;
    const key = segment.slice(0, equals).trim().toLowerCase();
    let parameter = segment.slice(equals + 1).trim();
    if (parameter.startsWith('"') && parameter.endsWith('"')) {
      parameter = parameter.slice(1, -1).replace(/\\([\\"])/g, "$1");
    }
    params[key] = cleanHeaderText(parameter);
  }
  return { type: typePart.trim().toLowerCase(), params };
}

function splitAddressList(value) {
  const parts = [];
  let current = "";
  let angleDepth = 0;
  let commentDepth = 0;
  let quoted = false;
  let escaped = false;
  for (const char of value) {
    if (escaped) {
      current += char;
      escaped = false;
      continue;
    }
    if (char === "\\" && quoted) {
      current += char;
      escaped = true;
      continue;
    }
    if (char === '"') quoted = !quoted;
    else if (!quoted && char === "<") angleDepth++;
    else if (!quoted && char === ">") angleDepth = Math.max(0, angleDepth - 1);
    else if (!quoted && char === "(") commentDepth++;
    else if (!quoted && char === ")") commentDepth = Math.max(0, commentDepth - 1);
    if (char === "," && angleDepth === 0 && commentDepth === 0 && !quoted) {
      parts.push(current);
      current = "";
    } else {
      current += char;
    }
  }
  if (current.trim()) parts.push(current);
  return parts;
}

function parseAddress(raw) {
  const value = cleanHeaderText(raw).trim();
  const match = value.match(/^(.*?)<([^>]+)>\s*$/);
  if (match) {
    const name = decodeHeaderValue(match[1].trim()).replace(/^"|"$/g, "").trim();
    return { name: name || null, email: cleanHeaderText(match[2]).trim() };
  }
  return { name: null, email: value };
}

export function parseAddressList(value) {
  if (!value) return [];
  return splitAddressList(cleanHeaderText(value)).map(parseAddress).filter((address) => address.email);
}

/** Decode a part body to raw bytes (attachments keep their exact content). */
function decodeBodyBytes(body, transferEncoding) {
  const encoding = (transferEncoding || "7bit").toLowerCase().trim();
  if (encoding === "base64") return Buffer.from(stripWs(body).replace(/[^A-Za-z0-9+/=]/g, ""), "base64");
  if (encoding === "quoted-printable") {
    const soft = body.replace(/=\r?\n/g, "");
    const bytes = [];
    for (let i = 0; i < soft.length; i++) {
      if (soft[i] === "=" && /^[0-9A-Fa-f]{2}$/.test(soft.slice(i + 1, i + 3))) {
        bytes.push(parseInt(soft.slice(i + 1, i + 3), 16));
        i += 2;
      } else {
        bytes.push(...Buffer.from(soft[i], "utf8"));
      }
    }
    return Buffer.from(bytes);
  }
  return Buffer.from(body, "utf8");
}

/** RFC 2231 extended parameter (`name*=utf-8''x` or `name*0*=…`), else the plain one. */
function extendedParam(params, name) {
  const pieces = [];
  let encoded = false;
  if (params[`${name}*`] != null) { pieces.push(params[`${name}*`]); encoded = true; }
  else {
    for (let i = 0; i < 64; i++) {
      if (params[`${name}*${i}*`] != null) { pieces.push(params[`${name}*${i}*`]); if (i === 0) encoded = true; }
      else if (params[`${name}*${i}`] != null) pieces.push(params[`${name}*${i}`]);
      else break;
    }
  }
  if (!pieces.length) return params[name] != null ? decodeHeaderValue(params[name]) : null;
  let joined = pieces.join("");
  if (!encoded) return joined;
  const match = /^([^']*)'[^']*'(.*)$/.exec(joined);
  const charset = match ? match[1] : "utf-8";
  if (match) joined = match[2];
  try {
    const bytes = Buffer.from(joined.replace(/%([0-9A-Fa-f]{2})/g, (_, h) => String.fromCharCode(parseInt(h, 16))), "latin1");
    return bytes.toString(bufEnc(charset));
  } catch { return joined; }
}

function decodeBody(body, transferEncoding, charset) {
  const encoding = (transferEncoding || "7bit").toLowerCase().trim();
  if (encoding === "base64") return decodeBase64(body, charset);
  if (encoding === "quoted-printable") return decodeQuotedPrintable(body, charset);
  if (bufEnc(charset) === "latin1") return Buffer.from(body, "latin1").toString("latin1");
  return body;
}

function multipartParts(body, boundary) {
  if (!boundary || boundary.length > 70 || /[\0\r\n]/.test(boundary)) return [];
  const open = `--${boundary}`;
  const close = `${open}--`;
  const parts = [];
  let current = null;
  for (const line of body.split(/\r?\n/)) {
    const marker = line.replace(/[ \t]+$/, "");
    if (marker === open || marker === close) {
      if (current !== null) parts.push(current.join("\r\n"));
      if (marker === close) return parts;
      current = [];
    } else if (current !== null) {
      current.push(line);
    }
  }
  // A missing closing delimiter is malformed but remains bounded. Do not treat
  // its uninterpretable bytes as a display body.
  return [];
}

function extractBodies(headers, body, acc, limits, depth) {
  if (depth > limits.maxDepth) reject("MIME nesting too deep");
  const contentType = parseContentType(headerGet(headers, "content-type"));
  const dispositionValue = headerGet(headers, "content-disposition");
  const disposition = dispositionValue ? parseContentType(dispositionValue) : { type: "", params: {} };
  const transferEncoding = headerGet(headers, "content-transfer-encoding");

  if (contentType.type.startsWith("multipart/")) {
    const parts = multipartParts(body, contentType.params.boundary);
    for (const part of parts) {
      acc.partCount++;
      if (acc.partCount > limits.maxParts) reject("Too many MIME parts");
      const entity = splitHeadersBody(part, limits);
      extractBodies(parseHeaders(entity.headerBlock, limits), entity.body, acc, limits, depth + 1);
    }
    return;
  }

  if (acc.calendar == null && (contentType.type === "text/calendar" || contentType.type === "application/ics")) {
    const method = (contentType.params.method || "").trim().toUpperCase() || "PUBLISH";
    acc.calendar = { method, ics: decodeBody(body, transferEncoding, contentType.params.charset) };
    return;
  }

  const filename = extendedParam(disposition.params, "filename") ?? extendedParam(contentType.params, "name");
  const attachment = disposition.type === "attachment" || filename != null;
  if (attachment || !contentType.type.startsWith("text/")) {
    acc.hasAttachment = true;
    if (acc.attachments.length < limits.maxParts) {
      const cid = cleanHeaderText(headerGet(headers, "content-id")).trim().replace(/^<|>$/g, "") || null;
      acc.attachments.push({
        name: filename,
        type: contentType.type || "application/octet-stream",
        disposition: disposition.type === "inline" ? "inline" : "attachment",
        cid,
        bytes: decodeBodyBytes(body, transferEncoding),
      });
    }
    return;
  }
  if (disposition.type && disposition.type !== "inline") return;

  const decoded = decodeBody(body, transferEncoding, contentType.params.charset);
  if (contentType.type === "text/html" && acc.html == null) acc.html = decoded;
  else if ((contentType.type === "text/plain" || contentType.type === "") && acc.text == null) acc.text = decoded;
}

/** Parse a raw RFC 5322 message into the fields persisted by the mail store. */
export function parseMime(raw, configuredLimits = {}) {
  const limits = { ...DEFAULT_LIMITS, ...configuredLimits };
  const normalized = String(raw ?? "");
  if (Buffer.byteLength(normalized, "utf8") > limits.maxBytes) reject("Message too large");
  let lineCount = 1;
  for (let index = 0; index < normalized.length; index++) {
    if (normalized.charCodeAt(index) === 0x0a && ++lineCount > limits.maxLines) reject("Message has too many lines");
  }
  const entity = splitHeadersBody(normalized, limits);
  const headers = parseHeaders(entity.headerBlock, limits);
  const subjectRaw = headerGet(headers, "subject");
  const dateRaw = headerGet(headers, "date");
  const referencesRaw = headerGet(headers, "references");
  const parsedDate = dateRaw ? Date.parse(dateRaw) : NaN;
  const acc = { text: null, html: null, hasAttachment: false, attachments: [], calendar: null, partCount: 0 };
  extractBodies(headers, entity.body, acc, limits, 0);

  return {
    from: parseAddressList(headerGet(headers, "from")),
    to: parseAddressList(headerGet(headers, "to")),
    cc: parseAddressList(headerGet(headers, "cc")),
    subject: subjectRaw ? decodeHeaderValue(subjectRaw) : null,
    messageId: cleanHeaderText(headerGet(headers, "message-id")) || null,
    inReplyTo: cleanHeaderText(headerGet(headers, "in-reply-to")) || null,
    references: referencesRaw ? cleanHeaderText(referencesRaw).split(/\s+/).filter(Boolean) : [],
    sentAt: Number.isFinite(parsedDate) ? parsedDate : null,
    textBody: acc.text,
    htmlBody: acc.html,
    hasAttachment: acc.hasAttachment,
    attachments: acc.attachments,
    calendar: acc.calendar,
    header: (name) => headerGet(headers, name),
  };
}

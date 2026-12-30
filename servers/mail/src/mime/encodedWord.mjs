const PLAIN_ASCII = /^[\x20-\x7e]*$/;
const ENCODED_WORD = /=\?([^?\s]+)\?([BbQq])\?([^?\s]*)\?=/g;
const BASE64 = /^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/;
const QUOTED_PRINTABLE_BAD_ESCAPE = /=(?![0-9A-Fa-f]{2})/;

export function encodeWord(text, charset = "UTF-8") {
  if (PLAIN_ASCII.test(text)) return text;
  if (String(charset).toLowerCase() !== "utf-8") {
    throw new RangeError(`unsupported charset: ${charset}`);
  }
  return `=?UTF-8?B?${Buffer.from(text, "utf8").toString("base64")}?=`;
}

function payloadBytes(encoding, payload) {
  if (encoding === "B") {
    return BASE64.test(payload) ? Buffer.from(payload, "base64") : null;
  }
  if (QUOTED_PRINTABLE_BAD_ESCAPE.test(payload)) return null;
  const bytes = [];
  for (let i = 0; i < payload.length; i += 1) {
    const ch = payload[i];
    if (ch === "_") bytes.push(0x20);
    else if (ch === "=") {
      bytes.push(parseInt(payload.slice(i + 1, i + 3), 16));
      i += 2;
    } else bytes.push(ch.charCodeAt(0));
  }
  return Uint8Array.from(bytes);
}

function decodeOne(charset, encoding, payload) {
  const label = charset.toLowerCase();
  if (label !== "utf-8" && label !== "iso-8859-1") return null;
  const bytes = payloadBytes(encoding.toUpperCase(), payload);
  if (!bytes) return null;
  try {
    return new TextDecoder(label, { fatal: true }).decode(bytes);
  } catch {
    return null;
  }
}

export function decodeWords(header) {
  let out = "";
  let lastEnd = 0;
  let prevDecoded = false;
  for (const m of header.matchAll(ENCODED_WORD)) {
    const gap = header.slice(lastEnd, m.index);
    const decoded = decodeOne(m[1], m[2], m[3]);
    const dropGap = prevDecoded && decoded !== null && /^\s*$/.test(gap);
    out += dropGap ? "" : gap;
    out += decoded ?? m[0];
    prevDecoded = decoded !== null;
    lastEnd = m.index + m[0].length;
  }
  return out + header.slice(lastEnd);
}

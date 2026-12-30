const FALLBACK = () => ({ type: "text", subtype: "plain", params: {} });

function splitOutsideQuotes(text) {
  const parts = [];
  let cur = "";
  let inQuote = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (inQuote && ch === "\\" && i + 1 < text.length) {
      cur += ch + text[++i];
      continue;
    }
    if (ch === '"') inQuote = !inQuote;
    if (ch === ";" && !inQuote) {
      parts.push(cur);
      cur = "";
      continue;
    }
    cur += ch;
  }
  parts.push(cur);
  return parts;
}

function unquote(raw) {
  const v = raw.trim();
  if (v.length >= 2 && v[0] === '"' && v[v.length - 1] === '"') {
    return v.slice(1, -1).replace(/\\(.)/g, "$1").trim();
  }
  return v;
}

export function parseContentType(value) {
  if (typeof value !== "string") return FALLBACK();
  const [head, ...rest] = splitOutsideQuotes(value);
  const slash = head.indexOf("/");
  if (slash < 0) return FALLBACK();
  const type = head.slice(0, slash).trim().toLowerCase();
  const subtype = head.slice(slash + 1).trim().toLowerCase();
  if (!type || !subtype) return FALLBACK();
  const params = {};
  for (const part of rest) {
    const eq = part.indexOf("=");
    if (eq < 0) continue;
    const key = part.slice(0, eq).trim().toLowerCase();
    if (!key) continue;
    params[key] = unquote(part.slice(eq + 1));
  }
  return { type, subtype, params };
}

export function isMultipart(ct) {
  return Boolean(ct) && ct.type === "multipart";
}

export function boundaryOf(ct) {
  const b = ct && ct.params ? ct.params.boundary : undefined;
  return typeof b === "string" && b !== "" ? b : null;
}

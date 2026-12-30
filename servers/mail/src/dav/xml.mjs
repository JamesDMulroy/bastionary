// A small namespace-aware XML reader and writer for WebDAV / CalDAV bodies.
//
// It reads only what DAV request bodies use: elements, attributes, xmlns
// declarations, text and CDATA. DOCTYPE and entity declarations are refused
// outright (no entity expansion, so no XXE or "billion laughs"); depth and node
// counts are capped.

export const NS = Object.freeze({
  D: "DAV:",
  C: "urn:ietf:params:xml:ns:caldav",
  CS: "http://calendarserver.org/ns/",
  A: "http://apple.com/ns/ical/",
});

const MAX_DEPTH = 64;
const MAX_NODES = 20000;

const ENTITIES = { lt: "<", gt: ">", amp: "&", quot: '"', apos: "'" };

export function decodeText(s) {
  return s.replace(/&(#x[0-9a-fA-F]+|#\d+|lt|gt|amp|quot|apos);/g, (_, e) => {
    if (e[0] !== "#") return ENTITIES[e];
    const code = e[1] === "x" ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10);
    return code > 0 && code <= 0x10ffff ? String.fromCodePoint(code) : "";
  });
}

export function escapeXml(s) {
  return String(s ?? "")
    .replace(/[\x00-\x08\x0b\x0c\x0e-\x1f]/g, "")
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

/**
 * Parse XML text into { ns, name, attrs, children, text } nodes. Throws on
 * malformed input, DOCTYPE or ENTITY, or when the caps are passed.
 */
export function parseXml(text) {
  const src = String(text ?? "");
  if (/<!DOCTYPE|<!ENTITY/i.test(src)) throw new Error("DOCTYPE not allowed");
  const root = { ns: null, name: "#root", attrs: {}, children: [], text: "", scope: { "": null, xml: "xml" } };
  const stack = [root];
  let nodes = 0;
  const re = /<!\[CDATA\[([\s\S]*?)\]\]>|<!--[\s\S]*?-->|<\?[\s\S]*?\?>|<(\/?)([A-Za-z_][\w.:-]*)((?:\s+[A-Za-z_][\w.:-]*\s*=\s*(?:"[^"]*"|'[^']*'))*)\s*(\/?)>|([^<]+)|(<)/g;
  let m;
  while ((m = re.exec(src))) {
    const top = stack[stack.length - 1];
    if (m[1] !== undefined) { top.text += m[1]; continue; }
    if (m[7] !== undefined) throw new Error("malformed XML");
    if (m[6] !== undefined) { top.text += decodeText(m[6]); continue; }
    if (m[3] === undefined) continue; // comment or processing instruction
    const closing = m[2] === "/";
    const qname = m[3];
    if (closing) {
      if (stack.length < 2 || top.qname !== qname) throw new Error("mismatched tag");
      stack.pop();
      continue;
    }
    if (++nodes > MAX_NODES || stack.length > MAX_DEPTH) throw new Error("XML too large");
    const scope = { ...top.scope };
    const rawAttrs = {};
    for (const a of m[4].matchAll(/([A-Za-z_][\w.:-]*)\s*=\s*(?:"([^"]*)"|'([^']*)')/g)) {
      const v = decodeText(a[2] ?? a[3] ?? "");
      if (a[1] === "xmlns") scope[""] = v;
      else if (a[1].startsWith("xmlns:")) scope[a[1].slice(6)] = v;
      else rawAttrs[a[1]] = v;
    }
    const colon = qname.indexOf(":");
    const prefix = colon < 0 ? "" : qname.slice(0, colon);
    if (!(prefix in scope)) throw new Error(`unbound prefix ${prefix}`);
    const node = { ns: scope[prefix], name: colon < 0 ? qname : qname.slice(colon + 1), qname, attrs: rawAttrs, children: [], text: "", scope };
    top.children.push(node);
    if (m[5] !== "/") stack.push(node);
  }
  if (stack.length !== 1) throw new Error("unclosed tag");
  const doc = root.children[0];
  if (!doc || root.children.length !== 1) throw new Error("no single root element");
  return doc;
}

export const is = (node, ns, name) => !!node && node.ns === ns && node.name === name;
export const child = (node, ns, name) => node?.children.find((c) => is(c, ns, name)) ?? null;
export const children = (node, ns, name) => node?.children.filter((c) => is(c, ns, name)) ?? [];
export const key = (node) => `{${node.ns ?? ""}}${node.name}`;

// ---- writer ---------------------------------------------------------------

const PREFIX = { [NS.D]: "d", [NS.C]: "cal", [NS.CS]: "cs", [NS.A]: "ical" };

/** "{ns}name" -> "prefix:name" (with an inline xmlns for an unknown namespace). */
export function tagOf(k) {
  const m = /^\{([^}]*)\}(.+)$/.exec(k);
  if (!m) throw new Error(`bad key ${k}`);
  const p = PREFIX[m[1]];
  return p ? { open: `${p}:${m[2]}`, close: `${p}:${m[2]}` } : { open: `x:${m[2]} xmlns:x="${escapeXml(m[1])}"`, close: `x:${m[2]}` };
}

/** An element: el("{DAV:}href", "text") or el(key, [children...]) or el(key) empty. */
export function el(k, content) {
  const t = tagOf(k);
  if (content == null || content === "" || (Array.isArray(content) && content.length === 0)) return `<${t.open}/>`;
  const inner = Array.isArray(content) ? content.join("") : content.raw ?? escapeXml(content);
  return `<${t.open}>${inner}</${t.close}>`;
}

export const raw = (s) => ({ raw: s });

export function multistatus(responses) {
  return '<?xml version="1.0" encoding="utf-8"?>\n' +
    `<d:multistatus xmlns:d="DAV:" xmlns:cal="${NS.C}" xmlns:cs="${NS.CS}" xmlns:ical="${NS.A}">` +
    responses.join("") + "</d:multistatus>";
}

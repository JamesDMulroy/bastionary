import DOMPurify from "isomorphic-dompurify";

export const SANITIZE_CONFIG = {
  ALLOWED_TAGS: [
    "a",
    "abbr",
    "b",
    "blockquote",
    "br",
    "caption",
    "code",
    "div",
    "em",
    "hr",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "i",
    "img",
    "li",
    "ol",
    "p",
    "pre",
    "q",
    "s",
    "small",
    "span",
    "strong",
    "sub",
    "sup",
    "table",
    "tbody",
    "td",
    "tfoot",
    "th",
    "thead",
    "tr",
    "u",
    "ul",
  ],
  // No "id" or "class": mail is shown inside the app page, and those would let a
  // message clobber page globals or reuse the app's own layout classes.
  ALLOWED_ATTR: [
    "href",
    "src",
    "alt",
    "title",
    "width",
    "height",
    "target",
    "rel",
    "colspan",
    "rowspan",
    "align",
    "cellpadding",
    "cellspacing",
    "border",
  ],
  FORBID_TAGS: [
    "script",
    "iframe",
    "object",
    "embed",
    "form",
    "input",
    "button",
    "style",
    "link",
    "meta",
  ],
  FORBID_ATTR: [
    "onerror",
    "onload",
    "onclick",
    "onmouseover",
    "onfocus",
    "onblur",
    "onchange",
    "onsubmit",
  ],
  ADD_DATA_URI_TAGS: ["img"],
  ALLOW_DATA_ATTR: false,
};

let hookInstalled = false;
function installHook(): void {
  if (hookInstalled) return;
  DOMPurify.addHook("afterSanitizeAttributes", (node: Element) => {
    if (node.nodeName === "A" && node.hasAttribute("href")) {
      node.setAttribute("target", "_blank");
      node.setAttribute("rel", "noopener noreferrer");
    }
    if (node.nodeName === "IMG" && !node.hasAttribute("alt")) {
      node.setAttribute("alt", "");
    }
  });
  hookInstalled = true;
}

export function sanitizeHtml(html: string): string {
  installHook();
  return DOMPurify.sanitize(html, SANITIZE_CONFIG) as string;
}

/**
 * Sanitize attachment filenames to prevent path traversal attacks.
 * Removes ../ ..\ and absolute path patterns, keeps safe filename.
 * @param filename - original filename from email attachment
 * @returns sanitized filename safe for storage/download
 */
export function sanitizeFilename(filename: string): string {
  // Remove path traversal patterns (../, ..\\)
  let sanitized = filename.replace(/\.\.[\/\\]/g, '');

  // Remove absolute paths (e.g., C:\, /etc/)
  sanitized = sanitized.replace(/^[a-zA-Z]:[\/\\]/, '');
  sanitized = sanitized.replace(/^[\/\\]+/, '');

  // Collapse multiple slashes
  sanitized = sanitized.replace(/[\/\\]+/g, '_');

  // Remove null bytes and other control characters
  // biome-ignore lint/suspicious/noControlCharactersInRegex: control characters are intentional to filter
  sanitized = sanitized.replace(/[\x00-\x1F\x7F]/g, '');

  // If result is empty, use default name
  if (!sanitized || sanitized.length === 0) {
    return 'attachment';
  }

  // Trim to reasonable length (255 chars is FS limit)
  if (sanitized.length > 255) {
    // Keep extension if present
    const dotIdx = sanitized.lastIndexOf('.');
    if (dotIdx > 0 && dotIdx < sanitized.length - 1) {
      const ext = sanitized.slice(dotIdx);
      return sanitized.slice(0, 255 - ext.length) + ext;
    }
    return sanitized.slice(0, 255);
  }

  return sanitized;
}

// Signatures are short and the user writes them, but they go into outgoing mail,
// so they get a smaller allowlist than message bodies: formatting, links and
// images only, with per-tag attributes and web, mail or inline-image URLs.
const SIGNATURE_TAGS = ["a", "b", "br", "div", "em", "i", "img", "p", "s", "small", "span", "strong", "sub", "sup", "u"];
const SIGNATURE_ATTRS: Record<string, readonly string[]> = {
  a: ["href", "title"],
  img: ["src", "alt", "title", "width", "height"],
};
const SIGNATURE_URL = /^(?:https?:|mailto:|cid:|data:image\/(?:png|gif|jpe?g|webp)[;,]|(?![/\\]{2})[^:\\]*$)/i;

export function sanitizeSignatureHtml(html: string): string {
  if (!html) return "";
  const frag = DOMPurify.sanitize(html, {
    ALLOWED_TAGS: SIGNATURE_TAGS,
    ALLOWED_ATTR: ["href", "src", "alt", "title", "width", "height"],
    ALLOW_DATA_ATTR: false,
    RETURN_DOM_FRAGMENT: true,
  }) as unknown as DocumentFragment;
  for (const el of Array.from(frag.querySelectorAll("*"))) {
    const keep = SIGNATURE_ATTRS[el.localName] ?? [];
    for (const name of el.getAttributeNames()) {
      const value = el.getAttribute(name) ?? "";
      const urlOk = (name !== "href" && name !== "src") || SIGNATURE_URL.test(value.replace(/[^\x21-\x7e]/g, ""));
      if (!keep.includes(name) || !urlOk) el.removeAttribute(name);
    }
  }
  const box = frag.ownerDocument.createElement("div");
  box.appendChild(frag);
  return box.innerHTML.trim();
}

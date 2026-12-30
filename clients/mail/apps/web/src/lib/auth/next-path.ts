const FALLBACK = "/inbox";
const BASE = "https://mail.invalid";

/**
 * Where to send someone after sign-in: a path on this site only.
 * Rejects anything that could resolve to another origin, such as "//x",
 * "/\x" or a path with control characters.
 */
function hasUnsafeChar(value: string): boolean {
  for (const ch of value) {
    const code = ch.charCodeAt(0);
    if (code < 0x20 || code === 0x7f || ch === "\\") {
      return true;
    }
  }
  return false;
}

export function safeNextPath(value: string | null | undefined): string {
  if (!value || !value.startsWith("/") || hasUnsafeChar(value)) {
    return FALLBACK;
  }
  let url: URL;
  try {
    url = new URL(value, BASE);
  } catch {
    return FALLBACK;
  }
  if (url.origin !== BASE) {
    return FALLBACK;
  }
  return `${url.pathname}${url.search}${url.hash}`;
}

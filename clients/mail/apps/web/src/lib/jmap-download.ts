/**
 * Content type for attachment downloads served from our own origin.
 *
 * A downloaded file must never run in the mail app's origin, so any type a
 * browser would render as a page or script is sent as plain bytes.
 */

const SAFE_MIME_RE = /^[a-zA-Z0-9][a-zA-Z0-9!#$&\-^_]*\/[a-zA-Z0-9][a-zA-Z0-9!#$&\-^_.+]*$/;

// Pages, scripts, XML of any kind, SVG and PDF (which can carry script in some viewers).
const ACTIVE_MIME_RE =
  /^(text\/(html|xml|javascript|ecmascript|xsl)|application\/(xhtml\+xml|xml|javascript|ecmascript|x-javascript|pdf)|image\/svg\+xml|multipart\/x-mixed-replace)$|\+xml$/i;

export function sanitizeContentType(raw: string | null): string {
  const v = (raw ?? "").split(";")[0].trim();
  if (!SAFE_MIME_RE.test(v) || ACTIVE_MIME_RE.test(v)) return "application/octet-stream";
  return v.toLowerCase();
}

// apps/web/src/lib/mail/identity.ts
//
// Identities + Aliases + Signatures — the "From:" data plane the
// composer reads when picking which identity sends a draft, plus the
// RFC 3676 sig-delimiter logic that splits a body into its prose and
// signature halves.
//
// JMAP exposes identities via `Identity/get` (RFC 8621 §6); each
// identity carries a typed `textSignature` + `htmlSignature` and an
// optional `replyTo` mailbox list. We mirror that shape on the client
// and add an explicit `isDefault` flag because JMAP itself does not
// model a default — Bastionary stores that locally per user.
//
// Aliases are *not* JMAP entities. They are extra mailbox addresses
// belonging to the same primary account that share an `Identity` for
// outbound — we model them as `IdentityAlias { aliasEmail,
// primaryIdentityId, validatedAt? }` and validate them with the
// RFC 5321 mailbox addr-spec grammar (the well-formedness portion of
// it; full MX validation is the server's job).
//
// Signature handling follows RFC 3676 §4.3: a single line consisting
// of exactly two dashes, a space, and a CRLF (the "sig delimiter")
// separates the message body from its signature. We keep the same
// rule for HTML by treating any line that, after tag-stripping, is
// exactly `-- ` as the delimiter.
//
// Signature HTML is cleaned by the DOMPurify-based allowlist in
// @bastionary-mail/core, which also runs server-side.
//
// Created 2026-05-03 to back the [BUILT] claim in FEATURES.md.

import { sanitizeSignatureHtml } from "@bastionary-mail/core";

// ── Types ─────────────────────────────────────────────────────────────────────

export interface MailIdentity {
  /** JMAP `Identity.id`. */
  id: string;
  /** Display name shown in the From: header (RFC 5322 §3.4 `display-name`). */
  displayName: string;
  /** Primary mailbox addr-spec (RFC 5321) the identity sends from. */
  email: string;
  /** Optional Reply-To address (RFC 5322 §3.6.2). */
  replyTo?: string;
  /** Sanitised HTML signature appended to outbound HTML bodies. */
  htmlSignature?: string;
  /** Plain-text signature appended to outbound text/plain bodies. */
  textSignature?: string;
  /** True for the user-preferred default identity in the picker. */
  isDefault?: boolean;
}

export interface IdentityAlias {
  /** Alternate addr-spec the user can send AS via the primary identity. */
  aliasEmail: string;
  /** The `MailIdentity.id` this alias routes through for SMTP submission. */
  primaryIdentityId: string;
  /** ISO-8601 timestamp of last successful round-trip ownership check. */
  validatedAt?: string;
}

// ── RFC 5321 mailbox addr-spec (well-formedness) ──────────────────────────────
//
// We accept the dot-atom local-part + dot-atom domain form. Quoted
// local-parts and address-literals are out of scope for the picker —
// the JMAP server will reject them at submission time anyway. This is
// strictly a client-side gate to keep the UI from offering obviously
// malformed aliases.

const _ADDR_SPEC =
  /^[A-Za-z0-9!#$%&'*+/=?^_`{|}~.-]+@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$/;

export function isValidEmail(addr: string): boolean {
  if (!addr || addr.length > 254) return false;
  const at = addr.lastIndexOf("@");
  if (at < 1 || at === addr.length - 1) return false;
  if (addr.slice(0, at).length > 64) return false;
  return _ADDR_SPEC.test(addr);
}

export function domainOf(addr: string): string {
  const at = addr.lastIndexOf("@");
  return at < 0 ? "" : addr.slice(at + 1).toLowerCase();
}

// Signature HTML goes through the parser-based allowlist in core (DOMPurify),
// the engine that cleans message bodies, with a smaller tag list.
export { sanitizeSignatureHtml };

// ── RFC 3676 sig delimiter ────────────────────────────────────────────────────
//
// The delimiter is a line containing exactly two dashes followed by a
// single space (`"-- "`). For HTML we tolerate the same delimiter
// appearing as plain text between tags or as the entire content of a
// block-level element.

const _SIG_DELIM = "-- ";

/** Strip leading/trailing whitespace + collapse internal CRs to LFs. */
function _normaliseNewlines(s: string): string {
  return s.replace(/\r\n?/g, "\n");
}

export function parseSignatureFromHTML(html: string): {
  textSignature: string;
  htmlSignature: string;
} {
  if (!html) return { textSignature: "", htmlSignature: "" };
  const cleaned = sanitizeSignatureHtml(html);
  // Pull a plain-text projection to find the delimiter line.
  const textProjection = _normaliseNewlines(
    cleaned
      .replace(/<br\s*\/?>/gi, "\n")
      .replace(/<\/(p|div|li|tr|h[1-6])>/gi, "\n")
      .replace(/<[^>]+>/g, ""),
  );
  const lines = textProjection.split("\n");
  const delimIdx = lines.findIndex(
    (l) => l.trimEnd() === "--" || l === _SIG_DELIM || l.replace(/ /g, " ") === _SIG_DELIM,
  );
  if (delimIdx < 0) return { textSignature: "", htmlSignature: "" };
  const textSignature = lines
    .slice(delimIdx + 1)
    .join("\n")
    .trim();
  // For HTML, take everything after the first "-- " occurrence in the cleaned source.
  const htmlMatch = cleaned.match(/(?:^|>|\n)\s*--\s*(?:<br\s*\/?>|\n|<\/(?:p|div)>)([\s\S]*)$/i);
  const htmlSignature = htmlMatch ? sanitizeSignatureHtml(htmlMatch[1].trim()) : "";
  return { textSignature, htmlSignature };
}

// ── Compose-time signature appending ──────────────────────────────────────────

export function appendSignatureToBody(
  body: string,
  identity: MailIdentity,
  isHtml: boolean,
): string {
  const base = body ?? "";
  if (isHtml) {
    const sig = sanitizeSignatureHtml(identity.htmlSignature ?? "");
    if (!sig) return base;
    const sep = base.length ? `${base}<br><br>` : "";
    return `${sep}-- <br>${sig}`;
  }
  const sig = (identity.textSignature ?? "").trim();
  if (!sig) return base;
  const sep = base.length ? `${base.replace(/\s+$/, "")}\n\n` : "";
  return `${sep}${_SIG_DELIM}\n${sig}\n`;
}

// ── Default identity selection ────────────────────────────────────────────────

export function pickDefaultIdentity(
  identities: MailIdentity[],
  recipientHint?: string,
): MailIdentity | null {
  if (!identities.length) return null;
  // 1. If recipient hint resolves to an identity domain, prefer that one.
  if (recipientHint) {
    const hintDomain = domainOf(recipientHint);
    if (hintDomain) {
      const domainMatch = identities.find((i) => domainOf(i.email) === hintDomain);
      if (domainMatch) return domainMatch;
    }
  }
  // 2. Explicit default flag.
  const explicit = identities.find((i) => i.isDefault);
  if (explicit) return explicit;
  // 3. First identity by stable id sort (deterministic across reloads).
  return [...identities].sort((a, b) => a.id.localeCompare(b.id))[0] ?? null;
}

// ── Alias validation ──────────────────────────────────────────────────────────

export function validateAlias(
  alias: IdentityAlias,
  primaryDomain: string,
): { ok: boolean; reason?: string } {
  if (!alias.aliasEmail) return { ok: false, reason: "alias email is required" };
  if (!isValidEmail(alias.aliasEmail)) {
    return { ok: false, reason: "alias is not a valid RFC 5321 mailbox address" };
  }
  if (!alias.primaryIdentityId) {
    return { ok: false, reason: "alias must reference a primary identity" };
  }
  const aliasDomain = domainOf(alias.aliasEmail);
  const expected = (primaryDomain ?? "").trim().toLowerCase();
  if (!expected) return { ok: false, reason: "primary domain is required for alias scoping" };
  if (aliasDomain !== expected) {
    return {
      ok: false,
      reason: `alias domain ${aliasDomain} does not match primary account domain ${expected}`,
    };
  }
  return { ok: true };
}

// ── Reporting ─────────────────────────────────────────────────────────────────

export function formatIdentityReport(identities: MailIdentity[]): string {
  if (!identities.length) return "no identities configured";
  const lines = identities.map((i) => {
    const flags: string[] = [];
    if (i.isDefault) flags.push("default");
    if (i.replyTo) flags.push(`reply-to=${i.replyTo}`);
    if (i.htmlSignature) flags.push("html-sig");
    if (i.textSignature) flags.push("text-sig");
    const tail = flags.length ? ` [${flags.join(", ")}]` : "";
    return `- ${i.displayName} <${i.email}>${tail}`;
  });
  return `${identities.length} identit${identities.length === 1 ? "y" : "ies"}:\n${lines.join("\n")}`;
}

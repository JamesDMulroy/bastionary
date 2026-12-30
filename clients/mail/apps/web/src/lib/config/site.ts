/**
 * Public identity of this mail deployment, set by the operator.
 *
 * Bastionary Mail is self-hosted: nothing here points at a hosted service.
 * NEXT_PUBLIC_* values are read with literal `process.env.NAME` access so
 * Next.js can inline them into client bundles.
 */

function clean(value: string | undefined): string | undefined {
  const trimmed = value?.trim();
  return trimmed ? trimmed.replace(/\/+$/, "") : undefined;
}

/** Public URL of the web client, e.g. https://mail.example.com. */
export const MAIL_SITE_URL: string =
  clean(process.env.NEXT_PUBLIC_BASTIONARY_MAIL_URL) ?? "http://localhost:3000";

/** Host name of the web client. */
export const MAIL_SITE_HOST: string = new URL(MAIL_SITE_URL).hostname;

/** Host of the mail server (JMAP, IMAP, SMTP, DAV). Defaults to the web host. */
export const MAIL_SERVER_HOST: string =
  clean(process.env.NEXT_PUBLIC_BASTIONARY_MAIL_SERVER_HOST) ?? MAIL_SITE_HOST;

/** Mail domain offered by autoconfig when the client sends no address. */
export const MAIL_DEFAULT_DOMAIN: string =
  clean(process.env.BASTIONARY_MAIL_DOMAIN) ?? MAIL_SERVER_HOST;

/** Origin of the Bastionary identity server, if configured. */
export function bastionaryOrigin(): string | undefined {
  const issuer =
    clean(process.env.BASTIONARY_OIDC_ISSUER) ?? clean(process.env.NEXT_PUBLIC_BASTIONARY_OIDC_ISSUER);
  if (!issuer) return undefined;
  try {
    return new URL(issuer).origin;
  } catch {
    return undefined;
  }
}

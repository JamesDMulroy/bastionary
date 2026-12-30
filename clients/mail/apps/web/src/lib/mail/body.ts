import type { Email } from "@bastionary-mail/core";

function escapeHtml(text: string): string {
  return text.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
}

/**
 * The HTML to show for a message: its HTML part, else its text part turned into
 * paragraphs, else "". The result still has to go through sanitizeHtml.
 */
export function resolveHtml(email: Pick<Email, "htmlBody" | "textBody" | "bodyValues"> | null): string {
  if (!email) {
    return "";
  }
  const values = email.bodyValues ?? {};

  const htmlPart = email.htmlBody?.find((part) => part.partId && values[part.partId]?.value);
  if (htmlPart?.partId) {
    return values[htmlPart.partId]?.value ?? "";
  }

  const textPart = email.textBody?.find((part) => part.partId && values[part.partId]?.value);
  if (textPart?.partId) {
    const text = values[textPart.partId]?.value ?? "";
    return text
      .split("\n")
      .map((line) => `<p>${escapeHtml(line)}</p>`)
      .join("");
  }

  return "";
}

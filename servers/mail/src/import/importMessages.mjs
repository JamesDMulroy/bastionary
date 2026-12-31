import { parseMime } from "../mime/parse.mjs";
import { storeParsedAttachments } from "../store/blobs.mjs";

export function importMessages(store, accountId, mailboxId, rawMessages) {
  // A message is a duplicate only when its Message-ID, date and size all match
  // one already stored: some senders (Google alerts, for one) reuse a
  // Message-ID for different messages, and some messages have none at all.
  const keyOf = (messageId, sentAt, size) => `${messageId ?? ""}|${sentAt ?? ""}|${size}`;
  const known = new Set(
    store
      .getEmails(accountId, store.queryEmailIds(accountId, {}).ids)
      .map((e) => keyOf(e.messageId, e.sentAt, e.size)),
  );
  let imported = 0;
  let skipped = 0;
  for (const raw of rawMessages ?? []) {
    try {
      if (!String(raw ?? "").trim()) {
        skipped++;
        continue;
      }
      const parsed = parseMime(raw);
      const size = Buffer.byteLength(String(raw), "utf8");
      const key = keyOf(parsed.messageId, parsed.sentAt, size);
      if (known.has(key)) {
        skipped++;
        continue;
      }
      const now = Date.now();
      store.createEmail(accountId, {
        mailboxIds: [mailboxId],
        keywords: ["$seen"],
        from: parsed.from,
        to: parsed.to,
        cc: parsed.cc?.length ? parsed.cc : null,
        subject: parsed.subject,
        messageId: parsed.messageId,
        inReplyTo: parsed.inReplyTo,
        references: parsed.references,
        textBody: parsed.textBody,
        htmlBody: parsed.htmlBody,
        hasAttachment: parsed.hasAttachment,
        attachments: storeParsedAttachments(store, accountId, parsed.attachments, now),
        size,
        // Imported mail keeps its own date, so old mail does not show up as new.
        receivedAt: parsed.sentAt ?? now,
        sentAt: parsed.sentAt ?? now,
      });
      known.add(key);
      imported++;
    } catch {
      skipped++;
    }
  }
  return { imported, skipped };
}

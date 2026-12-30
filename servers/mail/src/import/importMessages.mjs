import { parseMime } from "../mime/parse.mjs";
import { storeParsedAttachments } from "../store/blobs.mjs";

export function importMessages(store, accountId, mailboxId, rawMessages) {
  const known = new Set(
    store
      .getEmails(accountId, store.queryEmailIds(accountId, {}).ids)
      .map((e) => e.messageId)
      .filter(Boolean),
  );
  let imported = 0;
  let skipped = 0;
  for (const raw of rawMessages ?? []) {
    try {
      const parsed = parseMime(raw);
      if (!parsed.messageId || known.has(parsed.messageId)) {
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
        size: Buffer.byteLength(String(raw), "utf8"),
        receivedAt: now,
        sentAt: parsed.sentAt ?? now,
      });
      known.add(parsed.messageId);
      imported++;
    } catch {
      skipped++;
    }
  }
  return { imported, skipped };
}

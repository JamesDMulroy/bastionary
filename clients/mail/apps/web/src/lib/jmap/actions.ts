"use client";

import type { Email, Mailbox } from "@bastionarymail/core";
import { getBrowserJmapClient } from "./client";

function mailboxRoleId(mailboxes: Mailbox[], role: NonNullable<Mailbox["role"]>): string | null {
  return mailboxes.find((mailbox) => mailbox.role === role)?.id ?? null;
}

async function updateMailboxMembership(
  accountId: string,
  email: Email,
  mailboxIds: Record<string, boolean>,
) {
  const client = await getBrowserJmapClient();
  await client.emailSet({
    accountId,
    update: {
      [email.id]: {
        mailboxIds,
      },
    },
  });
}

export async function archiveEmail(
  accountId: string,
  email: Email,
  mailboxes: Mailbox[],
): Promise<void> {
  const archiveMailboxId = mailboxRoleId(mailboxes, "archive");
  if (!archiveMailboxId) {
    throw new Error("Archive mailbox is not available for this account.");
  }

  const nextMailboxIds: Record<string, boolean> = {};
  nextMailboxIds[archiveMailboxId] = true;

  for (const mailboxId of Object.keys(email.mailboxIds)) {
    const mailbox = mailboxes.find((candidate) => candidate.id === mailboxId);
    if (mailbox?.role && !["inbox", "trash", "junk"].includes(mailbox.role)) {
      nextMailboxIds[mailboxId] = true;
    }
  }

  await updateMailboxMembership(accountId, email, nextMailboxIds);
}

export async function trashEmail(
  accountId: string,
  email: Email,
  mailboxes: Mailbox[],
): Promise<void> {
  const trashMailboxId = mailboxRoleId(mailboxes, "trash");
  if (!trashMailboxId) {
    throw new Error("Trash mailbox is not available for this account.");
  }

  await updateMailboxMembership(accountId, email, { [trashMailboxId]: true });
}

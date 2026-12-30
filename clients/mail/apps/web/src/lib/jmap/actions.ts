"use client";

import type { Email, Mailbox } from "@bastionary-mail/core";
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

/** Turn one keyword ($flagged, $seen, ...) on or off; returns the updated copy. */
export async function setKeyword(
  accountId: string,
  email: Email,
  keyword: string,
  on: boolean,
): Promise<Email> {
  const client = await getBrowserJmapClient();
  await client.emailSet({
    accountId,
    update: { [email.id]: { [`keywords/${keyword}`]: on ? true : null } },
  });
  const keywords = { ...email.keywords };
  if (on) keywords[keyword] = true;
  else delete keywords[keyword];
  return { ...email, keywords };
}

/** Move a message to exactly one mailbox. */
export async function moveEmail(accountId: string, email: Email, mailboxId: string): Promise<Email> {
  await updateMailboxMembership(accountId, email, { [mailboxId]: true });
  return { ...email, mailboxIds: { [mailboxId]: true } };
}

async function postMail(path: string, body: unknown): Promise<void> {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!response.ok) {
    const detail = (await response.json().catch(() => null)) as { error?: string } | null;
    throw new Error(detail?.error ?? `Request failed (${response.status}).`);
  }
}

/** Snooze messages until a time; they return to the inbox, unread, when it passes. */
export function snoozeEmails(emailIds: string[], until: Date): Promise<void> {
  return postMail("/api/mail/snooze", { emailIds, untilIso: until.toISOString() });
}

/** Add or remove user labels. */
export function changeLabels(
  emailIds: string[],
  change: { add?: string[]; remove?: string[] },
): Promise<void> {
  return postMail("/api/mail/labels", { emailIds, ...change });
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

// Dev/verification seed — an in-memory store populated with a demo account,
// standard mailboxes, an identity, and a small threaded inbox, plus a dev bearer
// token that maps to it. Used by the local bootstrap (node src/server.mjs) and the
// real-HTTP round-trip test. NOT a production path: production injects the durable
// store + a real token resolver (OIDC/password login).

import { createMemoryStore } from "../store/memoryStore.mjs";

export const DEV_TOKEN = "dev-bastionary-mail-token";

const HOUR = 3_600_000;
const BASE = Date.parse("2026-07-06T09:00:00.000Z");

// Seed the demo account/mailboxes/identity/mail into `store` (defaults to a fresh
// in-memory store; pass a durable SQLite store to seed persistently).
export function createDemoStore(store = createMemoryStore()) {
  const account = store.createAccount({
    email: "demo@mail.example.net",
    oidcSubject: "demo",
    displayName: "Demo User",
  });
  const accountId = account.id;

  const inbox = store.createMailbox(accountId, { name: "Inbox", role: "inbox" });
  const sent = store.createMailbox(accountId, { name: "Sent", role: "sent" });
  const drafts = store.createMailbox(accountId, { name: "Drafts", role: "drafts" });
  const archive = store.createMailbox(accountId, { name: "Archive", role: "archive" });
  const trash = store.createMailbox(accountId, { name: "Trash", role: "trash" });

  store.addIdentity(accountId, {
    email: "demo@mail.example.net",
    name: "Demo User",
    textSignature: "— Sent with Bastionary Mail",
  });

  const calendar = store.createCalendar(accountId, {
    name: "Personal",
    color: "#3b82f6",
    isDefault: true,
    timeZone: "UTC",
  });
  store.createEvent(accountId, {
    calendarId: calendar.id,
    uid: "demo-welcome@mail.example.net",
    title: "Welcome call",
    start: "2026-07-07T10:00:00Z",
    duration: "PT30M",
    timeZone: "UTC",
    status: "confirmed",
  });

  // A welcome message.
  store.createEmail(accountId, {
    mailboxIds: [inbox.id],
    keywords: [],
    from: [{ name: "Bastionary Mail", email: "hello@mail.example.net" }],
    to: [{ name: "Demo User", email: "demo@mail.example.net" }],
    subject: "Welcome to Bastionary Mail",
    messageId: "<welcome@mail.example.net>",
    textBody: "Welcome to your new mailbox. This message is served by the first-party Bastionary Mail mail server.",
    htmlBody: "<p>Welcome to your new mailbox. This message is served by the first-party <strong>Bastionary Mail</strong> mail server.</p>",
    receivedAt: BASE,
    sentAt: BASE,
  });

  // A 2-message thread (root + reply), reply is unread.
  store.createEmail(accountId, {
    mailboxIds: [inbox.id],
    keywords: ["$seen"],
    from: [{ name: "Alice Rivera", email: "alice@example.com" }],
    to: [{ name: "Demo User", email: "demo@mail.example.net" }],
    subject: "Project kickoff",
    messageId: "<kickoff-1@example.com>",
    textBody: "Hi — are we still on for the kickoff on Thursday?",
    receivedAt: BASE + HOUR,
    sentAt: BASE + HOUR,
  });
  store.createEmail(accountId, {
    mailboxIds: [inbox.id],
    keywords: [],
    from: [{ name: "Alice Rivera", email: "alice@example.com" }],
    to: [{ name: "Demo User", email: "demo@mail.example.net" }],
    subject: "Re: Project kickoff",
    messageId: "<kickoff-2@example.com>",
    inReplyTo: "<kickoff-1@example.com>",
    references: ["<kickoff-1@example.com>"],
    textBody: "Following up — sending the agenda shortly.",
    receivedAt: BASE + 2 * HOUR,
    sentAt: BASE + 2 * HOUR,
  });

  return { store, accountId, mailboxes: { inbox, sent, drafts, archive, trash } };
}

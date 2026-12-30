import { getJmapSessionUrl, requireServerSession } from "@/lib/auth/server-session";
import type { ServerSession } from "@/lib/auth/types";
import type { Email, JMAPSession, Mailbox } from "@bastionary-mail/core";
import { JMAPClient } from "@bastionary-mail/core";
import { viewQueryFilter } from "./labels";

const MAIL_CAPABILITY = "urn:ietf:params:jmap:mail";
const PAGE_SIZE = 50;

const MESSAGE_LIST_PROPERTIES = [
  "id",
  "threadId",
  "mailboxIds",
  "keywords",
  "from",
  "to",
  "subject",
  "preview",
  "receivedAt",
  "sentAt",
  "hasAttachment",
  "size",
];

const MESSAGE_DETAIL_PROPERTIES = [
  ...MESSAGE_LIST_PROPERTIES,
  "cc",
  "bcc",
  "replyTo",
  "sender",
  "htmlBody",
  "textBody",
  "bodyValues",
  "attachments",
];

export interface MailPagePayload {
  accountId: string;
  session: ServerSession;
  jmapSession: JMAPSession;
}

export interface MailboxPageData {
  accountId: string;
  mailboxes: Mailbox[];
}

export interface MailboxMessagesPageData extends MailboxPageData {
  mailboxId: string;
  messages: Email[];
  nextPosition: number | null;
  total: number;
}

export interface ReadPanePageData extends MailboxMessagesPageData {
  email: Email | null;
}

async function createServerJmapClient(accessToken: string): Promise<JMAPClient> {
  const sessionResponse = await fetch(getJmapSessionUrl(), {
    headers: {
      Accept: "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    cache: "no-store",
  });

  if (!sessionResponse.ok) {
    throw new Error(`Unable to load JMAP session (${sessionResponse.status}).`);
  }

  const session = (await sessionResponse.json()) as JMAPSession;

  return new JMAPClient(session, undefined, {
    auth: {
      type: "bearer",
      token: accessToken,
    },
  });
}

function sortMailboxes(mailboxes: Mailbox[]): Mailbox[] {
  const roleRank: Record<string, number> = {
    inbox: 0,
    important: 1,
    archive: 2,
    drafts: 3,
    sent: 4,
    trash: 5,
    junk: 6,
    all: 7,
  };

  return [...mailboxes].sort((left, right) => {
    const leftRank = left.role ? (roleRank[left.role] ?? 20) : 10;
    const rightRank = right.role ? (roleRank[right.role] ?? 20) : 10;

    if (leftRank !== rightRank) {
      return leftRank - rightRank;
    }

    if (left.sortOrder !== right.sortOrder) {
      return left.sortOrder - right.sortOrder;
    }

    return left.name.localeCompare(right.name);
  });
}

async function resolveMailContext(): Promise<{ payload: MailPagePayload; client: JMAPClient }> {
  const session = await requireServerSession();
  const client = await createServerJmapClient(session.accessToken);
  const jmapSession = client.session;
  const accountId =
    session.accountId ??
    jmapSession.primaryAccounts[MAIL_CAPABILITY] ??
    Object.keys(jmapSession.accounts)[0];

  if (!accountId) {
    throw new Error("No JMAP mail account is available for the current user.");
  }

  return {
    payload: {
      accountId,
      session,
      jmapSession,
    },
    client,
  };
}

async function fetchSortedMailboxes(client: JMAPClient, accountId: string): Promise<Mailbox[]> {
  const mailboxResponse = await client.mailboxGet({ accountId, ids: null });
  return sortMailboxes(mailboxResponse.list);
}

async function fetchMailboxMessages(
  client: JMAPClient,
  accountId: string,
  mailboxId: string,
  position = 0,
  limit = PAGE_SIZE,
): Promise<Pick<MailboxMessagesPageData, "messages" | "nextPosition" | "total">> {
  const query = await client.emailQuery({
    accountId,
    filter: viewQueryFilter(mailboxId),
    sort: [{ property: "receivedAt", isAscending: false }],
    position,
    limit,
    calculateTotal: true,
  });

  let messages: Email[] = [];
  if (query.ids.length > 0) {
    const emails = await client.emailGet({
      accountId,
      ids: query.ids,
      properties: MESSAGE_LIST_PROPERTIES,
      fetchTextBodyValues: false,
      fetchHTMLBodyValues: false,
    });
    const emailById = new Map(emails.list.map((email) => [email.id, email]));
    messages = query.ids
      .map((id) => emailById.get(id))
      .filter((email): email is Email => Boolean(email));
  }

  const totalCount = query.total ?? position + messages.length;
  const nextPosition = position + messages.length < totalCount ? position + messages.length : null;

  return {
    messages,
    nextPosition,
    total: totalCount,
  };
}

export async function getMailboxPageData(): Promise<MailboxPageData> {
  const { payload, client } = await resolveMailContext();

  return {
    accountId: payload.accountId,
    mailboxes: await fetchSortedMailboxes(client, payload.accountId),
  };
}

export async function getMailboxMessagesPageData(
  mailboxId: string,
  position = 0,
  limit = PAGE_SIZE,
): Promise<MailboxMessagesPageData> {
  const { payload, client } = await resolveMailContext();
  const [mailboxes, messageData] = await Promise.all([
    fetchSortedMailboxes(client, payload.accountId),
    fetchMailboxMessages(client, payload.accountId, mailboxId, position, limit),
  ]);

  return {
    accountId: payload.accountId,
    mailboxes,
    mailboxId,
    ...messageData,
  };
}

export async function getReadPanePageData(
  mailboxId: string,
  emailId: string,
): Promise<ReadPanePageData> {
  const { payload, client } = await resolveMailContext();
  const [mailboxes, messageData, emailResponse] = await Promise.all([
    fetchSortedMailboxes(client, payload.accountId),
    fetchMailboxMessages(client, payload.accountId, mailboxId),
    client.emailGet({
      accountId: payload.accountId,
      ids: [emailId],
      properties: MESSAGE_DETAIL_PROPERTIES,
      fetchTextBodyValues: true,
      fetchHTMLBodyValues: true,
      maxBodyValueBytes: 256000,
    }),
  ]);
  const email = emailResponse.list[0] ?? null;

  if (email && !email.keywords.$seen) {
    await client.emailSet({
      accountId: payload.accountId,
      update: {
        [email.id]: {
          keywords: {
            ...email.keywords,
            $seen: true,
          },
        },
      },
    });

    email.keywords = {
      ...email.keywords,
      $seen: true,
    };
  }

  return {
    accountId: payload.accountId,
    mailboxes,
    mailboxId,
    ...messageData,
    email,
  };
}

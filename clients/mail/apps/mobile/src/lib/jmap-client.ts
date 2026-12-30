import * as AuthSession from "expo-auth-session";
import { JMAPClient, type Email, type JMAPSession, type Mailbox } from "@bastionary-mail/core";
import {
  clearAuthSession,
  isSessionExpired,
  normalizeTokenResponse,
  readAuthSession,
  writeAuthSession,
  type StoredAuthSession,
} from "./auth-store";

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
] as const;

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
] as const;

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

function requireEnv(name: string): string {
  const value = process.env[name];
  if (!value) {
    throw new Error(`Missing ${name}.`);
  }

  return value;
}

function getJmapSessionUrl(): string {
  return requireEnv("EXPO_PUBLIC_BASTIONARY_JMAP_SESSION_URL");
}

function getOidcClientId(): string {
  return requireEnv("EXPO_PUBLIC_BASTIONARY_OIDC_CLIENT_ID");
}

function getOidcScope(): string[] {
  return (process.env.EXPO_PUBLIC_BASTIONARY_OIDC_SCOPE ?? "openid profile email offline_access")
    .split(/\s+/)
    .filter(Boolean);
}

function getDiscovery(): Pick<AuthSession.DiscoveryDocument, "tokenEndpoint"> {
  return {
    tokenEndpoint: requireEnv("EXPO_PUBLIC_BASTIONARY_OIDC_TOKEN_ENDPOINT"),
  };
}

async function discoverJmapSession(accessToken: string): Promise<JMAPSession> {
  const response = await fetch(getJmapSessionUrl(), {
    headers: {
      Accept: "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
  });

  if (!response.ok) {
    throw new Error(`Unable to load JMAP session (${response.status}).`);
  }

  return (await response.json()) as JMAPSession;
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
    const leftRank = left.role ? roleRank[left.role] ?? 20 : 10;
    const rightRank = right.role ? roleRank[right.role] ?? 20 : 10;

    if (leftRank !== rightRank) {
      return leftRank - rightRank;
    }

    if (left.sortOrder !== right.sortOrder) {
      return left.sortOrder - right.sortOrder;
    }

    return left.name.localeCompare(right.name);
  });
}

function resolveAccountId(session: JMAPSession): string {
  const accountId = session.primaryAccounts[MAIL_CAPABILITY] ?? Object.keys(session.accounts)[0];
  if (!accountId) {
    throw new Error("No JMAP mail account is available for the current user.");
  }

  return accountId;
}

let refreshPromise: Promise<StoredAuthSession> | null = null;
let clientPromise: Promise<JMAPClient> | null = null;

export async function refreshStoredAuthorization(current?: StoredAuthSession | null): Promise<StoredAuthSession> {
  if (refreshPromise) {
    return refreshPromise;
  }

  refreshPromise = (async () => {
    const session = current ?? (await readAuthSession());
    if (!session?.refreshToken) {
      throw new Error("No refresh token is available.");
    }

    const response = await AuthSession.refreshAsync(
      {
        clientId: getOidcClientId(),
        refreshToken: session.refreshToken,
        scopes: getOidcScope(),
      },
      getDiscovery(),
    );
    const next = normalizeTokenResponse(response, session);
    await writeAuthSession(next);
    return next;
  })();

  try {
    return await refreshPromise;
  } catch (error) {
    await clearAuthSession();
    clientPromise = null;
    throw error;
  } finally {
    refreshPromise = null;
  }
}

async function ensureAuthorizedSession(): Promise<StoredAuthSession> {
  const session = await readAuthSession();
  if (!session) {
    throw new Error("Authentication is required.");
  }

  if (isSessionExpired(session)) {
    return refreshStoredAuthorization(session);
  }

  return session;
}

async function authorizedFetch(input: RequestInfo | URL, init: RequestInit = {}): Promise<Response> {
  let session = await ensureAuthorizedSession();

  const headers = new Headers(init.headers);
  headers.set("Authorization", `Bearer ${session.accessToken}`);

  let response = await fetch(input, {
    ...init,
    headers,
  });

  if (response.status === 401 && session.refreshToken) {
    session = await refreshStoredAuthorization(session);
    const retryHeaders = new Headers(init.headers);
    retryHeaders.set("Authorization", `Bearer ${session.accessToken}`);

    response = await fetch(input, {
      ...init,
      headers: retryHeaders,
    });
  }

  return response;
}

async function createBrowserJmapClient(): Promise<JMAPClient> {
  const authSession = await ensureAuthorizedSession();
  const jmapSession = await discoverJmapSession(authSession.accessToken);

  return new JMAPClient(jmapSession, async (input, init) => authorizedFetch(input, init));
}

export async function getBrowserJmapClient(): Promise<JMAPClient> {
  clientPromise ??= createBrowserJmapClient();
  return clientPromise;
}

export function resetBrowserJmapClient(): void {
  clientPromise = null;
}

async function resolveMailContext(): Promise<{ accountId: string; client: JMAPClient }> {
  const client = await getBrowserJmapClient();

  return {
    accountId: resolveAccountId(client.session),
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
    filter: { inMailbox: mailboxId },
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
      properties: [...MESSAGE_LIST_PROPERTIES],
      fetchTextBodyValues: false,
      fetchHTMLBodyValues: false,
    });
    const emailById = new Map(emails.list.map((email) => [email.id, email]));
    messages = query.ids.map((id) => emailById.get(id)).filter((email): email is Email => Boolean(email));
  }

  const totalCount = query.total ?? position + messages.length;
  const nextPosition = position + messages.length < totalCount ? position + messages.length : null;

  return {
    messages,
    nextPosition,
    total: totalCount,
  };
}

function mailboxRoleId(mailboxes: Mailbox[], role: NonNullable<Mailbox["role"]>): string | null {
  return mailboxes.find((mailbox) => mailbox.role === role)?.id ?? null;
}

async function updateMailboxMembership(accountId: string, email: Email, update: Record<string, unknown>) {
  const client = await getBrowserJmapClient();
  await client.emailSet({
    accountId,
    update: {
      [email.id]: update,
    },
  });
}

export async function loadMailboxPageData(): Promise<MailboxPageData> {
  const { accountId, client } = await resolveMailContext();

  return {
    accountId,
    mailboxes: await fetchSortedMailboxes(client, accountId),
  };
}

export async function loadMailboxMessagesPageData(
  mailboxId: string,
  position = 0,
  limit = PAGE_SIZE,
): Promise<MailboxMessagesPageData> {
  const { accountId, client } = await resolveMailContext();
  const [mailboxes, messageData] = await Promise.all([
    fetchSortedMailboxes(client, accountId),
    fetchMailboxMessages(client, accountId, mailboxId, position, limit),
  ]);

  return {
    accountId,
    mailboxes,
    mailboxId,
    ...messageData,
  };
}

export async function loadReadPanePageData(mailboxId: string, emailId: string): Promise<ReadPanePageData> {
  const { accountId, client } = await resolveMailContext();
  const [mailboxes, messageData, emailResponse] = await Promise.all([
    fetchSortedMailboxes(client, accountId),
    fetchMailboxMessages(client, accountId, mailboxId),
    client.emailGet({
      accountId,
      ids: [emailId],
      properties: [...MESSAGE_DETAIL_PROPERTIES],
      fetchTextBodyValues: true,
      fetchHTMLBodyValues: true,
      maxBodyValueBytes: 256000,
    }),
  ]);
  const email = emailResponse.list[0] ?? null;

  if (email && !email.keywords.$seen) {
    await updateMailboxMembership(accountId, email, {
      keywords: {
        ...email.keywords,
        $seen: true,
      },
    });
    email.keywords = {
      ...email.keywords,
      $seen: true,
    };
  }

  return {
    accountId,
    mailboxes,
    mailboxId,
    ...messageData,
    email,
  };
}

export async function archiveEmail(accountId: string, email: Email, mailboxes: Mailbox[]): Promise<void> {
  const archiveMailboxId = mailboxRoleId(mailboxes, "archive");
  if (!archiveMailboxId) {
    throw new Error("Archive mailbox is not available for this account.");
  }

  const nextMailboxIds: Record<string, boolean> = {
    [archiveMailboxId]: true,
  };

  for (const mailboxId of Object.keys(email.mailboxIds)) {
    const mailbox = mailboxes.find((candidate) => candidate.id === mailboxId);
    if (mailbox?.role && !["inbox", "trash", "junk"].includes(mailbox.role)) {
      nextMailboxIds[mailboxId] = true;
    }
  }

  await updateMailboxMembership(accountId, email, {
    mailboxIds: nextMailboxIds,
    keywords: {
      ...email.keywords,
      $seen: true,
    },
  });
}

export async function snoozeEmail(accountId: string, email: Email, mailboxes: Mailbox[]): Promise<void> {
  const archiveMailboxId = mailboxRoleId(mailboxes, "archive");
  if (!archiveMailboxId) {
    throw new Error("Archive mailbox is not available for this account.");
  }

  await updateMailboxMembership(accountId, email, {
    mailboxIds: {
      [archiveMailboxId]: true,
    },
    keywords: {
      ...email.keywords,
      $seen: true,
      $snoozed: true,
    },
  });
}

export async function trashEmail(accountId: string, email: Email, mailboxes: Mailbox[]): Promise<void> {
  const trashMailboxId = mailboxRoleId(mailboxes, "trash");
  if (!trashMailboxId) {
    throw new Error("Trash mailbox is not available for this account.");
  }

  await updateMailboxMembership(accountId, email, {
    mailboxIds: {
      [trashMailboxId]: true,
    },
  });
}

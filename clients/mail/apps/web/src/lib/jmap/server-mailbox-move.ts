import { getJmapSessionUrl } from "@/lib/auth/server-session";
import {
  type Email,
  type JMAPGetResponse,
  type JMAPInvocation,
  type JMAPRequest,
  type JMAPResponse,
  type JMAPSetResponse,
  JMAP_CORE_CAPABILITY_URI,
  JMAP_MAIL_CAPABILITY_URI,
  type Mailbox,
  type MailboxRole,
} from "@bastionary-mail/core";

interface JmapSessionResponse {
  apiUrl: string;
  primaryAccounts: Record<string, string>;
}

async function fetchJmapSession(accessToken: string): Promise<JmapSessionResponse> {
  const response = await fetch(getJmapSessionUrl(), {
    headers: {
      Accept: "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    cache: "no-store",
  });
  if (!response.ok) {
    throw new Error(`jmap_session_${response.status}`);
  }
  return (await response.json()) as JmapSessionResponse;
}

async function jmapInvoke(
  apiUrl: string,
  accessToken: string,
  methodCalls: JMAPInvocation[],
): Promise<JMAPResponse> {
  const requestBody: JMAPRequest = {
    using: [JMAP_CORE_CAPABILITY_URI, JMAP_MAIL_CAPABILITY_URI],
    methodCalls,
  };
  const response = await fetch(apiUrl, {
    method: "POST",
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify(requestBody),
    cache: "no-store",
  });
  if (!response.ok) {
    throw new Error(`jmap_invoke_${response.status}`);
  }
  return (await response.json()) as JMAPResponse;
}

function findResponse<T>(response: JMAPResponse, methodName: string, callId: string): T {
  const tuple = response.methodResponses.find(
    (entry) => entry[0] === methodName && entry[2] === callId,
  );
  if (!tuple) {
    throw new Error(`jmap_missing_${methodName}`);
  }
  return tuple[1] as T;
}

export interface MoveResult {
  updated: number;
  failed: string[];
}

/**
 * Move a set of emails to a target mailbox role (archive or trash) by
 * issuing a single JMAP request that resolves the target mailbox, the
 * current mailbox membership of every email, and the resulting
 * Email/set patch in one round-trip.
 *
 * Mirrors the behavior of the client-side `archiveEmail` / `trashEmail`
 * helpers in `lib/jmap/actions.ts` but executes server-side using the
 * authenticated session's access token, closing the API-mandate gap
 * for `/api/mail/archive` and `/api/mail/trash`.
 */
export async function moveEmailsToRole(options: {
  accessToken: string;
  accountIdHint: string | null;
  emailIds: string[];
  targetRole: Extract<MailboxRole, "archive" | "trash">;
}): Promise<MoveResult> {
  const { accessToken, accountIdHint, emailIds, targetRole } = options;

  if (emailIds.length === 0) {
    return { updated: 0, failed: [] };
  }

  const session = await fetchJmapSession(accessToken);
  const accountId = accountIdHint ?? session.primaryAccounts[JMAP_MAIL_CAPABILITY_URI];
  if (!accountId) {
    throw new Error("jmap_no_account");
  }

  // Step 1: resolve mailboxes + emails so we can compute mailboxIds patches.
  const lookup = await jmapInvoke(session.apiUrl, accessToken, [
    ["Mailbox/get", { accountId, ids: null, properties: ["id", "role"] }, "mailboxes"],
    ["Email/get", { accountId, ids: emailIds, properties: ["id", "mailboxIds"] }, "emails"],
  ]);

  const mailboxes = findResponse<JMAPGetResponse<Mailbox>>(lookup, "Mailbox/get", "mailboxes");
  const emails = findResponse<JMAPGetResponse<Email>>(lookup, "Email/get", "emails");

  const targetMailboxId = mailboxes.list.find((mailbox) => mailbox.role === targetRole)?.id;
  if (!targetMailboxId) {
    throw new Error(`jmap_no_${targetRole}_mailbox`);
  }

  const update: Record<string, { mailboxIds: Record<string, boolean> }> = {};
  const failed: string[] = [];

  for (const emailId of emailIds) {
    const email = emails.list.find((entry) => entry.id === emailId);
    if (!email) {
      failed.push(emailId);
      continue;
    }

    const nextMailboxIds: Record<string, boolean> = { [targetMailboxId]: true };

    if (targetRole === "archive") {
      // Preserve labels / non-system mailbox memberships when archiving.
      for (const mailboxId of Object.keys(email.mailboxIds)) {
        const mailbox = mailboxes.list.find((candidate) => candidate.id === mailboxId);
        if (mailbox?.role && !["inbox", "trash", "junk"].includes(mailbox.role)) {
          nextMailboxIds[mailboxId] = true;
        }
      }
    }

    update[emailId] = { mailboxIds: nextMailboxIds };
  }

  if (Object.keys(update).length === 0) {
    return { updated: 0, failed };
  }

  // Step 2: apply Email/set with the computed mailboxIds patches.
  const setResponse = await jmapInvoke(session.apiUrl, accessToken, [
    ["Email/set", { accountId, update }, "email-set"],
  ]);

  const setResult = findResponse<JMAPSetResponse<Email>>(setResponse, "Email/set", "email-set");
  const updatedCount = setResult.updated ? Object.keys(setResult.updated).length : 0;
  if (setResult.notUpdated) {
    for (const emailId of Object.keys(setResult.notUpdated)) {
      if (!failed.includes(emailId)) {
        failed.push(emailId);
      }
    }
  }

  return { updated: updatedCount, failed };
}

// RFC 8620 1.2: an Id is 1-255 characters of URL-safe base64 ([A-Za-z0-9_-]).
const JMAP_ID_RE = /^[A-Za-z0-9_-]{1,255}$/;

/** Most messages one mail action may touch in a single request. */
export const MAX_EMAIL_IDS_PER_REQUEST = 500;

/** Email ids from `{emailId}` or `{emailIds: [...]}`. Null when missing, malformed or too many. */
export function parseEmailIdsFromBody(body: unknown): string[] | null {
  if (!body || typeof body !== "object") {
    return null;
  }
  const record = body as { emailId?: unknown; emailIds?: unknown };
  if (typeof record.emailId === "string") {
    return JMAP_ID_RE.test(record.emailId) ? [record.emailId] : null;
  }
  if (Array.isArray(record.emailIds)) {
    const ids = record.emailIds;
    if (ids.length === 0 || ids.length > MAX_EMAIL_IDS_PER_REQUEST) return null;
    if (!ids.every((value): value is string => typeof value === "string" && JMAP_ID_RE.test(value))) {
      return null;
    }
    return [...new Set(ids as string[])];
  }
  return null;
}

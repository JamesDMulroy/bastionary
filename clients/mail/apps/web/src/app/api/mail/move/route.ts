import { readJsonCapped } from "@/lib/request-size-limit";
import { getJmapSessionUrl, getServerSession } from "@/lib/auth/server-session";
import { parseEmailIdsFromBody } from "@/lib/jmap/server-mailbox-move";
import {
  type Email,
  type JMAPInvocation,
  type JMAPRequest,
  type JMAPResponse,
  type JMAPSetResponse,
  JMAP_CORE_CAPABILITY_URI,
  JMAP_MAIL_CAPABILITY_URI,
} from "@bastionary-mail/core";
import { type NextRequest, NextResponse } from "next/server";

// POST /api/mail/move
//
// Body: {
//   emailId | emailIds: string[],
//   mailboxId: string,   // destination mailbox ID
// }
//
// Replaces each email's mailboxIds map with the single target mailbox
// via JMAP Email/set. This is a hard move — the email leaves all current
// mailboxes and lands exclusively in the target. Closes the API-mandate
// gap for the folder-move action.
export async function POST(request: NextRequest) {
  const session = await getServerSession(request);
  if (!session) {
    return NextResponse.json({ error: "unauthorized" }, { status: 401 });
  }

  let body: unknown;
  try {
    body = await readJsonCapped(request);
  } catch {
    return NextResponse.json({ error: "invalid_json" }, { status: 400 });
  }

  const emailIds = parseEmailIdsFromBody(body);
  if (!emailIds) {
    return NextResponse.json({ error: "missing_email_id" }, { status: 400 });
  }

  const record = body as { mailboxId?: unknown };
  if (typeof record.mailboxId !== "string" || record.mailboxId.length === 0) {
    return NextResponse.json({ error: "missing_mailbox_id" }, { status: 400 });
  }

  try {
    const result = await moveEmails({
      accessToken: session.accessToken,
      accountIdHint: session.accountId,
      emailIds,
      targetMailboxId: record.mailboxId,
    });
    return NextResponse.json(
      { ok: true, updated: result.updated, failed: result.failed },
      { headers: { "Cache-Control": "no-store, max-age=0" } },
    );
  } catch {
    return NextResponse.json({ error: "jmap_error" }, { status: 502 });
  }
}

interface JmapSessionResponse {
  apiUrl: string;
  primaryAccounts: Record<string, string>;
}

async function fetchJmapSession(accessToken: string): Promise<JmapSessionResponse> {
  const response = await fetch(getJmapSessionUrl(), {
    headers: { Accept: "application/json", Authorization: `Bearer ${accessToken}` },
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

async function moveEmails(options: {
  accessToken: string;
  accountIdHint: string | null;
  emailIds: string[];
  targetMailboxId: string;
}): Promise<{ updated: number; failed: string[] }> {
  const { accessToken, accountIdHint, emailIds, targetMailboxId } = options;

  if (emailIds.length === 0) {
    return { updated: 0, failed: [] };
  }

  const session = await fetchJmapSession(accessToken);
  const accountId = accountIdHint ?? session.primaryAccounts[JMAP_MAIL_CAPABILITY_URI];
  if (!accountId) {
    throw new Error("jmap_no_account");
  }

  // Build an update patch for each email: replace mailboxIds with target
  const update: Record<string, { mailboxIds: Record<string, true> }> = {};
  for (const emailId of emailIds) {
    update[emailId] = { mailboxIds: { [targetMailboxId]: true } };
  }

  const setResponse = await jmapInvoke(session.apiUrl, accessToken, [
    ["Email/set", { accountId, update }, "email-set"],
  ]);

  const setResult = findResponse<JMAPSetResponse<Email>>(setResponse, "Email/set", "email-set");

  const updatedCount = setResult.updated ? Object.keys(setResult.updated).length : 0;
  const failed: string[] = setResult.notUpdated ? Object.keys(setResult.notUpdated) : [];

  return { updated: updatedCount, failed };
}

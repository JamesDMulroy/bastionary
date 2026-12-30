import { readJsonCapped } from "@/lib/request-size-limit";
import { getJmapSessionUrl, getServerSession } from "@/lib/auth/server-session";
import {
  type Email,
  type JMAPGetResponse,
  type JMAPInvocation,
  type JMAPRequest,
  type JMAPResponse,
  type Thread,
  JMAP_CORE_CAPABILITY_URI,
  JMAP_MAIL_CAPABILITY_URI,
} from "@bastionary-mail/core";
import { type NextRequest, NextResponse } from "next/server";

// POST /api/mail/thread
//
// Body: { emailId: string } or { threadId: string }
//
// Resolves the thread for a given email (or directly by threadId) via
// JMAP Thread/get, then fetches summary properties for each email in the
// thread. Closes the API-mandate gap for the thread view action.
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

  const record = body as { emailId?: unknown; threadId?: unknown };

  const emailId =
    typeof record.emailId === "string" && record.emailId.length > 0 ? record.emailId : null;
  const threadId =
    typeof record.threadId === "string" && record.threadId.length > 0 ? record.threadId : null;

  if (!emailId && !threadId) {
    return NextResponse.json({ error: "missing_email_id_or_thread_id" }, { status: 400 });
  }

  try {
    const result = await getThread({
      accessToken: session.accessToken,
      accountIdHint: session.accountId,
      emailId,
      threadId,
    });
    return NextResponse.json(
      { ok: true, threadId: result.threadId, emailIds: result.emailIds, emails: result.emails },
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

// Email properties to return per message in the thread summary
const THREAD_EMAIL_PROPERTIES = [
  "id",
  "threadId",
  "mailboxIds",
  "keywords",
  "from",
  "to",
  "subject",
  "sentAt",
  "receivedAt",
  "preview",
  "hasAttachment",
  "size",
];

async function getThread(options: {
  accessToken: string;
  accountIdHint: string | null;
  emailId: string | null;
  threadId: string | null;
}): Promise<{ threadId: string; emailIds: string[]; emails: Partial<Email>[] }> {
  const { accessToken, accountIdHint, emailId, threadId: suppliedThreadId } = options;

  const session = await fetchJmapSession(accessToken);
  const accountId = accountIdHint ?? session.primaryAccounts[JMAP_MAIL_CAPABILITY_URI];
  if (!accountId) {
    throw new Error("jmap_no_account");
  }

  let resolvedThreadId = suppliedThreadId;

  if (!resolvedThreadId && emailId) {
    // Fetch the email to get its threadId
    const emailGetResponse = await jmapInvoke(session.apiUrl, accessToken, [
      ["Email/get", { accountId, ids: [emailId], properties: ["id", "threadId"] }, "email-get"],
    ]);
    const emailGetResult = findResponse<JMAPGetResponse<Email>>(
      emailGetResponse,
      "Email/get",
      "email-get",
    );
    const email = emailGetResult.list[0];
    if (!email) {
      throw new Error("jmap_email_not_found");
    }
    resolvedThreadId = email.threadId;
  }

  if (!resolvedThreadId) {
    throw new Error("jmap_no_thread_id");
  }

  // Fetch Thread/get + Email/get for all messages in the thread in one request
  const threadResponse = await jmapInvoke(session.apiUrl, accessToken, [
    ["Thread/get", { accountId, ids: [resolvedThreadId] }, "thread-get"],
  ]);

  const threadResult = findResponse<JMAPGetResponse<Thread>>(
    threadResponse,
    "Thread/get",
    "thread-get",
  );

  const thread = threadResult.list[0];
  if (!thread) {
    throw new Error("jmap_thread_not_found");
  }

  const emailIds = thread.emailIds;

  // Fetch summary for each email in thread
  const emailsResponse = await jmapInvoke(session.apiUrl, accessToken, [
    [
      "Email/get",
      { accountId, ids: emailIds, properties: THREAD_EMAIL_PROPERTIES },
      "thread-emails",
    ],
  ]);

  const emailsResult = findResponse<JMAPGetResponse<Email>>(
    emailsResponse,
    "Email/get",
    "thread-emails",
  );

  return {
    threadId: resolvedThreadId,
    emailIds,
    emails: emailsResult.list,
  };
}

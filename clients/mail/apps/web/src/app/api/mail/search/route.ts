import { getJmapSessionUrl, getServerSession } from "@/lib/auth/server-session";
import {
  type EmailQueryCondition,
  type JMAPInvocation,
  type JMAPQueryResponse,
  type JMAPRequest,
  type JMAPResponse,
  JMAP_CORE_CAPABILITY_URI,
  JMAP_MAIL_CAPABILITY_URI,
} from "@bastionary-mail/core";
import { type NextRequest, NextResponse } from "next/server";

// GET /api/mail/search?q=<query>[&mailboxId=<id>][&limit=<n>][&position=<n>]
//
// Searches emails server-side via JMAP Email/query with a `text` filter
// condition. Optional `mailboxId` restricts the search to a single mailbox.
// Returns a list of matching email IDs ordered by receivedAt descending.
// Closes the API-mandate gap for the search action.
export async function GET(request: NextRequest) {
  const session = await getServerSession(request);
  if (!session) {
    return NextResponse.json({ error: "unauthorized" }, { status: 401 });
  }

  const { searchParams } = request.nextUrl;
  const q = searchParams.get("q") ?? "";
  if (q.trim().length === 0) {
    return NextResponse.json({ error: "missing_query" }, { status: 400 });
  }

  const mailboxId = searchParams.get("mailboxId") ?? undefined;
  const limitRaw = Number(searchParams.get("limit") ?? "50");
  const limit = Number.isFinite(limitRaw) && limitRaw > 0 ? Math.min(limitRaw, 200) : 50;
  const positionRaw = Number(searchParams.get("position") ?? "0");
  const position = Number.isFinite(positionRaw) && positionRaw >= 0 ? positionRaw : 0;

  try {
    const result = await searchEmails({
      accessToken: session.accessToken,
      accountIdHint: session.accountId,
      query: q,
      mailboxId,
      limit,
      position,
    });
    return NextResponse.json(
      { ok: true, ids: result.ids, total: result.total, position: result.position },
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

async function searchEmails(options: {
  accessToken: string;
  accountIdHint: string | null;
  query: string;
  mailboxId?: string;
  limit: number;
  position: number;
}): Promise<{ ids: string[]; total: number; position: number }> {
  const { accessToken, accountIdHint, query, mailboxId, limit, position } = options;

  const session = await fetchJmapSession(accessToken);
  const accountId = accountIdHint ?? session.primaryAccounts[JMAP_MAIL_CAPABILITY_URI];
  if (!accountId) {
    throw new Error("jmap_no_account");
  }

  const filter: EmailQueryCondition = {
    text: query,
    ...(mailboxId && { inMailbox: mailboxId }),
  };

  const queryResponse = await jmapInvoke(session.apiUrl, accessToken, [
    [
      "Email/query",
      {
        accountId,
        filter,
        sort: [{ property: "receivedAt", isAscending: false }],
        position,
        limit,
        calculateTotal: true,
      },
      "email-search",
    ],
  ]);

  const result = findResponse<JMAPQueryResponse>(queryResponse, "Email/query", "email-search");

  return {
    ids: result.ids,
    total: result.total ?? result.ids.length,
    position: result.position,
  };
}

import { readJsonCapped } from "@/lib/request-size-limit";
import { getJmapSessionUrl, getServerSession } from "@/lib/auth/server-session";
import { parseEmailIdsFromBody } from "@/lib/jmap/server-mailbox-move";
import { isReservedLabel, isSafeKeyword, labelToKeyword } from "@/lib/mail/labels";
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

// POST /api/mail/labels
//
// Body: { emailId | emailIds: string[], add?: string[], remove?: string[] }
//
// Patches the JMAP `keywords` map for each email — adds `$<name>`
// keyword form via `labelToKeyword()` for every label in `add`, and
// nulls out the same form for every label in `remove`. Closes the
// API-mandate gap for label add/remove.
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

  const record = body as { add?: unknown; remove?: unknown };
  const add = parseLabelArray(record.add);
  const remove = parseLabelArray(record.remove);

  if (add.length === 0 && remove.length === 0) {
    return NextResponse.json({ error: "no_label_changes" }, { status: 400 });
  }
  if (add.length + remove.length > MAX_LABEL_CHANGES) {
    return NextResponse.json({ error: "too_many_labels" }, { status: 400 });
  }
  if (
    ![...add, ...remove].every(
      (label) => isSafeKeyword(labelToKeyword(label)) && !isReservedLabel(label),
    )
  ) {
    return NextResponse.json({ error: "invalid_label" }, { status: 400 });
  }

  try {
    const result = await applyLabels({
      accessToken: session.accessToken,
      accountIdHint: session.accountId,
      emailIds,
      add,
      remove,
    });
    return NextResponse.json(
      { ok: true, updated: result.updated, added: add, removed: remove },
      { headers: { "Cache-Control": "no-store, max-age=0" } },
    );
  } catch {
    return NextResponse.json({ error: "jmap_error" }, { status: 502 });
  }
}

const MAX_LABEL_CHANGES = 50;

function parseLabelArray(value: unknown): string[] {
  if (!Array.isArray(value)) return [];
  return value.filter((entry): entry is string => typeof entry === "string" && entry.length > 0);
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

async function applyLabels(options: {
  accessToken: string;
  accountIdHint: string | null;
  emailIds: string[];
  add: string[];
  remove: string[];
}): Promise<{ updated: number }> {
  const { accessToken, accountIdHint, emailIds, add, remove } = options;
  const session = await fetchJmapSession(accessToken);
  const accountId = accountIdHint ?? session.primaryAccounts[JMAP_MAIL_CAPABILITY_URI];
  if (!accountId) {
    throw new Error("jmap_no_account");
  }

  const addKeywords = add.map(labelToKeyword);
  const removeKeywords = remove.map(labelToKeyword);

  const update: Record<string, Record<string, unknown>> = {};
  for (const emailId of emailIds) {
    const patch: Record<string, unknown> = {};
    for (const kw of addKeywords) patch[`keywords/${kw}`] = true;
    for (const kw of removeKeywords) patch[`keywords/${kw}`] = null;
    update[emailId] = patch;
  }

  const setResponse = await jmapInvoke(session.apiUrl, accessToken, [
    ["Email/set", { accountId, update }, "email-set"],
  ]);
  const setResult = findResponse<JMAPSetResponse<Email>>(setResponse, "Email/set", "email-set");
  const updatedCount = setResult.updated ? Object.keys(setResult.updated).length : 0;
  return { updated: updatedCount };
}

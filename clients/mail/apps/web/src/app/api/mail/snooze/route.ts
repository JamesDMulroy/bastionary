import { readJsonCapped } from "@/lib/request-size-limit";
import { getJmapSessionUrl, getServerSession } from "@/lib/auth/server-session";
import { parseEmailIdsFromBody } from "@/lib/jmap/server-mailbox-move";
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
} from "@bastionary-mail/core";
import { type NextRequest, NextResponse } from "next/server";

// POST /api/mail/snooze
//
// Body: { emailId | emailIds: string[], untilIso: string }
//
// Removes each email from the inbox mailbox, applies the `$snoozed`
// keyword that `lib/mail/labels.ts::isSnoozed()` looks for, and tags
// the message with `$snooze-until-<iso>` so a downstream wake daemon
// can discover the wake time without external state. Closes the
// API-mandate gap for the snooze action.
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

  const untilIso = (body as { untilIso?: unknown })?.untilIso;
  if (typeof untilIso !== "string" || untilIso.length === 0) {
    return NextResponse.json({ error: "missing_until_iso" }, { status: 400 });
  }
  const untilTs = Date.parse(untilIso);
  if (Number.isNaN(untilTs)) {
    return NextResponse.json({ error: "invalid_until_iso" }, { status: 400 });
  }
  if (untilTs <= Date.now()) {
    return NextResponse.json({ error: "until_iso_not_future" }, { status: 400 });
  }

  // The keyword is built from our own ISO string, never the caller's text, so
  // only [0-9TZ-] reach the JMAP patch path.
  const wakeIso = new Date(untilTs).toISOString();

  try {
    const result = await snoozeEmails({
      accessToken: session.accessToken,
      accountIdHint: session.accountId,
      emailIds,
      untilIso: wakeIso,
    });
    return NextResponse.json(
      { ok: true, updated: result.updated, untilIso: wakeIso },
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

function untilKeyword(untilIso: string): string {
  // JMAP keywords must be ASCII printable; strip colons/dots so the
  // resulting `$snooze-until-2026-05-04T12-30-00Z` round-trips cleanly.
  return `$snooze-until-${untilIso.replace(/[:.]/g, "-")}`;
}

async function snoozeEmails(options: {
  accessToken: string;
  accountIdHint: string | null;
  emailIds: string[];
  untilIso: string;
}): Promise<{ updated: number }> {
  const { accessToken, accountIdHint, emailIds, untilIso } = options;
  const session = await fetchJmapSession(accessToken);
  const accountId = accountIdHint ?? session.primaryAccounts[JMAP_MAIL_CAPABILITY_URI];
  if (!accountId) {
    throw new Error("jmap_no_account");
  }

  const lookup = await jmapInvoke(session.apiUrl, accessToken, [
    ["Mailbox/get", { accountId, ids: null, properties: ["id", "role"] }, "mailboxes"],
    ["Email/get", { accountId, ids: emailIds, properties: ["id", "mailboxIds"] }, "emails"],
  ]);

  const mailboxes = findResponse<JMAPGetResponse<Mailbox>>(lookup, "Mailbox/get", "mailboxes");
  const emails = findResponse<JMAPGetResponse<Email>>(lookup, "Email/get", "emails");

  const inboxId = mailboxes.list.find((m) => m.role === "inbox")?.id;
  const snoozeKw = untilKeyword(untilIso);

  const update: Record<string, Record<string, unknown>> = {};
  for (const emailId of emailIds) {
    const email = emails.list.find((entry) => entry.id === emailId);
    if (!email) continue;
    const patch: Record<string, unknown> = {
      "keywords/$snoozed": true,
      [`keywords/${snoozeKw}`]: true,
    };
    if (inboxId && email.mailboxIds[inboxId]) {
      patch[`mailboxIds/${inboxId}`] = null;
    }
    update[emailId] = patch;
  }

  if (Object.keys(update).length === 0) {
    return { updated: 0 };
  }

  const setResponse = await jmapInvoke(session.apiUrl, accessToken, [
    ["Email/set", { accountId, update }, "email-set"],
  ]);
  const setResult = findResponse<JMAPSetResponse<Email>>(setResponse, "Email/set", "email-set");
  const updatedCount = setResult.updated ? Object.keys(setResult.updated).length : 0;
  return { updated: updatedCount };
}

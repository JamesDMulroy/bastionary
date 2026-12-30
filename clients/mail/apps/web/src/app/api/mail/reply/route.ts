import { readJsonCapped } from "@/lib/request-size-limit";
import { getJmapSessionUrl, getServerSession } from "@/lib/auth/server-session";
import {
  type Email,
  type EmailAddress,
  type EmailBodyPart,
  type EmailBodyValue,
  type JMAPGetResponse,
  type JMAPInvocation,
  type JMAPRequest,
  type JMAPResponse,
  type JMAPSetResponse,
  JMAP_CORE_CAPABILITY_URI,
  JMAP_MAIL_CAPABILITY_URI,
} from "@bastionarymail/core";
import { type NextRequest, NextResponse } from "next/server";

// POST /api/mail/reply
//
// Body: {
//   emailId: string,          // ID of the email being replied to
//   mailboxIds: Record<string, true>,   // target mailbox (usually Drafts)
//   identityId?: string,      // optional — for header completeness
//   to?: EmailAddress[],      // recipients (defaults to original sender)
//   cc?: EmailAddress[],      // optional CC
//   subject?: string,         // defaults to "Re: <original subject>"
//   textBody?: string,        // reply body plain text
//   htmlBody?: string,        // reply body HTML
//   replyAll?: boolean,       // if true, include original To/Cc
// }
//
// Fetches the original email to read its Message-ID and subject, then
// creates a draft reply via JMAP Email/set with inReplyTo and references
// headers set. Closes the API-mandate gap for the reply action.
export async function POST(request: NextRequest) {
  const session = await getServerSession(request);
  if (!session) {
    return NextResponse.json({ error: "unauthorized" }, { status: 401 });
  }

  let body: unknown;
  try {
    body = await readJsonCapped(request, 10 * 1024 * 1024);
  } catch {
    return NextResponse.json({ error: "invalid_json" }, { status: 400 });
  }

  const record = body as {
    emailId?: unknown;
    mailboxIds?: unknown;
    to?: unknown;
    cc?: unknown;
    subject?: unknown;
    textBody?: unknown;
    htmlBody?: unknown;
    replyAll?: unknown;
  };

  if (typeof record.emailId !== "string" || record.emailId.length === 0) {
    return NextResponse.json({ error: "missing_email_id" }, { status: 400 });
  }
  if (!record.mailboxIds || typeof record.mailboxIds !== "object") {
    return NextResponse.json({ error: "missing_mailbox_ids" }, { status: 400 });
  }

  try {
    const result = await createReply({
      accessToken: session.accessToken,
      accountIdHint: session.accountId,
      emailId: record.emailId,
      mailboxIds: record.mailboxIds as Record<string, true>,
      to: parseAddresses(record.to),
      cc: parseAddresses(record.cc),
      subject: typeof record.subject === "string" ? record.subject : undefined,
      textBody: typeof record.textBody === "string" ? record.textBody : undefined,
      htmlBody: typeof record.htmlBody === "string" ? record.htmlBody : undefined,
      replyAll: record.replyAll === true,
    });
    return NextResponse.json(
      { ok: true, emailId: result.emailId, newState: result.newState },
      { headers: { "Cache-Control": "no-store, max-age=0" } },
    );
  } catch {
    return NextResponse.json({ error: "jmap_error" }, { status: 502 });
  }
}

function parseAddresses(value: unknown): EmailAddress[] | undefined {
  if (!Array.isArray(value)) return undefined;
  return value.filter(
    (entry): entry is EmailAddress =>
      entry !== null &&
      typeof entry === "object" &&
      typeof (entry as EmailAddress).email === "string",
  );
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

async function createReply(options: {
  accessToken: string;
  accountIdHint: string | null;
  emailId: string;
  mailboxIds: Record<string, true>;
  to?: EmailAddress[];
  cc?: EmailAddress[];
  subject?: string;
  textBody?: string;
  htmlBody?: string;
  replyAll: boolean;
}): Promise<{ emailId: string; newState: string }> {
  const {
    accessToken,
    accountIdHint,
    emailId,
    mailboxIds,
    to,
    cc,
    subject,
    textBody,
    htmlBody,
    replyAll,
  } = options;

  const session = await fetchJmapSession(accessToken);
  const accountId = accountIdHint ?? session.primaryAccounts[JMAP_MAIL_CAPABILITY_URI];
  if (!accountId) {
    throw new Error("jmap_no_account");
  }

  // Fetch original email to get Message-ID, subject, from, to, cc
  const getResponse = await jmapInvoke(session.apiUrl, accessToken, [
    [
      "Email/get",
      {
        accountId,
        ids: [emailId],
        properties: ["id", "messageId", "references", "subject", "from", "to", "cc"],
      },
      "email-get",
    ],
  ]);

  const getResult = findResponse<JMAPGetResponse<Email>>(getResponse, "Email/get", "email-get");
  const original = getResult.list[0];
  if (!original) {
    throw new Error("jmap_email_not_found");
  }

  // Compute inReplyTo and references per RFC 5322
  const inReplyTo = original.messageId ?? [];
  const references = [
    ...(original.references ?? []),
    ...(original.messageId ?? []),
  ];

  // Default recipients: reply to sender(s)
  const replyTo = to ?? original.from ?? [];
  const replyCc: EmailAddress[] | undefined = replyAll
    ? [
        ...(cc ?? []),
        ...(original.to ?? []),
        ...(original.cc ?? []),
      ]
    : cc;

  // Default subject: "Re: <original subject>"
  const replySubject =
    subject ??
    (original.subject
      ? original.subject.startsWith("Re:")
        ? original.subject
        : `Re: ${original.subject}`
      : "Re:");

  const bodyValues: Record<string, EmailBodyValue> = {};
  const textBodyParts: EmailBodyPart[] = [];
  const htmlBodyParts: EmailBodyPart[] = [];

  if (textBody !== undefined) {
    bodyValues.text1 = { value: textBody };
    textBodyParts.push({
      partId: "text1",
      blobId: null,
      size: 0,
      headers: null,
      name: null,
      type: "text/plain",
      charset: "utf-8",
      disposition: null,
      cid: null,
      language: null,
      location: null,
      subParts: null,
    });
  }

  if (htmlBody !== undefined) {
    bodyValues.html1 = { value: htmlBody };
    htmlBodyParts.push({
      partId: "html1",
      blobId: null,
      size: 0,
      headers: null,
      name: null,
      type: "text/html",
      charset: "utf-8",
      disposition: null,
      cid: null,
      language: null,
      location: null,
      subParts: null,
    });
  }

  const create = {
    mailboxIds,
    keywords: { $draft: true },
    subject: replySubject,
    to: replyTo,
    ...(replyCc && replyCc.length > 0 && { cc: replyCc }),
    ...(inReplyTo.length > 0 && { inReplyTo }),
    ...(references.length > 0 && { references }),
    ...(textBodyParts.length > 0 && { textBody: textBodyParts }),
    ...(htmlBodyParts.length > 0 && { htmlBody: htmlBodyParts }),
    ...(Object.keys(bodyValues).length > 0 && { bodyValues }),
  };

  const setResponse = await jmapInvoke(session.apiUrl, accessToken, [
    ["Email/set", { accountId, create: { reply1: create } }, "email-set"],
  ]);

  const setResult = findResponse<JMAPSetResponse<Email>>(setResponse, "Email/set", "email-set");

  if (setResult.notCreated?.reply1) {
    throw new Error(`jmap_create_failed_${setResult.notCreated.reply1.type}`);
  }

  const created = setResult.created?.reply1;
  if (!created?.id) {
    throw new Error("jmap_no_created_id");
  }

  return { emailId: created.id, newState: setResult.newState };
}

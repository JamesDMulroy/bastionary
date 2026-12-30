import { readJsonCapped } from "@/lib/request-size-limit";
import { getJmapSessionUrl, getServerSession } from "@/lib/auth/server-session";
import {
  type Email,
  type EmailAddress,
  type EmailAttachmentCreate,
  type EmailBodyPartCreate,
  bodyPartForCreate,
  type EmailBodyValue,
  type EmailSetCreate,
  type JMAPInvocation,
  type JMAPRequest,
  type JMAPResponse,
  type JMAPSetResponse,
  JMAP_CORE_CAPABILITY_URI,
  JMAP_MAIL_CAPABILITY_URI,
} from "@bastionary-mail/core";
import { type NextRequest, NextResponse } from "next/server";

// POST /api/mail/compose
//
// Body: {
//   mailboxIds: Record<string, true>,   // at least { "<drafts-id>": true }
//   from?: EmailAddress[],
//   to?: EmailAddress[],
//   cc?: EmailAddress[],
//   bcc?: EmailAddress[],
//   replyTo?: EmailAddress[],
//   subject?: string,
//   textBody?: string,
//   htmlBody?: string,
// }
//
// Creates a draft email via JMAP Email/set with `create`. Returns the
// new email id and the server-assigned state. Closes the API-mandate
// gap for the compose/draft action.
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
    mailboxIds?: unknown;
    from?: unknown;
    to?: unknown;
    cc?: unknown;
    bcc?: unknown;
    replyTo?: unknown;
    subject?: unknown;
    textBody?: unknown;
    htmlBody?: unknown;
    attachments?: unknown;
  };

  if (!record.mailboxIds || typeof record.mailboxIds !== "object") {
    return NextResponse.json({ error: "missing_mailbox_ids" }, { status: 400 });
  }

  try {
    const result = await composeDraft({
      accessToken: session.accessToken,
      accountIdHint: session.accountId,
      mailboxIds: record.mailboxIds as Record<string, true>,
      from: parseAddresses(record.from),
      to: parseAddresses(record.to),
      cc: parseAddresses(record.cc),
      bcc: parseAddresses(record.bcc),
      replyTo: parseAddresses(record.replyTo),
      subject: typeof record.subject === "string" ? record.subject : undefined,
      textBody: typeof record.textBody === "string" ? record.textBody : undefined,
      htmlBody: typeof record.htmlBody === "string" ? record.htmlBody : undefined,
      attachments: parseAttachments(record.attachments),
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

// Uploaded blobs (from /api/jmap/upload). The mail server checks each blobId belongs to the account.
function parseAttachments(value: unknown): EmailAttachmentCreate[] | undefined {
  if (!Array.isArray(value)) return undefined;
  return value
    .filter(
      (entry): entry is { blobId: string; name?: unknown; type?: unknown } =>
        entry !== null && typeof entry === "object" && typeof (entry as { blobId?: unknown }).blobId === "string",
    )
    .slice(0, 100)
    .map((entry) => ({
      blobId: entry.blobId,
      name: typeof entry.name === "string" ? entry.name : null,
      type: typeof entry.type === "string" ? entry.type : "application/octet-stream",
      disposition: "attachment" as const,
    }));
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

async function composeDraft(options: {
  accessToken: string;
  accountIdHint: string | null;
  mailboxIds: Record<string, true>;
  from?: EmailAddress[];
  to?: EmailAddress[];
  cc?: EmailAddress[];
  bcc?: EmailAddress[];
  replyTo?: EmailAddress[];
  subject?: string;
  textBody?: string;
  htmlBody?: string;
  attachments?: EmailAttachmentCreate[];
}): Promise<{ emailId: string; newState: string }> {
  const {
    accessToken,
    accountIdHint,
    mailboxIds,
    from,
    to,
    cc,
    bcc,
    replyTo,
    subject,
    textBody,
    htmlBody,
    attachments,
  } = options;

  const session = await fetchJmapSession(accessToken);
  const accountId = accountIdHint ?? session.primaryAccounts[JMAP_MAIL_CAPABILITY_URI];
  if (!accountId) {
    throw new Error("jmap_no_account");
  }

  const bodyValues: Record<string, EmailBodyValue> = {};
  const textBodyParts: EmailBodyPartCreate[] = [];
  const htmlBodyParts: EmailBodyPartCreate[] = [];

  if (textBody !== undefined) {
    bodyValues.text1 = { value: textBody };
    textBodyParts.push(bodyPartForCreate("text1", "text/plain"));
  }

  if (htmlBody !== undefined) {
    bodyValues.html1 = { value: htmlBody };
    htmlBodyParts.push(bodyPartForCreate("html1", "text/html"));
  }

  const create: EmailSetCreate = {
    mailboxIds,
    keywords: { $draft: true },
    ...(from && { from }),
    ...(to && { to }),
    ...(cc && { cc }),
    ...(bcc && { bcc }),
    ...(replyTo && { replyTo }),
    ...(subject !== undefined && { subject }),
    ...(textBodyParts.length > 0 && { textBody: textBodyParts }),
    ...(htmlBodyParts.length > 0 && { htmlBody: htmlBodyParts }),
    ...(Object.keys(bodyValues).length > 0 && { bodyValues }),
    ...(attachments && attachments.length > 0 && { attachments }),
  };

  const setResponse = await jmapInvoke(session.apiUrl, accessToken, [
    ["Email/set", { accountId, create: { draft1: create } }, "email-set"],
  ]);

  const setResult = findResponse<JMAPSetResponse<Email>>(setResponse, "Email/set", "email-set");

  if (setResult.notCreated?.draft1) {
    throw new Error(`jmap_create_failed_${setResult.notCreated.draft1.type}`);
  }

  const created = setResult.created?.draft1;
  if (!created?.id) {
    throw new Error("jmap_no_created_id");
  }

  return { emailId: created.id, newState: setResult.newState };
}

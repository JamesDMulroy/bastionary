import { readJsonCapped } from "@/lib/request-size-limit";
import { getJmapSessionUrl, getServerSession } from "@/lib/auth/server-session";
import {
  type EmailSubmission,
  type EmailSubmissionEnvelope,
  type EmailSubmissionSetCreate,
  type JMAPInvocation,
  type JMAPRequest,
  type JMAPResponse,
  type JMAPSetResponse,
  JMAP_CORE_CAPABILITY_URI,
  JMAP_MAIL_CAPABILITY_URI,
  JMAP_SUBMISSION_CAPABILITY_URI,
} from "@bastionary-mail/core";
import { type NextRequest, NextResponse } from "next/server";

// POST /api/mail/send
//
// Body: {
//   emailId: string,        // ID of a draft created via /api/mail/compose
//   identityId: string,     // JMAP Identity id for the sender
//   envelope?: EmailSubmissionEnvelope,
// }
//
// Submits the email via JMAP EmailSubmission/set. Returns the submission
// id and delivery status. Closes the API-mandate gap for the send action.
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
    identityId?: unknown;
    envelope?: unknown;
  };

  if (typeof record.emailId !== "string" || record.emailId.length === 0) {
    return NextResponse.json({ error: "missing_email_id" }, { status: 400 });
  }
  if (typeof record.identityId !== "string" || record.identityId.length === 0) {
    return NextResponse.json({ error: "missing_identity_id" }, { status: 400 });
  }

  const envelope =
    record.envelope && typeof record.envelope === "object"
      ? (record.envelope as EmailSubmissionEnvelope)
      : undefined;

  try {
    const result = await sendEmail({
      accessToken: session.accessToken,
      accountIdHint: session.accountId,
      emailId: record.emailId,
      identityId: record.identityId,
      envelope,
    });
    return NextResponse.json(
      { ok: true, submissionId: result.submissionId, newState: result.newState },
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
    using: [JMAP_CORE_CAPABILITY_URI, JMAP_MAIL_CAPABILITY_URI, JMAP_SUBMISSION_CAPABILITY_URI],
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

async function sendEmail(options: {
  accessToken: string;
  accountIdHint: string | null;
  emailId: string;
  identityId: string;
  envelope?: EmailSubmissionEnvelope;
}): Promise<{ submissionId: string; newState: string }> {
  const { accessToken, accountIdHint, emailId, identityId, envelope } = options;

  const session = await fetchJmapSession(accessToken);
  const accountId = accountIdHint ?? session.primaryAccounts[JMAP_MAIL_CAPABILITY_URI];
  if (!accountId) {
    throw new Error("jmap_no_account");
  }

  const create: EmailSubmissionSetCreate = {
    identityId,
    emailId,
    ...(envelope !== undefined && { envelope }),
  };

  const setResponse = await jmapInvoke(session.apiUrl, accessToken, [
    [
      "EmailSubmission/set",
      {
        accountId,
        create: { send1: create },
        // Mark the draft as sent and remove $draft keyword atomically
        onSuccessUpdateEmail: {
          "#send1": {
            "keywords/$draft": null,
            "keywords/$sent": true,
          },
        },
      },
      "submission-set",
    ],
  ]);

  const setResult = findResponse<JMAPSetResponse<EmailSubmission>>(
    setResponse,
    "EmailSubmission/set",
    "submission-set",
  );

  if (setResult.notCreated?.send1) {
    throw new Error(`jmap_send_failed_${setResult.notCreated.send1.type}`);
  }

  const created = setResult.created?.send1;
  if (!created?.id) {
    throw new Error("jmap_no_submission_id");
  }

  return { submissionId: created.id, newState: setResult.newState };
}

import { readJsonCapped } from "@/lib/request-size-limit";
import { getServerSession } from "@/lib/auth/server-session";
import { moveEmailsToRole, parseEmailIdsFromBody } from "@/lib/jmap/server-mailbox-move";
import { type NextRequest, NextResponse } from "next/server";

// POST /api/mail/archive
//
// Body: { emailId: string } or { emailIds: string[] }
// Moves each email out of the inbox/trash/junk mailboxes and into the
// account's archive mailbox via a single JMAP Email/set call. Closes
// the API-mandate gap for the archive action — previously only the
// browser client invoked `archiveEmail` directly.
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

  try {
    const result = await moveEmailsToRole({
      accessToken: session.accessToken,
      accountIdHint: session.accountId,
      emailIds,
      targetRole: "archive",
    });
    return NextResponse.json(
      { ok: true, updated: result.updated, failed: result.failed },
      { headers: { "Cache-Control": "no-store, max-age=0" } },
    );
  } catch {
    return NextResponse.json({ error: "jmap_error" }, { status: 502 });
  }
}

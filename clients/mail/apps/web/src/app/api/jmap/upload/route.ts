import { getJmapSessionUrl, requireServerSession } from "@/lib/auth/server-session";
import { checkApiVersion } from "@/lib/api-version";
import { BodyTooLargeError, readBytesCapped } from "@/lib/request-size-limit";
import { enforceJmapMethodLimit, formatJmapRateLimitError } from "@/lib/jmap-rate-limit";
import { sanitizeContentType } from "@/lib/jmap-download";
import { DEFAULT_MAX_ATTACHMENT_BYTES } from "@/lib/mail/attachments";
import { type NextRequest, NextResponse } from "next/server";

const VERSION_HEADERS = { "X-API-Version": "1.0.0" } as const;

/**
 * Upload one attachment to the mail server (RFC 8620 section 6.1).
 * The browser sends the raw file bytes; the reply is the server's {blobId, type, size}.
 */
export async function POST(request: NextRequest) {
  const versionCheck = checkApiVersion(request);
  if (!versionCheck.valid) {
    return NextResponse.json(
      { error: "api_version_required", message: versionCheck.error },
      { status: 400, headers: VERSION_HEADERS },
    );
  }

  let session: Awaited<ReturnType<typeof requireServerSession>>;
  try {
    session = await requireServerSession({ request });
  } catch {
    return NextResponse.json({ error: "Unauthorized." }, { status: 401 });
  }

  const limitCheck = enforceJmapMethodLimit("Blob/upload", session.accountId ?? session.user.subject);
  if (limitCheck.limited) {
    const retry = limitCheck.retryAfter ?? 60;
    return NextResponse.json(
      { error: formatJmapRateLimitError("Blob/upload", retry) },
      { status: 429, headers: { "Retry-After": String(retry) } },
    );
  }

  const accountId = request.nextUrl.searchParams.get("accountId") ?? session.accountId;
  if (!accountId) {
    return NextResponse.json({ error: "Missing account id for upload." }, { status: 400 });
  }

  let bytes: Uint8Array<ArrayBuffer>;
  try {
    bytes = await readBytesCapped(request, DEFAULT_MAX_ATTACHMENT_BYTES);
  } catch (error) {
    if (error instanceof BodyTooLargeError) {
      return NextResponse.json({ error: "Attachment too large." }, { status: 413 });
    }
    return NextResponse.json({ error: "Could not read the upload." }, { status: 400 });
  }

  const sessionResponse = await fetch(getJmapSessionUrl(), {
    headers: { Accept: "application/json", Authorization: `Bearer ${session.accessToken}` },
    cache: "no-store",
  });
  if (!sessionResponse.ok) {
    return NextResponse.json({ error: "Unable to resolve JMAP session." }, { status: sessionResponse.status });
  }
  const jmapSession = (await sessionResponse.json()) as { uploadUrl?: string };
  if (!jmapSession.uploadUrl) {
    return NextResponse.json({ error: "This mail server does not accept uploads." }, { status: 501 });
  }
  const uploadUrl = jmapSession.uploadUrl.replace("{accountId}", encodeURIComponent(accountId));

  const upstream = await fetch(uploadUrl, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${session.accessToken}`,
      "Content-Type": sanitizeContentType(request.headers.get("content-type")),
    },
    body: bytes,
    cache: "no-store",
  });
  const text = await upstream.text();
  if (!upstream.ok) {
    return NextResponse.json({ error: "Upload failed." }, { status: upstream.status });
  }
  try {
    const parsed = JSON.parse(text) as { blobId?: unknown; type?: unknown; size?: unknown };
    if (typeof parsed.blobId !== "string") throw new Error("no blobId");
    return NextResponse.json(
      {
        accountId,
        blobId: parsed.blobId,
        type: typeof parsed.type === "string" ? parsed.type : "application/octet-stream",
        size: typeof parsed.size === "number" ? parsed.size : bytes.byteLength,
      },
      { status: 201, headers: VERSION_HEADERS },
    );
  } catch {
    return NextResponse.json({ error: "The mail server sent an unreadable reply." }, { status: 502 });
  }
}

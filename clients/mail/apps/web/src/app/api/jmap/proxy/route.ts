import { getJmapSessionUrl, requireServerSession } from "@/lib/auth/server-session";
import { checkApiVersion } from "@/lib/api-version";
import { BodyTooLargeError, enforceRequestSize, readBodyCapped } from "@/lib/request-size-limit";
import {
  enforceJmapMethodLimit,
  formatJmapRateLimitError,
  extractJmapMethods,
  MAX_JMAP_CALLS_PER_REQUEST,
} from "@/lib/jmap-rate-limit";
import {
  JMAP_CORE_CAPABILITY_URI,
  JMAP_MAIL_CAPABILITY_URI,
  JMAP_SUBMISSION_CAPABILITY_URI,
} from "@bastionary-mail/core";
import { sanitizeContentType } from "@/lib/jmap-download";
import { type NextRequest, NextResponse } from "next/server";

// Largest attachment the proxy will pass through (the mail server sets its own limit too).
const MAX_DOWNLOAD_BYTES = 100 * 1024 * 1024;

async function fetchJmapSession(accessToken: string): Promise<Response> {
  return fetch(getJmapSessionUrl(), {
    headers: {
      Accept: "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    cache: "no-store",
  });
}


function sanitizeFilename(raw: string | null): string {
  return (raw ?? "attachment").replace(/[\r\n\t"\\]/g, "_").slice(0, 255) || "attachment";
}

// Header values must be ASCII: keep a safe fallback and the real name in filename*.
function contentDisposition(name: string): string {
  const ascii = name.replace(/[^\x20-\x7e]/g, "_");
  return `attachment; filename="${ascii}"; filename*=UTF-8''${encodeURIComponent(name)}`;
}

// Content-Length can be absent or wrong, so count the bytes as they stream.
function capStream(body: ReadableStream<Uint8Array>, max: number): ReadableStream<Uint8Array> {
  let seen = 0;
  return body.pipeThrough(
    new TransformStream<Uint8Array, Uint8Array>({
      transform(chunk, controller) {
        seen += chunk.byteLength;
        if (seen > max) {
          controller.error(new Error("Attachment too large."));
          return;
        }
        controller.enqueue(chunk);
      },
    }),
  );
}

export async function GET(request: NextRequest) {
  try {
    // Check API version header
    // Attachment downloads are plain links, which cannot send headers.
    const versionCheck = request.nextUrl.searchParams.has("download")
      ? { valid: true }
      : checkApiVersion(request);
    if (!versionCheck.valid) {
      return NextResponse.json(
        {
          error: "api_version_required",
          message: versionCheck.error,
        },
        {
          status: 400,
          headers: { "X-API-Version": "1.0.0" },
        }
      );
    }

    const session = await requireServerSession({ request });
    const downloadBlobId = request.nextUrl.searchParams.get("download");

    if (downloadBlobId) {
      // Rate-limit Blob/download
      const limitCheck = enforceJmapMethodLimit("Blob/download", session.accountId ?? session.user.subject);
      if (limitCheck.limited) {
        return NextResponse.json(
          { error: formatJmapRateLimitError("Blob/download", limitCheck.retryAfter ?? 60) },
          {
            status: 429,
            headers: {
              "Retry-After": String(limitCheck.retryAfter ?? 60),
            },
          },
        );
      }

      const accountId = request.nextUrl.searchParams.get("accountId") ?? session.accountId;
      const contentType = sanitizeContentType(request.nextUrl.searchParams.get("type"));
      const name = sanitizeFilename(request.nextUrl.searchParams.get("name"));

      if (!accountId) {
        return NextResponse.json(
          { error: "Missing account id for attachment download." },
          { status: 400 },
        );
      }

      const sessionResponse = await fetchJmapSession(session.accessToken);
      if (!sessionResponse.ok) {
        return NextResponse.json(
          { error: "Unable to resolve JMAP session." },
          { status: sessionResponse.status },
        );
      }

      const jmapSession = (await sessionResponse.json()) as { downloadUrl: string };
      const downloadUrl = jmapSession.downloadUrl
        .replace("{accountId}", encodeURIComponent(accountId))
        .replace("{blobId}", encodeURIComponent(downloadBlobId))
        .replace("{name}", encodeURIComponent(name));

      const upstream = await fetch(downloadUrl, {
        headers: {
          Authorization: `Bearer ${session.accessToken}`,
          Accept: contentType,
        },
        cache: "no-store",
      });

      const length = Number(upstream.headers.get("content-length") ?? 0);
      if (length > MAX_DOWNLOAD_BYTES) {
        await upstream.body?.cancel();
        return NextResponse.json({ error: "Attachment too large." }, { status: 413 });
      }

      return new NextResponse(upstream.body ? capStream(upstream.body, MAX_DOWNLOAD_BYTES) : null, {
        status: upstream.status,
        headers: {
          "Content-Type": sanitizeContentType(upstream.headers.get("content-type") ?? contentType),
          "Content-Disposition": contentDisposition(name),
          "X-Content-Type-Options": "nosniff",
          // Even if a browser ignores the attachment disposition, nothing in the file may run.
          "Content-Security-Policy": "sandbox; default-src 'none'",
          "Cache-Control": "private, no-store",
        },
      });
    }

    const response = await fetchJmapSession(session.accessToken);
    if (!response.ok) {
      return NextResponse.json(
        { error: "Unable to load JMAP session." },
        { status: response.status },
      );
    }

    const jmapSession = (await response.json()) as {
      username: string;
      apiUrl: string;
      downloadUrl: string;
      uploadUrl: string;
      eventSourceUrl: string;
      state: string;
      capabilities: Record<string, unknown>;
      accounts: Record<string, unknown>;
      primaryAccounts: Record<string, string>;
      sessionUrl?: string;
    };

    return NextResponse.json({
      ...jmapSession,
      sessionUrl: jmapSession.sessionUrl ?? getJmapSessionUrl(),
      capabilities: {
        [JMAP_CORE_CAPABILITY_URI]: {},
        [JMAP_MAIL_CAPABILITY_URI]: {},
        [JMAP_SUBMISSION_CAPABILITY_URI]: {},
        ...jmapSession.capabilities,
      },
    });
  } catch {
    return NextResponse.json({ error: "Unauthorized." }, { status: 401 });
  }
}

export async function POST(request: NextRequest) {
  try {
    // Check API version header
    const versionCheck = checkApiVersion(request);
    if (!versionCheck.valid) {
      return NextResponse.json(
        {
          error: "api_version_required",
          message: versionCheck.error,
        },
        {
          status: 400,
          headers: { "X-API-Version": "1.0.0" },
        }
      );
    }

    // Enforce request size limit (10 MB for JMAP Email/set payloads)
    const sizeError = enforceRequestSize(request, 10 * 1024 * 1024);
    if (sizeError) {
      return sizeError;
    }

    const session = await requireServerSession({ request });
    let body: string;
    try {
      body = await readBodyCapped(request, 10 * 1024 * 1024);
    } catch (err) {
      if (err instanceof BodyTooLargeError) {
        return NextResponse.json({ error: "payload_too_large" }, { status: 413 });
      }
      throw err;
    }

    // A JMAP request is {"using": [...], "methodCalls": [["name", {args}, "callId"], ...]}.
    // Every call is counted against its limit, so a request we cannot read is refused here.
    const jmapMethods = extractJmapMethods(body);
    if (jmapMethods === null) {
      return NextResponse.json({ error: "invalid_jmap_request" }, { status: 400 });
    }
    if (jmapMethods.length > MAX_JMAP_CALLS_PER_REQUEST) {
      return NextResponse.json({ error: "too_many_method_calls" }, { status: 400 });
    }

    // Check rate limits for each method
    for (const method of jmapMethods) {
      const limitCheck = enforceJmapMethodLimit(method, session.accountId ?? session.user.subject);
      if (limitCheck.limited) {
        return NextResponse.json(
          { error: formatJmapRateLimitError(method, limitCheck.retryAfter ?? 60) },
          {
            status: 429,
            headers: {
              "Retry-After": String(limitCheck.retryAfter ?? 60),
            },
          },
        );
      }
    }

    const sessionResponse = await fetchJmapSession(session.accessToken);

    if (!sessionResponse.ok) {
      return NextResponse.json(
        { error: "Unable to load JMAP session." },
        { status: sessionResponse.status },
      );
    }

    const jmapSession = (await sessionResponse.json()) as { apiUrl: string };
    const upstream = await fetch(jmapSession.apiUrl, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${session.accessToken}`,
        Accept: "application/json",
        "Content-Type": "application/json",
      },
      body,
      cache: "no-store",
    });

    return new NextResponse(upstream.body, {
      status: upstream.status,
      headers: {
        "Content-Type": upstream.headers.get("content-type") ?? "application/json",
      },
    });
  } catch {
    return NextResponse.json({ error: "Unauthorized." }, { status: 401 });
  }
}

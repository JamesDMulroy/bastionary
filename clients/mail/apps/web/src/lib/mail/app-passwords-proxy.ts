import { getJmapSessionUrl, getServerSession } from "@/lib/auth/server-session";
import { type NextRequest, NextResponse } from "next/server";

// App passwords live on the mail server (/account/app-passwords). These
// routes pass the browser's request through with the session's token.

const NO_STORE = { "Cache-Control": "no-store, max-age=0" };

export function mailServerOrigin(): string {
  return new URL(getJmapSessionUrl()).origin;
}

// Lax cookies already block cross-site posts; this also refuses another
// site that shares our registrable domain.
function sameOrigin(request: NextRequest): boolean {
  const origin = request.headers.get("origin");
  if (!origin) return request.method === "GET";
  const host = request.headers.get("x-forwarded-host") ?? request.headers.get("host");
  try {
    return new URL(origin).host === host;
  } catch {
    return false;
  }
}

export async function proxyAppPasswords(request: NextRequest, path: string, body?: string): Promise<Response> {
  if (!sameOrigin(request)) {
    return NextResponse.json({ error: "forbidden" }, { status: 403, headers: NO_STORE });
  }
  const session = await getServerSession(request);
  if (!session) {
    return NextResponse.json({ error: "unauthorized" }, { status: 401, headers: NO_STORE });
  }
  let upstream: Response;
  try {
    upstream = await fetch(`${mailServerOrigin()}/account/app-passwords${path}`, {
      method: request.method,
      headers: {
        Accept: "application/json",
        Authorization: `Bearer ${session.accessToken}`,
        ...(body === undefined ? {} : { "Content-Type": "application/json" }),
      },
      body,
      cache: "no-store",
    });
  } catch {
    return NextResponse.json({ error: "mail_server_unreachable" }, { status: 502, headers: NO_STORE });
  }
  const text = await upstream.text();
  return new NextResponse(text, {
    status: upstream.status,
    headers: { "Content-Type": "application/json", ...NO_STORE },
  });
}

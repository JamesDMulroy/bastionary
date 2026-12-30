import { getJmapSessionUrl, getServerSession } from "@/lib/auth/server-session";
import { NextResponse } from "next/server";

// GET /api/jmap/session-url
//
// Returns the JMAP session-discovery URL the client should hit.
// Requires an active authenticated session.
// Single-source-of-truth indirection so the mobile/web client
// does not hardcode the upstream Bastionary Mail host.
export async function GET(): Promise<NextResponse> {
  const session = await getServerSession();

  if (!session) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  return NextResponse.json({
    sessionUrl: getJmapSessionUrl()
  }, {
    headers: {
      "Cache-Control": "private, max-age=600"
    }
  });
}

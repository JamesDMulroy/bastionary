import { getServerSession, toPublicSession } from "@/lib/auth/server-session";
import { type NextRequest, NextResponse } from "next/server";

// GET /api/auth/session
//
// Returns the current authenticated session as a `PublicSession` (or null
// when not signed in). Closes the API-mandate gap for session inspection
// without forcing a full Next page render — used by the mobile shell and
// the JMAP client for cold-start session probes.
export async function GET(request: NextRequest) {
  const session = await getServerSession(request);
  return NextResponse.json(
    { session: toPublicSession(session) },
    {
      headers: { "Cache-Control": "no-store, max-age=0" },
    },
  );
}

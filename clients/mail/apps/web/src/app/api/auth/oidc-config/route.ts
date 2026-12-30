import { getOidcConfiguration } from "@/lib/auth/server-session";
import { NextResponse } from "next/server";

// GET /api/auth/oidc-config
//
// Returns the discovered OIDC configuration (issuer / authorization /
// token / jwks endpoints). Used by the mobile shell and PKCE flow
// initiator to bootstrap login without re-fetching the well-known doc.
export async function GET() {
  try {
    const cfg = await getOidcConfiguration();
    return NextResponse.json(cfg, {
      headers: { "Cache-Control": "public, max-age=300" },
    });
  } catch (err) {
    return NextResponse.json(
      { error: "oidc_discovery_failed" },
      { status: 503 },
    );
  }
}

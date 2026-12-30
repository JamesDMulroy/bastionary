import { getOidcConfiguration } from "@/lib/auth/server-session";
import { NextResponse } from "next/server";

// GET /api/auth/oidc-config
//
// Returns the discovered OIDC configuration (issuer / authorization /
// token / jwks endpoints) plus the public client id and scope. Used by the
// login page and the mobile shell, so the browser needs no copies of the
// server's BASTIONARY_OIDC_* settings. Nothing returned here is secret.
function publicEnv(...names: string[]): string | undefined {
  for (const name of names) {
    const value = process.env[name]?.trim();
    if (value) return value;
  }
  return undefined;
}

export async function GET() {
  try {
    const cfg = await getOidcConfiguration();
    const clientId = publicEnv("BASTIONARY_OIDC_CLIENT_ID", "NEXT_PUBLIC_BASTIONARY_OIDC_CLIENT_ID");
    const scope = publicEnv("BASTIONARY_OIDC_SCOPE", "NEXT_PUBLIC_BASTIONARY_OIDC_SCOPE");
    return NextResponse.json({ ...cfg, clientId, scope }, {
      headers: { "Cache-Control": "public, max-age=300" },
    });
  } catch (err) {
    return NextResponse.json(
      { error: "oidc_discovery_failed" },
      { status: 503 },
    );
  }
}

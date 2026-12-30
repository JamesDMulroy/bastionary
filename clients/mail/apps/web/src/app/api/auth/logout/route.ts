import { recordAuditEvent } from "@/lib/audit/audit-log";
import { clearAuthCookies, getServerSession } from "@/lib/auth/server-session";
import { revokeToken } from "@/lib/auth/token-blacklist";
import { decodeJwt } from "jose";
import { publicOrigin } from "@/lib/config/site";
import { type NextRequest, NextResponse } from "next/server";

async function createLogoutResponse(request: NextRequest): Promise<NextResponse> {
  const session = await getServerSession(request);

  // Revoke the JWT by its JTI claim if present
  if (session?.accessToken) {
    try {
      const decoded = decodeJwt(session.accessToken);
      if (typeof decoded.jti === "string") {
        const expiresAt = new Date(session.expiresAt);
        await revokeToken(decoded.jti, expiresAt);
      }
    } catch (err) {
      console.error("Failed to revoke token on logout:", err);
      // Continue with logout even if revocation fails
    }
  }

  recordAuditEvent({ type: "auth.logout", actor: session?.user.subject ?? "anonymous", outcome: "success" });
  const response = NextResponse.redirect(new URL("/login", publicOrigin(request.nextUrl.origin)), 303);
  clearAuthCookies(response);
  return response;
}

export async function POST(request: NextRequest): Promise<NextResponse> {
  return await createLogoutResponse(request);
}

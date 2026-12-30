import {
  AUTH_COOKIE_NAMES,
  clearAuthCookies,
  createSessionFromTokens,
  refreshSessionTokens,
  setAuthCookies,
  toPublicSession,
} from "@/lib/auth/server-session";
import { checkRateLimit, ipFromRequest } from "@/lib/rate-limit";
import { type NextRequest, NextResponse } from "next/server";

export async function POST(request: NextRequest) {
  const ip = ipFromRequest(request);
  const rl = checkRateLimit(`auth:refresh:${ip}`, { limit: 10, windowMs: 60_000 });
  if (rl.limited) {
    return NextResponse.json(
      { error: "RATE_LIMITED" },
      { status: 429, headers: { "Retry-After": String(rl.retryAfter) } },
    );
  }

  const refreshToken = request.cookies.get(AUTH_COOKIE_NAMES.refreshToken)?.value;

  if (!refreshToken) {
    return NextResponse.json({ session: null }, { status: 401 });
  }

  try {
    const tokenSet = await refreshSessionTokens(refreshToken);
    const session = await createSessionFromTokens(
      tokenSet.access_token,
      tokenSet.refresh_token ?? refreshToken,
    );
    const response = NextResponse.json({ session: toPublicSession(session) });
    setAuthCookies(response, tokenSet);
    return response;
  } catch {
    const response = NextResponse.json({ session: null }, { status: 401 });
    clearAuthCookies(response);
    return response;
  }
}

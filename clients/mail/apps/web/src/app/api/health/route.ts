import { getJmapSessionUrl } from "@/lib/auth/server-session";
import { NextResponse } from "next/server";

export async function GET() {
  let jmapStatus: "ok" | "degraded" = "ok";

  try {
    const response = await fetch(getJmapSessionUrl(), {
      headers: { Accept: "application/json" },
      cache: "no-store",
    });
    if (![200, 401].includes(response.status)) {
      jmapStatus = "degraded";
    }
  } catch {
    jmapStatus = "degraded";
  }

  return NextResponse.json({
    status: jmapStatus,
    uptime_seconds: Math.floor(process.uptime()),
  });
}

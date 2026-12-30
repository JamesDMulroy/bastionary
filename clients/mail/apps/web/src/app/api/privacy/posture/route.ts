// apps/web/src/app/api/privacy/posture/route.ts
//
// GET /api/privacy/posture — return the deterministic privacy posture
// report for the calling tenant. Uses the tenant id derived from the
// session subject (one tenant per OIDC subject in this MVP slice). The
// route reads cert pins and retention rules from a process-local
// register so a future PR can swap to the Bastionary tenant store
// without touching the route shape.
//
// Created 2026-05-04 to back the Self-Hosted Privacy Posture feature.

import { getServerSession } from "@/lib/auth/server-session";
import {
  buildPrivacyPosture,
  defaultRetentionRules,
  formatPrivacyPostureMarkdown,
} from "@/lib/privacy/posture";
import { getTenantPrivacyOverrides } from "@/lib/privacy/tenantOverrides";
import { type NextRequest, NextResponse } from "next/server";

export async function GET(request: NextRequest): Promise<NextResponse> {
  const session = await getServerSession(request);
  if (!session) return NextResponse.json({ ok: false, error: "unauthorized" }, { status: 401 });

  const tenantId = session.user.subject;
  const overrides = getTenantPrivacyOverrides(tenantId);

  const url = new URL(request.url);
  const format = url.searchParams.get("format");
  const generatedAtIso = new Date().toISOString();

  try {
    const report = await buildPrivacyPosture({
      tenantId,
      generatedAtIso,
      certPins: overrides.certPins ?? [],
      retentionRules: overrides.retentionRules ?? defaultRetentionRules(),
      additionalAllowedOrigins: overrides.additionalAllowedOrigins ?? [],
      appVersion: overrides.appVersion ?? process.env.npm_package_version ?? "0.0.1",
    });

    if (format === "markdown") {
      return new NextResponse(formatPrivacyPostureMarkdown(report), {
        status: 200,
        headers: { "Content-Type": "text/markdown; charset=utf-8" },
      });
    }
    return NextResponse.json({ ok: true, report });
  } catch {
    return NextResponse.json(
      { ok: false, error: "build_failed" },
      { status: 500 },
    );
  }
}

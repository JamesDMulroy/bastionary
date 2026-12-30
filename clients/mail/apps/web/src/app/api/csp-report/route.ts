import type { NextRequest } from "next/server";
import { NextResponse } from "next/server";
import { checkRequestSize, readJsonCapped } from "@/lib/request-size-limit";
import { logger } from "@/lib/logger";
import { ipFromRequest } from "@/lib/rate-limit";

type CspRecord = Record<string, unknown>;

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

/**
 * Public CSP violation reporting sink.
 * Accepts legacy `application/csp-report` (report-uri) and modern
 * `application/reports+json` (Reporting API) envelopes. Logs each violation
 * via `logger.warn` and returns 204 with no reflected content.
 */
export async function POST(request: NextRequest) {
  const tooLarge = checkRequestSize(request, 64 * 1024);
  if (tooLarge) return tooLarge;

  const ct = (request.headers.get("content-type") ?? "").toLowerCase();
  // Source IP for abuse attribution, taken the same way as rate limiting.
  const clientIp = ipFromRequest(request);
  const noContent = () =>
    new NextResponse(null, { status: 204, headers: { "Cache-Control": "no-store" } });

  try {
    const body = await readJsonCapped(request, 64 * 1024);
    let records: CspRecord[];
    let mode: string;

    if (ct.includes("application/reports+json") && Array.isArray(body)) {
      mode = "report-to";
      records = (body as CspRecord[])
        .filter((e) => e.type === "csp-violation")
        .slice(0, 20)
        .map((e) => (e.body ?? {}) as CspRecord);
    } else {
      mode = "report-uri";
      const obj = body as CspRecord;
      records = [(obj["csp-report"] as CspRecord) ?? obj];
    }

    for (const r of records) {
      if (!r) continue;
      logger.warn("CSP violation", {
        mode,
        clientIp,
        documentUri: r["document-uri"] ?? r.document_url,
        blockedUri: r["blocked-uri"] ?? r.blocked_url,
        violatedDirective: r["violated-directive"] ?? r.effective_directive,
        effectiveDirective: r["effective-directive"] ?? r.effective_directive,
        sourceFile: r["source-file"] ?? r.source_file,
        lineNumber: r["line-number"] ?? r.line_number,
        statusCode: r["status-code"] ?? r.status_code,
        disposition: r.disposition,
      });
    }

    return noContent();
  } catch {
    logger.warn("csp-report: malformed body", { contentType: ct, clientIp });
    return noContent();
  }
}

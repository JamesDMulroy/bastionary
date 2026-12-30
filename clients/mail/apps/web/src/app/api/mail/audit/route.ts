// this route exposes the append-only audit log read-only; it is written only by server-side code, never by HTTP clients, so only GET is implemented.
import { getAuditEvents, verifyAuditChain, type AuditEventType } from "@/lib/audit/audit-log";
import { getServerSession } from "@/lib/auth/server-session";
import { type NextRequest, NextResponse } from "next/server";

export async function GET(request: NextRequest): Promise<NextResponse> {
  const session = await getServerSession(request);
  if (!session) return NextResponse.json({ error: "unauthorized" }, { status: 401 });
  const subject = session.user.subject;
  if (!subject || subject === "unknown") return NextResponse.json({ error: "unauthorized" }, { status: 401 });
  const url = new URL(request.url);
  const typeParam = url.searchParams.get("type");
  const since = url.searchParams.get("since");
  const verify = url.searchParams.get("verify") === "1";
  const filter: { actor: string; type?: AuditEventType; since?: string } = { actor: subject };
  if (typeParam) filter.type = typeParam as AuditEventType;
  if (since) filter.since = since;
  const events = getAuditEvents(filter);
  const body: Record<string, unknown> = { ok: true, count: events.length, events };
  if (verify) body.chain = verifyAuditChain();
  return NextResponse.json(body);
}

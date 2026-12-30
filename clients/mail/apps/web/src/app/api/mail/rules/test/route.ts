import { readJsonCapped } from "@/lib/request-size-limit";
import { getServerSession } from "@/lib/auth/server-session";
import type { Rule } from "@/lib/mail/rules";
import { matchRules, ruleToSieve } from "@/lib/mail/rules";
import { type NextRequest, NextResponse } from "next/server";

// POST /api/mail/rules/test
//
// Body: { rules: Rule[], message: Email }
// Returns: { matched: AppliedRule[], sieve: string[] }
//
// Dry-runs a draft rule against a sample message without committing
// it to the account's Sieve script. Requires an active OIDC session —
// the Sieve compiler is CPU-bound and must not be reachable by
// unauthenticated callers.
const MAX_TEST_RULES = 200;

export async function POST(request: NextRequest) {
  const session = await getServerSession(request);
  if (!session) return NextResponse.json({ error: "unauthorized" }, { status: 401 });

  let body: { rules?: Rule[]; message?: unknown };
  try {
    body = (await readJsonCapped(request)) as typeof body;
  } catch {
    return NextResponse.json({ error: "invalid_json" }, { status: 400 });
  }
  const rules = Array.isArray(body.rules) ? body.rules : [];
  if (rules.length > MAX_TEST_RULES) {
    return NextResponse.json({ error: "too_many_rules" }, { status: 413 });
  }
  const message = body.message;
  if (!message || typeof message !== "object") {
    return NextResponse.json({ error: "missing_message" }, { status: 400 });
  }
  const matched = matchRules(rules, message as never);
  const sieve = rules.map((r) => ruleToSieve(r));
  return NextResponse.json(
    { matched, sieve },
    { headers: { "Cache-Control": "no-store, max-age=0" } },
  );
}

import { readJsonCapped } from "@/lib/request-size-limit";
// apps/web/src/app/api/mail/rules/route.ts
//
// Programmable Rules REST endpoint. Wraps the typed Rule engine in
// `@/lib/mail/rules` with HTTP CRUD + a /evaluate sub-route the rest
// of the Bastionary platform (and tenant-side automations) can call to dry-run a
// rule set against a single message envelope.
//
// Security model:
//   - All verbs require an active OIDC session (cookie-based).
//   - Per-mailbox state is keyed off `session.user.subject` so a
//     tenant cannot read or mutate another tenant's rules by URL.
//   - Rule conditions are pure JSON (no JS-string `eval`). The
//     engine's matcher is a typed AST walker — there is no script
//     execution surface, no `vm2`/`isolated-vm` dependency, and no
//     way for a rule author to escape the predicate language. This
//     deliberately closes the "JS-style filter rules" path the brief
//     mentioned: a sandboxed eval is unsafe at this layer (server-
//     side, multi-tenant), so we keep the surface declarative.
//
// Storage: the person's own mail server. Rules are compiled to one Sieve
// script and installed over ManageSieve (lib/mail/managesieve.ts), signed
// in with the person's address and access token, so they persist and run
// on delivery. With MANAGESIEVE_DISABLED=1 (local development only) they
// live in this process's memory.
//
// Created 2026-05-04 to back the [PLANNED] Programmable Rules API
// feature in FEATURES.md.

import { getServerSession } from "@/lib/auth/server-session";
import type { ServerSession } from "@/lib/auth/types";
import {
  type ManageSieveCredentials,
  ManageSieveError,
  buildRulesScript,
  loadRules,
  manageSieveConfigFromEnv,
  saveRules,
} from "@/lib/mail/managesieve";
import {
  type Rule,
  type RuleAction,
  type RuleConditionGroup,
  evalCondition,
  matchRules,
} from "@/lib/mail/rules";
import type { Email } from "@bastionary-mail/core";
import { type NextRequest, NextResponse } from "next/server";

// ── Store: the mail server over ManageSieve, or memory when disabled ─────────

const memoryStore = new Map<string, Rule[]>();

function credentials(session: ServerSession): ManageSieveCredentials | null {
  const user = session.user.email ?? session.user.preferredUsername;
  return user ? { user, token: session.accessToken } : null;
}

async function getRulesForOwner(session: ServerSession): Promise<Rule[]> {
  const config = manageSieveConfigFromEnv();
  if (!config) return memoryStore.get(session.user.subject) ?? [];
  const creds = credentials(session);
  if (!creds) throw new ManageSieveError("session has no mail address");
  return loadRules(config, creds);
}

async function setRulesForOwner(session: ServerSession, rules: Rule[]): Promise<void> {
  const config = manageSieveConfigFromEnv();
  if (!config) {
    memoryStore.set(session.user.subject, rules);
    return;
  }
  const creds = credentials(session);
  if (!creds) throw new ManageSieveError("session has no mail address");
  await saveRules(config, creds, rules);
}

function storeError(err: unknown): NextResponse {
  // The detail can name hosts or protocol replies: log it, send a fixed message.
  console.error("rules store failed:", err instanceof Error ? err.message : err);
  return NextResponse.json(
    { error: "rules_store_failed", message: "The mail server could not save your rules." },
    { status: 502 },
  );
}

// ── Validation ────────────────────────────────────────────────────────────────

const MAX_RULES_PER_MAILBOX = 200;

function isValidRuleAction(value: unknown): value is RuleAction {
  if (!value || typeof value !== "object") return false;
  const a = value as { kind?: unknown };
  if (typeof a.kind !== "string") return false;
  switch (a.kind) {
    case "addLabel":
    case "removeLabel":
      return typeof (a as { label?: unknown }).label === "string";
    case "moveToMailbox":
      return typeof (a as { mailboxId?: unknown }).mailboxId === "string";
    case "snooze":
      return typeof (a as { until?: unknown }).until === "string";
    case "forward":
      return typeof (a as { to?: unknown }).to === "string";
    case "markRead":
    case "markUnread":
    case "star":
    case "unstar":
    case "delete":
    case "stopProcessing":
      return true;
    default:
      return false;
  }
}

function isValidConditionGroup(value: unknown, depth = 0): value is RuleConditionGroup {
  if (depth > 8) return false; // Bound recursion to defeat hostile payloads.
  if (!value || typeof value !== "object") return false;
  const v = value as Record<string, unknown>;
  if ("all" in v) {
    return (
      Array.isArray(v.all) && (v.all as unknown[]).every((c) => isValidConditionGroup(c, depth + 1))
    );
  }
  if ("any" in v) {
    return (
      Array.isArray(v.any) && (v.any as unknown[]).every((c) => isValidConditionGroup(c, depth + 1))
    );
  }
  if ("not" in v) {
    return isValidConditionGroup(v.not, depth + 1);
  }
  // Leaf condition — defer to the engine's typed shape.
  return typeof v.field === "string" && typeof v.op === "string";
}

function validateIncomingRule(
  value: unknown,
): { ok: true; rule: Rule } | { ok: false; reason: string } {
  if (!value || typeof value !== "object") return { ok: false, reason: "invalid_body" };
  const r = value as Partial<Rule> & Record<string, unknown>;
  if (typeof r.name !== "string" || r.name.length === 0 || r.name.length > 200) {
    return { ok: false, reason: "invalid_name" };
  }
  if (typeof r.priority !== "number" || !Number.isFinite(r.priority)) {
    return { ok: false, reason: "invalid_priority" };
  }
  if (typeof r.enabled !== "boolean") {
    return { ok: false, reason: "invalid_enabled" };
  }
  if (!isValidConditionGroup(r.condition)) {
    return { ok: false, reason: "invalid_condition" };
  }
  if (!Array.isArray(r.actions) || r.actions.length === 0 || r.actions.length > 10) {
    return { ok: false, reason: "invalid_actions" };
  }
  if (!r.actions.every(isValidRuleAction)) {
    return { ok: false, reason: "invalid_action_kind" };
  }
  const nowIso = new Date().toISOString();
  const id =
    typeof r.id === "string" && r.id.length > 0
      ? r.id
      : `rule_${Math.random().toString(36).slice(2)}_${Date.now().toString(36)}`;
  return {
    ok: true,
    rule: {
      id,
      name: r.name,
      enabled: r.enabled,
      priority: r.priority,
      condition: r.condition as RuleConditionGroup,
      actions: r.actions as RuleAction[],
      createdAt: typeof r.createdAt === "string" ? r.createdAt : nowIso,
      updatedAt: nowIso,
    },
  };
}

// ── HTTP verbs ────────────────────────────────────────────────────────────────

export async function GET(request: NextRequest) {
  const session = await getServerSession(request);
  if (!session) return NextResponse.json({ error: "unauthorized" }, { status: 401 });

  const url = new URL(request.url);
  const mode = url.searchParams.get("mode");
  let rules: Rule[];
  try {
    rules = await getRulesForOwner(session);
  } catch (err) {
    return storeError(err);
  }

  if (mode === "sieve") {
    const sieve = buildRulesScript(rules);
    return new NextResponse(sieve, {
      status: 200,
      headers: { "Content-Type": "application/sieve" },
    });
  }
  return NextResponse.json({ ok: true, rules });
}

export async function POST(request: NextRequest) {
  const session = await getServerSession(request);
  if (!session) return NextResponse.json({ error: "unauthorized" }, { status: 401 });

  let body: unknown;
  try {
    body = await readJsonCapped(request);
  } catch {
    return NextResponse.json({ error: "invalid_json" }, { status: 400 });
  }

  const url = new URL(request.url);
  if (url.searchParams.get("action") === "evaluate") {
    return evaluateRules(session, body);
  }

  const validation = validateIncomingRule(body);
  if (!validation.ok) {
    return NextResponse.json({ error: validation.reason }, { status: 400 });
  }
  try {
    const existing = await getRulesForOwner(session);
    const filtered = existing.filter((r) => r.id !== validation.rule.id);
    if (filtered.length >= MAX_RULES_PER_MAILBOX) {
      return NextResponse.json({ error: "too_many_rules" }, { status: 409 });
    }
    filtered.push(validation.rule);
    await setRulesForOwner(session, filtered);
  } catch (err) {
    return storeError(err);
  }
  return NextResponse.json({ ok: true, rule: validation.rule }, { status: 201 });
}

export async function DELETE(request: NextRequest) {
  const session = await getServerSession(request);
  if (!session) return NextResponse.json({ error: "unauthorized" }, { status: 401 });

  const url = new URL(request.url);
  const id = url.searchParams.get("id");
  if (!id) return NextResponse.json({ error: "missing_id" }, { status: 400 });

  try {
    const existing = await getRulesForOwner(session);
    const filtered = existing.filter((r) => r.id !== id);
    if (filtered.length === existing.length) {
      return NextResponse.json({ error: "not_found" }, { status: 404 });
    }
    await setRulesForOwner(session, filtered);
  } catch (err) {
    return storeError(err);
  }
  return NextResponse.json({ ok: true, deleted: id });
}

async function evaluateRules(session: ServerSession, body: unknown): Promise<NextResponse> {
  if (!body || typeof body !== "object") {
    return NextResponse.json({ error: "invalid_body" }, { status: 400 });
  }
  const b = body as { message?: unknown; rules?: unknown };
  if (!b.message || typeof b.message !== "object") {
    return NextResponse.json({ error: "missing_message" }, { status: 400 });
  }

  let rules: Rule[];
  if (Array.isArray(b.rules)) {
    // Caller supplied an ad-hoc rule set. Validate every entry — we
    // never want a malformed rule body to crash the matcher.
    const adHoc: Rule[] = [];
    for (const r of b.rules) {
      const v = validateIncomingRule(r);
      if (!v.ok) return NextResponse.json({ error: `invalid_rule: ${v.reason}` }, { status: 400 });
      adHoc.push(v.rule);
    }
    rules = adHoc;
  } else {
    try {
      rules = await getRulesForOwner(session);
    } catch (err) {
      return storeError(err);
    }
  }

  const message = b.message as Email;
  const matched = matchRules(rules, message);
  // For pure dry-run callers — also expose per-rule eval breakdown so
  // UI can show "this rule would have matched even though it didn't
  // fire because an earlier rule short-circuited."
  const breakdown = rules.map((r) => ({
    ruleId: r.id,
    matched: evalCondition(r.condition, message),
  }));
  return NextResponse.json({ ok: true, applied: matched, breakdown });
}

// apps/web/src/lib/mail/rules.ts
//
// Filters / Rules Engine — pure-data matcher + action serializer.
// Backed by the same JMAP `Email` shape as `server.ts`. No runtime
// dependencies beyond `@bastionarymail/core` types.
//
// A rule is a JSON document the user can edit + version. The matcher
// runs locally on a message envelope (no body fetch needed) so we can
// pre-classify hundreds of messages per second on the client without
// hitting the JMAP server. Action application is decoupled from
// matching so the same engine drives client-side highlight + the
// server-side rules dispatcher (Stalwart Sieve translation, future).
//
// Created 2026-05-03 to back the [BUILT] claim in FEATURES.md.

import type { Email } from "@bastionarymail/core";

// ── Predicate primitives ──────────────────────────────────────────────────────

export type RuleField =
  | "from"
  | "to"
  | "cc"
  | "subject"
  | "body" // matched against `preview` only when full body not loaded
  | "size" // bytes — numeric compare
  | "hasAttachment"
  | "header"; // arbitrary header name (action.headerName)

export type RuleOp =
  | "contains"
  | "equals"
  | "startsWith"
  | "endsWith"
  | "regex"
  | "gt"
  | "lt"
  | "gte"
  | "lte"
  | "isTrue"
  | "isFalse";

export interface RuleCondition {
  field: RuleField;
  op: RuleOp;
  value?: string | number | boolean;
  /** Header name when field === "header" */
  headerName?: string;
  /** Default false. When true, op is negated. */
  negate?: boolean;
}

export type RuleConditionGroup =
  | { all: RuleCondition[] }
  | { any: RuleCondition[] }
  | { not: RuleConditionGroup }
  | RuleCondition;

// ── Action primitives ─────────────────────────────────────────────────────────

export type RuleAction =
  | { kind: "addLabel"; label: string }
  | { kind: "removeLabel"; label: string }
  | { kind: "moveToMailbox"; mailboxId: string }
  | { kind: "markRead" }
  | { kind: "markUnread" }
  | { kind: "star" }
  | { kind: "unstar" }
  | { kind: "delete" }
  | { kind: "snooze"; until: string /* ISO-8601 */ }
  | { kind: "forward"; to: string }
  | { kind: "stopProcessing" };

export interface Rule {
  id: string;
  name: string;
  enabled: boolean;
  /** Lower number = higher priority (runs first). */
  priority: number;
  condition: RuleConditionGroup;
  actions: RuleAction[];
  createdAt: string;
  updatedAt: string;
}

// ── Matcher ───────────────────────────────────────────────────────────────────

function _addressList(field: Array<{ email?: string; name?: string }> | undefined): string {
  if (!field) return "";
  return field.map((a) => `${a.name ?? ""} ${a.email ?? ""}`.trim().toLowerCase()).join(" ");
}

function _fieldValue(
  msg: Email,
  field: RuleField,
  headerName?: string,
): string | number | boolean | undefined {
  switch (field) {
    case "from":
      return _addressList(msg.from as never);
    case "to":
      return _addressList(msg.to as never);
    case "cc":
      return _addressList((msg as unknown as { cc?: never }).cc as never);
    case "subject":
      return (msg.subject ?? "").toLowerCase();
    case "body":
      return (msg.preview ?? "").toLowerCase();
    case "size":
      return msg.size ?? 0;
    case "hasAttachment":
      return Boolean(msg.hasAttachment);
    case "header": {
      if (!headerName) return undefined;
      const headers = (msg as unknown as { headers?: Array<{ name: string; value: string }> })
        .headers;
      if (!headers) return undefined;
      const lower = headerName.toLowerCase();
      return headers.find((h) => h.name.toLowerCase() === lower)?.value?.toLowerCase();
    }
  }
}

function _evalOp(actual: unknown, op: RuleOp, expected: unknown): boolean {
  if (actual == null) return op === "isFalse";
  switch (op) {
    case "isTrue":
      return Boolean(actual);
    case "isFalse":
      return !actual;
    case "contains":
      return String(actual).includes(String(expected ?? "").toLowerCase());
    case "equals":
      return String(actual) === String(expected ?? "").toLowerCase();
    case "startsWith":
      return String(actual).startsWith(String(expected ?? "").toLowerCase());
    case "endsWith":
      return String(actual).endsWith(String(expected ?? "").toLowerCase());
    case "regex":
      try {
        return new RegExp(String(expected ?? ""), "i").test(String(actual));
      } catch {
        return false;
      }
    case "gt":
      return Number(actual) > Number(expected ?? 0);
    case "lt":
      return Number(actual) < Number(expected ?? 0);
    case "gte":
      return Number(actual) >= Number(expected ?? 0);
    case "lte":
      return Number(actual) <= Number(expected ?? 0);
  }
}

export function evalCondition(group: RuleConditionGroup, msg: Email): boolean {
  if ("all" in group) {
    return group.all.every((c) => evalCondition(c, msg));
  }
  if ("any" in group) {
    return group.any.some((c) => evalCondition(c, msg));
  }
  if ("not" in group) {
    return !evalCondition(group.not, msg);
  }
  // leaf
  const v = _fieldValue(msg, group.field, group.headerName);
  const r = _evalOp(v, group.op, group.value);
  return group.negate ? !r : r;
}

// ── Engine ────────────────────────────────────────────────────────────────────

export interface AppliedRule {
  rule: Rule;
  actions: RuleAction[];
}

/**
 * Evaluate a sorted (by priority asc) set of rules against a single
 * message. Returns the actions to apply, in order. Honors
 * `stopProcessing` to allow short-circuiting downstream rules.
 */
export function matchRules(rules: Rule[], msg: Email): AppliedRule[] {
  const sorted = [...rules].filter((r) => r.enabled).sort((a, b) => a.priority - b.priority);
  const out: AppliedRule[] = [];
  for (const rule of sorted) {
    if (!evalCondition(rule.condition, msg)) continue;
    out.push({ rule, actions: rule.actions });
    if (rule.actions.some((a) => a.kind === "stopProcessing")) break;
  }
  return out;
}

// ── Sieve translator (server-side dispatch) ───────────────────────────────────
// Stalwart speaks Sieve (RFC 5228). Translating a single `Rule` to Sieve
// lets us push the rule to the server so it runs even when the user is
// offline. This is a minimal subset — most `RuleField`s map cleanly.

export function ruleToSieve(rule: Rule): string {
  function condStr(c: RuleConditionGroup): string {
    if ("all" in c) return `allof(${c.all.map(condStr).join(", ")})`;
    if ("any" in c) return `anyof(${c.any.map(condStr).join(", ")})`;
    if ("not" in c) return `not ${condStr(c.not)}`;
    const f =
      c.field === "from" || c.field === "to" || c.field === "cc"
        ? `address :all "${c.field === "from" ? "From" : c.field === "to" ? "To" : "Cc"}"`
        : c.field === "subject" || c.field === "body"
          ? `header "${c.field === "subject" ? "Subject" : "Subject" /* body via fileinto+text */}"`
          : c.field === "size"
            ? "size :over"
            : c.field === "header"
              ? `header "${c.headerName ?? "X-Bastion"}"`
              : `header "Subject"`;
    const matchType =
      c.op === "contains"
        ? ":contains"
        : c.op === "equals"
          ? ":is"
          : c.op === "startsWith" || c.op === "endsWith"
            ? ":matches"
            : ":contains";
    const val =
      c.op === "startsWith"
        ? `${c.value ?? ""}*`
        : c.op === "endsWith"
          ? `*${c.value ?? ""}`
          : `${c.value ?? ""}`;
    return `${f} ${matchType} "${val}"`;
  }
  function actionStr(a: RuleAction): string {
    switch (a.kind) {
      case "addLabel":
        return `setflag "$${a.label}";`;
      case "removeLabel":
        return `removeflag "$${a.label}";`;
      case "moveToMailbox":
        return `fileinto "${a.mailboxId}";`;
      case "markRead":
        return `addflag "\\\\Seen";`;
      case "markUnread":
        return `removeflag "\\\\Seen";`;
      case "star":
        return `addflag "\\\\Flagged";`;
      case "unstar":
        return `removeflag "\\\\Flagged";`;
      case "delete":
        return "discard;";
      case "snooze":
        return `# snooze until ${a.until} (Bastionary extension)`;
      case "forward":
        return `redirect "${a.to}";`;
      case "stopProcessing":
        return "stop;";
    }
  }
  const header = `# Bastionary rule: ${rule.name} (priority ${rule.priority})\nrequire ["fileinto", "imap4flags"];\n`;
  return `${header}if ${condStr(rule.condition)} {\n  ${rule.actions.map(actionStr).join("\n  ")}\n}\n`;
}

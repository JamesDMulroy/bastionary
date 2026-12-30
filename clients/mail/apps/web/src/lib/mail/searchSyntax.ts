// apps/web/src/lib/mail/searchSyntax.ts
//
// Advanced search-syntax tokenizer + recursive-descent parser + AST
// evaluator + JMAP filter compiler.
//
// References:
//  - Conventional webmail search operators (widely documented).
//  - RFC 8620 §5.5 — JMAP FilterCondition / FilterOperator tree.
//  - RFC 8621 §4.4 — Email/query EmailQueryFilter conditions.
//
// Differs from `searchQuery.ts` (a flat `SearchQuery` record) in that this
// module preserves the full boolean AST so we can faithfully round-trip
// nested `OR`/`AND`/`-`/`(...)` expressions and feed advanced-filter UIs
// that need to render the parse tree directly.
//
// Pure TS strict, no new deps, no DOM, no runtime test deps.

import type { Email } from "@bastionarymail/core";
import { labelToKeyword } from "./labels.js";

// ── AST ───────────────────────────────────────────────────────────────────────

/** Field operators supported by the advanced search syntax. */
export type SearchField =
  | "from"
  | "to"
  | "cc"
  | "bcc"
  | "subject"
  | "label"
  | "category"
  | "filename"
  | "list"
  | "before" // YYYY/MM/DD or YYYY-MM-DD → ISO yyyy-mm-dd
  | "after" // YYYY/MM/DD or YYYY-MM-DD → ISO yyyy-mm-dd
  | "older_than" // 1d / 3w / 2m / 1y
  | "newer_than" // 1d / 3w / 2m / 1y
  | "size" // ">5M" / "<1G" / "5M"
  | "has" // "attachment" | "link"
  | "is"; // "unread" | "read" | "starred" | "important"

export interface FieldNode {
  type: "field";
  field: SearchField;
  value: string;
}

export interface TermNode {
  type: "term";
  /** Free-text word or quoted phrase (quotes already stripped). */
  value: string;
  /** True when the source token was a `"..."` phrase. */
  phrase: boolean;
}

export interface AndNode {
  type: "and";
  children: SearchNode[];
}
export interface OrNode {
  type: "or";
  children: SearchNode[];
}
export interface NotNode {
  type: "not";
  child: SearchNode;
}

export type SearchNode = FieldNode | TermNode | AndNode | OrNode | NotNode;

export interface ParsedQuery {
  ast: SearchNode;
}

/** The empty AST — matches everything. Used as parser fallback. */
const EMPTY: AndNode = { type: "and", children: [] };

// ── Tokenizer ─────────────────────────────────────────────────────────────────

type TokKind = "lparen" | "rparen" | "or" | "and" | "minus" | "atom"; // bare word, quoted phrase, or `field:value`

interface Tok {
  kind: TokKind;
  value: string;
  phrase?: boolean;
}

const FIELD_NAMES: ReadonlySet<string> = new Set<SearchField>([
  "from",
  "to",
  "cc",
  "bcc",
  "subject",
  "label",
  "category",
  "filename",
  "list",
  "before",
  "after",
  "older_than",
  "newer_than",
  "size",
  "has",
  "is",
]);

function tokenize(input: string): Tok[] {
  const out: Tok[] = [];
  const n = input.length;
  let i = 0;
  while (i < n) {
    const ch = input[i];
    if (ch === " " || ch === "\t" || ch === "\n" || ch === "\r") {
      i++;
      continue;
    }
    if (ch === "(") {
      out.push({ kind: "lparen", value: "(" });
      i++;
      continue;
    }
    if (ch === ")") {
      out.push({ kind: "rparen", value: ")" });
      i++;
      continue;
    }
    if (ch === "-") {
      // `-` only counts as negation if it precedes an atom, not as part of a word.
      const next = input[i + 1];
      if (next !== undefined && next !== " " && next !== "\t" && next !== ")") {
        out.push({ kind: "minus", value: "-" });
        i++;
        continue;
      }
    }

    // Read one atom: optional `field:` then either a quoted phrase or bareword.
    const atomStart = i;
    let fieldPrefix = "";
    // Detect leading field: scan letters/underscore until `:`
    let j = i;
    while (j < n && /[A-Za-z_]/.test(input[j]!)) j++;
    if (j > i && input[j] === ":") {
      const name = input.slice(i, j).toLowerCase();
      if (FIELD_NAMES.has(name)) {
        fieldPrefix = `${name}:`;
        i = j + 1;
      }
    }

    let value: string;
    let phrase = false;
    if (input[i] === '"') {
      // Quoted phrase.
      const start = i + 1;
      let k = start;
      while (k < n && input[k] !== '"') k++;
      value = input.slice(start, k);
      phrase = true;
      i = k < n ? k + 1 : k;
    } else {
      // Bareword: read until whitespace or `)` (parens close groups; quotes
      // already handled). We DO allow `>` `<` `*` `@` `.` `/` `-` inside.
      const start = i;
      while (
        i < n &&
        input[i] !== " " &&
        input[i] !== "\t" &&
        input[i] !== "\n" &&
        input[i] !== "\r" &&
        input[i] !== ")" &&
        input[i] !== "("
      )
        i++;
      value = input.slice(start, i);
    }

    if (fieldPrefix === "" && value === "" && !phrase) {
      // Unrecognised single char (e.g. stray `-` at end). Skip.
      if (i === atomStart) i++;
      continue;
    }

    const raw = fieldPrefix + (phrase ? `"${value}"` : value);
    // Boolean keywords (case-insensitive, only as bare atoms).
    if (fieldPrefix === "" && !phrase) {
      const upper = value.toUpperCase();
      if (upper === "OR") {
        out.push({ kind: "or", value: "OR" });
        continue;
      }
      if (upper === "AND") {
        out.push({ kind: "and", value: "AND" });
        continue;
      }
    }
    out.push({ kind: "atom", value: raw, phrase });
  }
  return out;
}

// ── Recursive-descent parser ──────────────────────────────────────────────────
//
// Grammar (precedence: NOT > AND > OR):
//   query   := orExpr
//   orExpr  := andExpr (OR andExpr)*
//   andExpr := notExpr ((AND)? notExpr)*           // implicit AND
//   notExpr := ("-")? primary
//   primary := "(" orExpr ")" | atom

class Parser {
  private pos = 0;
  constructor(private readonly toks: Tok[]) {}

  parse(): SearchNode {
    if (this.toks.length === 0) return EMPTY;
    const node = this.parseOr();
    return node;
  }

  private peek(): Tok | undefined {
    return this.toks[this.pos];
  }
  private eat(): Tok | undefined {
    return this.toks[this.pos++];
  }

  private parseOr(): SearchNode {
    const first = this.parseAnd();
    const items: SearchNode[] = [first];
    while (this.peek()?.kind === "or") {
      this.eat();
      // Tolerate trailing OR.
      if (!this.peek() || this.peek()!.kind === "rparen") break;
      items.push(this.parseAnd());
    }
    return items.length === 1 ? items[0]! : { type: "or", children: items };
  }

  private parseAnd(): SearchNode {
    const items: SearchNode[] = [];
    while (true) {
      const t = this.peek();
      if (!t) break;
      if (t.kind === "rparen" || t.kind === "or") break;
      if (t.kind === "and") {
        this.eat();
        continue;
      } // implicit anyway
      items.push(this.parseNot());
    }
    if (items.length === 0) return EMPTY;
    return items.length === 1 ? items[0]! : { type: "and", children: items };
  }

  private parseNot(): SearchNode {
    if (this.peek()?.kind === "minus") {
      this.eat();
      const child = this.parsePrimary();
      return { type: "not", child };
    }
    return this.parsePrimary();
  }

  private parsePrimary(): SearchNode {
    const t = this.eat();
    if (!t) return EMPTY;
    if (t.kind === "lparen") {
      const inner = this.parseOr();
      if (this.peek()?.kind === "rparen") this.eat();
      return inner;
    }
    if (t.kind === "atom") return atomToNode(t);
    // Stray boolean — treat as bare term so we don't lose user input.
    return { type: "term", value: t.value, phrase: false };
  }
}

function atomToNode(t: Tok): SearchNode {
  const raw = t.value;
  const colon = raw.indexOf(":");
  if (colon > 0) {
    const name = raw.slice(0, colon).toLowerCase();
    if (FIELD_NAMES.has(name)) {
      let val = raw.slice(colon + 1);
      // Strip quotes around field value if present.
      if (val.length >= 2 && val.startsWith('"') && val.endsWith('"')) {
        val = val.slice(1, -1);
      }
      return { type: "field", field: name as SearchField, value: val };
    }
  }
  // Plain term. Strip quotes for phrase.
  if (t.phrase) return { type: "term", value: raw.replace(/^"|"$/g, ""), phrase: true };
  return { type: "term", value: raw, phrase: false };
}

export function parseSearchQuery(input: string): ParsedQuery {
  const toks = tokenize(input ?? "");
  const ast = new Parser(toks).parse();
  return { ast };
}

// ── Serializer ────────────────────────────────────────────────────────────────

function quoteIfNeeded(v: string): string {
  if (v === "") return '""';
  if (/[\s()"]/.test(v)) return `"${v.replace(/"/g, '\\"')}"`;
  return v;
}

export function serializeSearchAST(ast: SearchNode): string {
  switch (ast.type) {
    case "term":
      return ast.phrase ? `"${ast.value.replace(/"/g, '\\"')}"` : ast.value;
    case "field":
      return `${ast.field}:${quoteIfNeeded(ast.value)}`;
    case "not":
      return `-${wrapIfComposite(ast.child)}`;
    case "and":
      if (ast.children.length === 0) return "";
      return ast.children.map(serializeChildOfAnd).join(" ");
    case "or":
      if (ast.children.length === 0) return "";
      return ast.children.map(serializeChildOfOr).join(" OR ");
  }
}

function serializeChildOfAnd(n: SearchNode): string {
  return n.type === "or" ? `(${serializeSearchAST(n)})` : serializeSearchAST(n);
}
function serializeChildOfOr(n: SearchNode): string {
  // OR has lowest precedence; AND children must be wrapped to preserve grouping.
  return n.type === "and" || n.type === "or" ? `(${serializeSearchAST(n)})` : serializeSearchAST(n);
}
function wrapIfComposite(n: SearchNode): string {
  return n.type === "and" || n.type === "or" ? `(${serializeSearchAST(n)})` : serializeSearchAST(n);
}

// ── Helpers shared by evaluator + JMAP compiler ───────────────────────────────

/** Normalise `yyyy/mm/dd` to ISO `yyyy-mm-dd`. Returns null on garbage. */
function normaliseDate(v: string): string | null {
  const slash = /^(\d{4})\/(\d{1,2})\/(\d{1,2})$/.exec(v);
  if (slash) {
    const [, y, mo, d] = slash;
    return `${y}-${mo!.padStart(2, "0")}-${d!.padStart(2, "0")}`;
  }
  if (/^\d{4}-\d{2}-\d{2}$/.test(v)) return v;
  return null;
}

/** Parse `1d`, `3w`, `2m`, `1y` → milliseconds. */
function parseRelativeAge(v: string): number | null {
  const m = /^(\d+)\s*([dwmy])$/i.exec(v.trim());
  if (!m) return null;
  const n = Number.parseInt(m[1]!, 10);
  if (!Number.isFinite(n) || n < 0) return null;
  const unit = m[2]!.toLowerCase();
  const day = 86_400_000;
  switch (unit) {
    case "d":
      return n * day;
    case "w":
      return n * 7 * day;
    case "m":
      return n * 30 * day; // calendar-month approximation
    case "y":
      return n * 365 * day;
    default:
      return null;
  }
}

/** Parse `5M` / `>5M` / `<1G` / `1024` → `{ op, bytes }`. */
interface SizeSpec {
  op: ">" | "<" | "=";
  bytes: number;
}
function parseSize(v: string): SizeSpec | null {
  const m = /^([<>])?\s*(\d+(?:\.\d+)?)\s*([kmgKMG]?)$/.exec(v.trim());
  if (!m) return null;
  const op = (m[1] as ">" | "<" | undefined) ?? "=";
  const n = Number.parseFloat(m[2]!);
  if (!Number.isFinite(n)) return null;
  const mult =
    ({ "": 1, k: 1024, m: 1024 * 1024, g: 1024 * 1024 * 1024 } as const)[
      (m[3] ?? "").toLowerCase() as "" | "k" | "m" | "g"
    ] ?? 1;
  return { op, bytes: Math.round(n * mult) };
}

function joinAddrs(addrs: { name: string | null; email: string }[] | null): string {
  if (!addrs) return "";
  return addrs
    .map((a) => `${a.name ?? ""} <${a.email}>`)
    .join(", ")
    .toLowerCase();
}

function emailBodyText(e: Email): string {
  const vals = e.bodyValues ?? {};
  const out: string[] = [];
  for (const k of Object.keys(vals)) {
    const bv = vals[k];
    if (bv && typeof bv.value === "string") out.push(bv.value);
  }
  return out.join("\n").toLowerCase();
}

// ── Evaluator: matchEmailAgainstAST ───────────────────────────────────────────

export function matchEmailAgainstAST(
  email: Email,
  ast: SearchNode,
  now: Date = new Date(),
): boolean {
  switch (ast.type) {
    case "and":
      return ast.children.every((c) => matchEmailAgainstAST(email, c, now));
    case "or":
      return ast.children.some((c) => matchEmailAgainstAST(email, c, now));
    case "not":
      return !matchEmailAgainstAST(email, ast.child, now);
    case "term":
      return matchTerm(email, ast.value);
    case "field":
      return matchField(email, ast, now);
  }
}

function matchTerm(email: Email, term: string): boolean {
  const t = term.toLowerCase();
  if (t === "") return true;
  if ((email.subject ?? "").toLowerCase().includes(t)) return true;
  if ((email.preview ?? "").toLowerCase().includes(t)) return true;
  if (joinAddrs(email.from).includes(t)) return true;
  if (joinAddrs(email.to).includes(t)) return true;
  if (joinAddrs(email.cc).includes(t)) return true;
  if (emailBodyText(email).includes(t)) return true;
  return false;
}

function matchField(email: Email, node: FieldNode, now: Date): boolean {
  const v = node.value;
  const lc = v.toLowerCase();
  switch (node.field) {
    case "from":
      return joinAddrs(email.from).includes(lc);
    case "to":
      return joinAddrs(email.to).includes(lc);
    case "cc":
      return joinAddrs(email.cc).includes(lc);
    case "bcc":
      return joinAddrs(email.bcc).includes(lc);
    case "subject":
      return (email.subject ?? "").toLowerCase().includes(lc);
    case "label": {
      const kw = labelToKeyword(v);
      return Boolean(email.keywords?.[kw]);
    }
    case "category": {
      // Category handled as a `$category-foo` keyword convention.
      return Boolean(email.keywords?.[`$category-${lc.replace(/\s+/g, "-")}`]);
    }
    case "filename": {
      const atts = email.attachments ?? [];
      return atts.some((a) => (a.name ?? "").toLowerCase().includes(lc));
    }
    case "list": {
      // Match `List-Id` / `List-Post` if present in raw header copy.
      // We scan bodyStructure?.headers indirectly — fall back to from-domain.
      return joinAddrs(email.from).includes(lc);
    }
    case "has": {
      if (lc === "attachment") return email.hasAttachment === true;
      if (lc === "link") return /https?:\/\//i.test(emailBodyText(email));
      return false;
    }
    case "is": {
      switch (lc) {
        case "unread":
          return !email.keywords?.$seen;
        case "read":
          return Boolean(email.keywords?.$seen);
        case "starred":
          return Boolean(email.keywords?.$flagged);
        case "important":
          return Boolean(email.keywords?.$important);
        default:
          return false;
      }
    }
    case "before": {
      const iso = normaliseDate(v);
      if (!iso || !email.receivedAt) return false;
      return Date.parse(email.receivedAt) < Date.parse(`${iso}T00:00:00Z`);
    }
    case "after": {
      const iso = normaliseDate(v);
      if (!iso || !email.receivedAt) return false;
      return Date.parse(email.receivedAt) >= Date.parse(`${iso}T00:00:00Z`);
    }
    case "older_than": {
      const ms = parseRelativeAge(v);
      if (ms === null || !email.receivedAt) return false;
      return now.getTime() - Date.parse(email.receivedAt) > ms;
    }
    case "newer_than": {
      const ms = parseRelativeAge(v);
      if (ms === null || !email.receivedAt) return false;
      return now.getTime() - Date.parse(email.receivedAt) <= ms;
    }
    case "size": {
      const spec = parseSize(v);
      if (!spec) return false;
      if (spec.op === ">") return email.size > spec.bytes;
      if (spec.op === "<") return email.size < spec.bytes;
      return email.size === spec.bytes;
    }
  }
}

// ── JMAP filter compiler ──────────────────────────────────────────────────────

/** RFC 8620 §5.5 condition leaf — kept as a wide record so callers don't
 *  need to import `EmailQueryCondition` from `@bastionarymail/core`. The
 *  shape is structurally identical. */
export interface JmapFilterCondition {
  inMailbox?: string;
  inMailboxOtherThan?: string[];
  before?: string;
  after?: string;
  minSize?: number;
  maxSize?: number;
  allInThreadHaveKeyword?: string;
  someInThreadHaveKeyword?: string;
  noneInThreadHaveKeyword?: string;
  hasKeyword?: string;
  notKeyword?: string;
  hasAttachment?: boolean;
  text?: string;
  from?: string;
  to?: string;
  cc?: string;
  bcc?: string;
  subject?: string;
  body?: string;
  header?: [string, string];
  sentBefore?: string;
  sentAfter?: string;
}

export interface JmapFilterOperator {
  operator: "AND" | "OR" | "NOT";
  conditions: Array<JmapFilter>;
}

export type JmapFilter = JmapFilterCondition | JmapFilterOperator;

function utcDayStart(iso: string): string {
  return `${iso}T00:00:00Z`;
}
function utcDayEnd(iso: string): string {
  return `${iso}T23:59:59Z`;
}

function relativeIso(ms: number, now: Date): string {
  return new Date(now.getTime() - ms).toISOString();
}

function fieldNodeToJmap(n: FieldNode, now: Date): JmapFilter | null {
  const v = n.value;
  switch (n.field) {
    case "from":
      return { from: v };
    case "to":
      return { to: v };
    case "cc":
      return { cc: v };
    case "bcc":
      return { bcc: v };
    case "subject":
      return { subject: v };
    case "label":
      return { hasKeyword: labelToKeyword(v) };
    case "category":
      return { hasKeyword: `$category-${v.toLowerCase().replace(/\s+/g, "-")}` };
    case "filename":
      return { header: ["Content-Disposition", v] };
    case "list":
      return { header: ["List-Id", v] };
    case "has":
      if (v.toLowerCase() === "attachment") return { hasAttachment: true };
      if (v.toLowerCase() === "link") return { body: "http" };
      return null;
    case "is": {
      switch (v.toLowerCase()) {
        case "unread":
          return { notKeyword: "$seen" };
        case "read":
          return { hasKeyword: "$seen" };
        case "starred":
          return { hasKeyword: "$flagged" };
        case "important":
          return { hasKeyword: "$important" };
        default:
          return null;
      }
    }
    case "before": {
      const iso = normaliseDate(v);
      return iso ? { before: utcDayStart(iso) } : null;
    }
    case "after": {
      const iso = normaliseDate(v);
      return iso ? { after: utcDayStart(iso) } : null;
    }
    case "older_than": {
      const ms = parseRelativeAge(v);
      return ms === null ? null : { before: relativeIso(ms, now) };
    }
    case "newer_than": {
      const ms = parseRelativeAge(v);
      return ms === null ? null : { after: relativeIso(ms, now) };
    }
    case "size": {
      const spec = parseSize(v);
      if (!spec) return null;
      if (spec.op === ">") return { minSize: spec.bytes };
      if (spec.op === "<") return { maxSize: spec.bytes };
      // Equality emulated by clamping both sides.
      return { operator: "AND", conditions: [{ minSize: spec.bytes }, { maxSize: spec.bytes }] };
    }
  }
}

export function astToJmapFilter(ast: SearchNode, now: Date = new Date()): JmapFilter {
  switch (ast.type) {
    case "term": {
      // `body`, `from`, `to`, `subject` are matched via `text:` (RFC 8621).
      if (ast.value === "") return { operator: "AND", conditions: [] };
      return { text: ast.value };
    }
    case "field": {
      const f = fieldNodeToJmap(ast, now);
      return f ?? { operator: "AND", conditions: [] };
    }
    case "not":
      return { operator: "NOT", conditions: [astToJmapFilter(ast.child, now)] };
    case "and": {
      const kids = ast.children.map((c) => astToJmapFilter(c, now)).filter(nonEmptyFilter);
      if (kids.length === 0) return { operator: "AND", conditions: [] };
      if (kids.length === 1) return kids[0]!;
      return { operator: "AND", conditions: kids };
    }
    case "or": {
      const kids = ast.children.map((c) => astToJmapFilter(c, now)).filter(nonEmptyFilter);
      if (kids.length === 0) return { operator: "AND", conditions: [] };
      if (kids.length === 1) return kids[0]!;
      return { operator: "OR", conditions: kids };
    }
  }
}

function nonEmptyFilter(f: JmapFilter): boolean {
  if ("operator" in f) return f.conditions.length > 0;
  return Object.keys(f).length > 0;
}

// ── Smoke / type-check (no runtime test deps) ─────────────────────────────────

if (typeof window === "undefined" && process.env.NODE_ENV === "test") {
  // Pure compile-time exercise of the public surface — no assertions, no I/O.
  const parsed: ParsedQuery = parseSearchQuery(
    'from:alice@example.com (subject:"hello world" OR subject:"hi") -is:unread has:attachment older_than:7d size:>5M',
  );
  const _round: string = serializeSearchAST(parsed.ast);
  const _jmap: JmapFilter = astToJmapFilter(parsed.ast);
  const _stub: Email = {
    id: "x",
    blobId: "x",
    threadId: "x",
    mailboxIds: {},
    keywords: {},
    size: 0,
    receivedAt: new Date().toISOString(),
    messageId: null,
    inReplyTo: null,
    references: null,
    sender: null,
    from: null,
    to: null,
    cc: null,
    bcc: null,
    replyTo: null,
    subject: null,
    sentAt: null,
    preview: null,
    hasAttachment: false,
    bodyStructure: null,
    textBody: null,
    htmlBody: null,
    attachments: null,
    bodyValues: {},
  };
  const _hit: boolean = matchEmailAgainstAST(_stub, parsed.ast);
  void _round;
  void _jmap;
  void _hit;
}

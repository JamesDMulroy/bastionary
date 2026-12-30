// Sieve (RFC 5228 subset) parser + evaluator — the delivery-time rule engine.
//
// The web client authors mail rules, compiles them to a Sieve script
// (apps/web/src/lib/mail/rules.ts ruleToSieve) and installs the script over
// ManageSieve (manageSieveServer.mjs). At inbound delivery, deliver.mjs runs
// the recipient account's ACTIVE script through evaluateSieve() so stored
// rules genuinely take effect (fileinto/flags/discard) instead of being
// stored-but-not-applied. Pure + dependency-free (node builtins only; the one
// third-party dep in the server is `tldts`, used solely for DMARC org-domain
// resolution in src/deliverability/dmarc.mjs).
//
// Dialect note: our generator emits the match-type tag AFTER the header-name
// string (`address :all "From" :contains "x"`); standard Sieve puts tags
// before the strings (`address :all :contains "From" "x"`). The parser
// accepts both by collecting tags and strings independently: the first
// string is the header name, the second is the match value.

// ── Tokenizer ─────────────────────────────────────────────────────────────────

/** Token: { type: "atom"|"tag"|"string"|"punct", value } — comments dropped. */
function tokenize(script) {
  const tokens = [];
  const src = String(script ?? "");
  let i = 0;
  while (i < src.length) {
    const ch = src[i];
    if (ch === "#") {
      // Comment to end of line.
      while (i < src.length && src[i] !== "\n") i++;
      continue;
    }
    if (/\s/.test(ch)) {
      i++;
      continue;
    }
    if (ch === '"') {
      // Quoted string with RFC 5228 escaping (\\ and \").
      let out = "";
      i++;
      while (i < src.length && src[i] !== '"') {
        if (src[i] === "\\" && i + 1 < src.length) {
          out += src[i + 1];
          i += 2;
        } else {
          out += src[i];
          i++;
        }
      }
      if (i >= src.length) throw new Error("sieve parse error: unterminated string");
      i++; // closing quote
      tokens.push({ type: "string", value: out });
      continue;
    }
    if ("(){};,[]".includes(ch)) {
      tokens.push({ type: "punct", value: ch });
      i++;
      continue;
    }
    if (ch === ":") {
      let j = i + 1;
      while (j < src.length && /[A-Za-z0-9_]/.test(src[j])) j++;
      tokens.push({ type: "tag", value: src.slice(i + 1, j).toLowerCase() });
      i = j;
      continue;
    }
    // Bare atom (keyword or number).
    let j = i;
    while (j < src.length && !/[\s(){};,\[\]"#:]/.test(src[j])) j++;
    if (j === i) throw new Error(`sieve parse error: unexpected character '${ch}'`);
    tokens.push({ type: "atom", value: src.slice(i, j) });
    i = j;
  }
  return tokens;
}

// ── Parser ────────────────────────────────────────────────────────────────────

class TokenStream {
  constructor(tokens) {
    this.tokens = tokens;
    this.pos = 0;
  }
  peek() {
    return this.tokens[this.pos] ?? null;
  }
  next() {
    const t = this.tokens[this.pos];
    if (!t) throw new Error("sieve parse error: unexpected end of script");
    this.pos++;
    return t;
  }
  atEnd() {
    return this.pos >= this.tokens.length;
  }
  expectPunct(value) {
    const t = this.next();
    if (t.type !== "punct" || t.value !== value) {
      throw new Error(`sieve parse error: expected '${value}', got '${t.value}'`);
    }
    return t;
  }
}

/** Skip a bracketed string-list: [ "a", "b" ] (used by `require`). */
function skipStringList(ts) {
  ts.expectPunct("[");
  for (;;) {
    const t = ts.next();
    if (t.type === "punct" && t.value === "]") return;
  }
}

const MATCH_TAGS = new Set(["contains", "is", "matches"]);

/**
 * Parse one test. Collects tags and strings independently so both our
 * generator's order and the standard order parse to the same tree.
 */
function parseTest(ts) {
  const t = ts.next();
  if (t.type !== "atom") throw new Error(`sieve parse error: expected test, got '${t.value}'`);
  const name = t.value.toLowerCase();

  if (name === "allof" || name === "anyof") {
    ts.expectPunct("(");
    const tests = [];
    if (ts.peek()?.type === "punct" && ts.peek().value === ")") {
      ts.next();
    } else {
      for (;;) {
        tests.push(parseTest(ts));
        const sep = ts.next();
        if (sep.type === "punct" && sep.value === ")") break;
        if (!(sep.type === "punct" && sep.value === ",")) {
          throw new Error(`sieve parse error: expected ',' or ')' in ${name}`);
        }
      }
    }
    return { type: name, tests };
  }
  if (name === "not") {
    return { type: "not", test: parseTest(ts) };
  }
  if (name === "true" || name === "false") {
    return { type: name };
  }
  if (name === "address" || name === "header" || name === "size") {
    // Consume this test's arguments: tags, strings, and bare numbers, until we
    // hit something that ends the test (`{`, `,`, `)`), or a new test atom.
    const tags = [];
    const strings = [];
    const numbers = [];
    for (;;) {
      const p = ts.peek();
      if (!p) break;
      if (p.type === "punct") break; // `{`, `,`, `)` all end the argument run
      if (p.type === "tag") {
        tags.push(ts.next().value);
        continue;
      }
      if (p.type === "string") {
        strings.push(ts.next().value);
        continue;
      }
      if (p.type === "atom" && /^\d+$/.test(p.value)) {
        numbers.push(Number(ts.next().value));
        continue;
      }
      break; // a new test atom — not ours
    }
    if (name === "size") {
      const bytes = numbers.length
        ? numbers[0]
        : Number((strings[strings.length - 1] ?? "").replace(/[^\d]/g, ""));
      if (!Number.isFinite(bytes)) throw new Error("sieve parse error: size test needs a byte count");
      return { type: "size", over: !tags.includes("under"), bytes };
    }
    if (strings.length < 2) {
      throw new Error(`sieve parse error: ${name} test needs a header name and a value`);
    }
    const matchType = tags.find((x) => MATCH_TAGS.has(x)) ?? "contains";
    return { type: name, headerName: strings[0], matchType, value: strings[1] };
  }
  throw new Error(`sieve parse error: unknown test '${name}'`);
}

const FLAG_ACTIONS = new Set(["setflag", "addflag", "removeflag"]);
const KNOWN_ACTIONS = new Set(["fileinto", "discard", "stop", "redirect", "keep", ...FLAG_ACTIONS]);

/** Parse the `{ action; action; }` block following a test. */
function parseActions(ts) {
  ts.expectPunct("{");
  const actions = [];
  for (;;) {
    const t = ts.next();
    if (t.type === "punct" && t.value === "}") break;
    if (t.type === "punct" && t.value === ";") continue;
    if (t.type !== "atom") throw new Error(`sieve parse error: expected action, got '${t.value}'`);
    const name = t.value.toLowerCase();
    // Consume this action's arguments up to the terminating ';' (or '}').
    const args = [];
    while (ts.peek() && !(ts.peek().type === "punct" && (ts.peek().value === ";" || ts.peek().value === "}"))) {
      args.push(ts.next());
    }
    if (ts.peek()?.type === "punct" && ts.peek().value === ";") ts.next();
    if (!KNOWN_ACTIONS.has(name)) continue; // unknown actions skipped without error
    const firstString = args.find((a) => a.type === "string")?.value;
    if (name === "fileinto") {
      if (firstString === undefined) throw new Error("sieve parse error: fileinto needs a mailbox");
      actions.push({ kind: "fileinto", mailboxId: firstString });
    } else if (FLAG_ACTIONS.has(name)) {
      if (firstString === undefined) throw new Error(`sieve parse error: ${name} needs a flag`);
      actions.push({ kind: name, flag: firstString });
    } else if (name === "redirect") {
      if (firstString === undefined) throw new Error("sieve parse error: redirect needs an address");
      actions.push({ kind: "redirect", to: firstString });
    } else if (name === "discard" || name === "stop" || name === "keep") {
      actions.push({ kind: name });
    }
  }
  return actions;
}

/**
 * Parse a full script into ordered `{ test, actions }` blocks.
 * `require [...]` lines are validated + ignored; comments are dropped by the
 * tokenizer. Throws on malformed input (PUTSCRIPT uses this as its compile check).
 */
export function parseSieve(script) {
  const ts = new TokenStream(tokenize(script));
  const blocks = [];
  while (!ts.atEnd()) {
    const t = ts.next();
    if (t.type === "punct" && t.value === ";") continue;
    if (t.type !== "atom") throw new Error(`sieve parse error: unexpected '${t.value}'`);
    const kw = t.value.toLowerCase();
    if (kw === "require") {
      const p = ts.peek();
      if (p?.type === "punct" && p.value === "[") skipStringList(ts);
      else if (p?.type === "string") ts.next();
      else throw new Error("sieve parse error: require needs a capability list");
      if (ts.peek()?.type === "punct" && ts.peek().value === ";") ts.next();
      continue;
    }
    if (kw === "if") {
      const test = parseTest(ts);
      const actions = parseActions(ts);
      blocks.push({ test, actions });
      // Tolerate elsif/else chains by treating them as independent blocks with
      // a false test (our generator never emits them; do not misfile mail).
      while (ts.peek()?.type === "atom" && /^(elsif|else)$/i.test(ts.peek().value)) {
        const branch = ts.next().value.toLowerCase();
        if (branch === "elsif") parseTest(ts);
        parseActions(ts);
      }
      continue;
    }
    if (kw === "stop" || kw === "keep" || kw === "discard") {
      // Top-level unconditional action — treat as an always-true block.
      if (ts.peek()?.type === "punct" && ts.peek().value === ";") ts.next();
      blocks.push({ test: { type: "true" }, actions: [{ kind: kw }] });
      continue;
    }
    throw new Error(`sieve parse error: unexpected command '${kw}'`);
  }
  return blocks;
}

/**
 * Validate a user-installable Sieve script. Redirect is intentionally denied:
 * this server has no verified-forward-destination registry, so accepting it
 * would let a stolen mailbox session install persistent mail exfiltration.
 */
export function validateInstallableSieve(script) {
  const blocks = parseSieve(script);
  for (const block of blocks) {
    if (block.actions.some((action) => action.kind === "redirect")) {
      throw new Error("sieve redirect requires a verified destination");
    }
  }
  return blocks;
}

// ── Evaluator ─────────────────────────────────────────────────────────────────

/** Map an IMAP flag name to its JMAP keyword (exported for tests). */
export function jmapKeywordForFlag(flag) {
  const f = String(flag ?? "");
  if (f.startsWith("$")) return f;
  const bare = f.replace(/^\\+/, "").toLowerCase();
  if (["seen", "flagged", "answered", "draft"].includes(bare) && /^\\/.test(f)) {
    return `$${bare}`;
  }
  return f;
}

function addressHaystack(list) {
  const out = [];
  for (const a of Array.isArray(list) ? list : []) {
    if (!a || typeof a !== "object") continue;
    if (a.email) out.push(String(a.email));
    if (a.name && a.email) out.push(`${a.name} <${a.email}>`);
    else if (a.name) out.push(String(a.name));
  }
  return out;
}

// Glob match: * = any run, ? = one character, everything else literal.
// Two pointers and one saved star position: at most |text| x |pattern| steps,
// so a script such as "*a*a*a*b" cannot stall delivery the way a regex can.
export function globMatch(text, pattern) {
  let t = 0;
  let p = 0;
  let star = -1;
  let mark = 0;
  while (t < text.length) {
    // Check * first: a literal * in the text must not consume the wildcard.
    if (p < pattern.length && pattern[p] === "*") {
      star = p++;
      mark = t;
    } else if (p < pattern.length && (pattern[p] === "?" || pattern[p] === text[t])) {
      t++;
      p++;
    } else if (star !== -1) {
      p = star + 1;
      t = ++mark;
    } else {
      return false;
    }
  }
  while (p < pattern.length && pattern[p] === "*") p++;
  return p === pattern.length;
}

function matches(haystacks, matchType, value) {
  const needle = String(value ?? "").toLowerCase();
  for (const h of haystacks) {
    const hay = String(h ?? "").toLowerCase();
    if (matchType === "is") {
      if (hay === needle) return true;
    } else if (matchType === "matches") {
      if (globMatch(hay, needle)) return true;
    } else if (hay.includes(needle)) {
      return true;
    }
  }
  return false;
}

function headerValues(message, headerName) {
  const name = String(headerName ?? "").toLowerCase();
  if (name === "from") return addressHaystack(message?.from);
  if (name === "to") return addressHaystack(message?.to);
  if (name === "cc") return addressHaystack(message?.cc);
  if (name === "subject") return message?.subject != null ? [message.subject] : [];
  try {
    const v = typeof message?.header === "function" ? message.header(name) : null;
    return v != null ? [String(v)] : [];
  } catch {
    return [];
  }
}

function evalTest(test, message) {
  switch (test.type) {
    case "true":
      return true;
    case "false":
      return false;
    case "allof":
      return test.tests.every((t) => evalTest(t, message));
    case "anyof":
      return test.tests.some((t) => evalTest(t, message));
    case "not":
      return !evalTest(test.test, message);
    case "size":
      return typeof message?.size === "number" && test.over
        ? message.size > test.bytes
        : typeof message?.size === "number" && !test.over
          ? message.size < test.bytes
          : false;
    case "address":
    case "header":
      return matches(headerValues(message, test.headerName), test.matchType, test.value);
    default:
      return false;
  }
}

/**
 * Evaluate a script against one message.
 * Returns { fileinto, addKeywords, removeKeywords, discard, redirects, matched }.
 * Never throws for a script parseSieve accepted — evaluation guards message-shape
 * surprises by treating them as non-matches (a rule engine must not lose mail).
 */
export function evaluateSieve(script, message) {
  const result = {
    fileinto: [],
    addKeywords: [],
    removeKeywords: [],
    discard: false,
    redirects: [],
    matched: false,
  };
  const blocks = parseSieve(script);
  for (const block of blocks) {
    let hit = false;
    try {
      hit = evalTest(block.test, message);
    } catch {
      hit = false;
    }
    if (!hit) continue;
    result.matched = true;
    let stop = false;
    for (const action of block.actions) {
      switch (action.kind) {
        case "fileinto":
          if (!result.fileinto.includes(action.mailboxId)) result.fileinto.push(action.mailboxId);
          break;
        case "setflag":
        case "addflag": {
          const kw = jmapKeywordForFlag(action.flag);
          if (!result.addKeywords.includes(kw)) result.addKeywords.push(kw);
          break;
        }
        case "removeflag": {
          const kw = jmapKeywordForFlag(action.flag);
          if (!result.removeKeywords.includes(kw)) result.removeKeywords.push(kw);
          break;
        }
        case "discard":
          result.discard = true;
          break;
        case "redirect":
          if (!result.redirects.includes(action.to)) result.redirects.push(action.to);
          break;
        case "keep":
          result.discard = false;
          break;
        case "stop":
          stop = true;
          break;
      }
    }
    if (stop) break;
  }
  return result;
}

// apps/web/src/lib/mail/threading.ts
//
// IMAP/JMAP threading reconciliation — RFC 5256 (SORT + THREAD extensions),
// covering both the REFERENCES algorithm (§4.1) and the simpler
// ORDEREDSUBJECT algorithm (§4.2), plus a primary/fallback merge so
// orphaned messages with no References chain still join their subject
// thread (matching conventional mail-client behaviour).
//
// Header parsing follows RFC 5322 §3.6.4 for Message-ID / In-Reply-To /
// References, and RFC 5256 §2.1 for subject normalisation (strip leading
// Re:/Fwd:/Fw:/[list-tag] prefixes and collapse whitespace before
// comparison).
//
// Pure TS, no new deps. Created 2026-05-03.

export interface ThreadCandidate {
  messageId: string;
  references: string[];
  subject: string;
  date: string;
  /** Internal identifier (DB row, JMAP id) so callers can map back. */
  replyToInternalId?: string;
}

/**
 * Pull the Message-ID header, stripping the angle brackets RFC 5322
 * requires around the addr-spec. Header lookup is case-insensitive.
 * Returns null if absent or malformed.
 */
export function extractMessageId(headers: Record<string, string>): string | null {
  const raw = lookupHeader(headers, "message-id");
  if (!raw) return null;
  const trimmed = raw.trim();
  const inner = stripAngleBrackets(trimmed);
  return inner.length > 0 ? inner : null;
}

/**
 * Union of References + In-Reply-To header tokens (RFC 5322 §3.6.4).
 * In-Reply-To MAY contain multiple message ids historically, so we parse
 * both with the same tokenizer and de-duplicate while preserving order.
 */
export function extractReferences(headers: Record<string, string>): string[] {
  const refs = parseMsgIdList(lookupHeader(headers, "references") ?? "");
  const inReplyTo = parseMsgIdList(lookupHeader(headers, "in-reply-to") ?? "");
  const seen = new Set<string>();
  const out: string[] = [];
  for (const id of [...refs, ...inReplyTo]) {
    if (seen.has(id)) continue;
    seen.add(id);
    out.push(id);
  }
  return out;
}

/**
 * RFC 5256 §2.1 base subject extraction. Strip leading Re:/Fwd:/Fw: and
 * bracketed list tags repeatedly (case-insensitive, allowing internal
 * whitespace and the optional `[fwd: ...]` form) and collapse all internal
 * whitespace runs to single spaces. Returns lowercased so threading
 * comparison is case-insensitive.
 */
export function normalizeSubjectForThreading(subject: string): string {
  let s = (subject ?? "").replace(/\s+/g, " ").trim();
  // Repeatedly strip leading prefixes until none match — handles
  // "Re: Fwd: Re: Hello" → "Hello".
  // RFC 5256 §2.1 also collapses trailing "(fwd)" markers.
  let changed = true;
  while (changed) {
    changed = false;
    const prefixed = s.replace(/^(re|fwd?|fw)\s*(\[[^\]]*\])?\s*:\s*/i, "");
    if (prefixed !== s) {
      s = prefixed;
      changed = true;
    }
    // A complete forward wrapper carries the subject, unlike a list tag.
    const forward = /^\[fwd\s*:\s*/i.exec(s);
    if (forward && s.endsWith("]")) {
      let depth = 1;
      let close = forward[0].length;
      for (; close < s.length; close++) {
        if (s[close] === "[") depth++;
        else if (s[close] === "]" && --depth === 0) break;
      }
      if (close === s.length - 1) {
        s = s.slice(forward[0].length, close).trim();
        changed = true;
        continue;
      }
    }
    const listTag = s.replace(/^\[[^\]]+\]\s*/, "");
    if (listTag !== s) {
      s = listTag;
      changed = true;
    }
    const trailingFwd = s.replace(/\s*\(fwd\)\s*$/i, "");
    if (trailingFwd !== s) {
      s = trailingFwd;
      changed = true;
    }
  }
  return s.toLowerCase().trim();
}

/**
 * RFC 5256 §4.1 REFERENCES threading. Build a forest of messages by linking
 * each message to its parent (the last id in its References chain that
 * exists in the input set, falling back to In-Reply-To, then to no
 * parent → root). The resulting threadId is the root's Message-ID. Returns
 * a map keyed by threadId → messageIds in input order. Messages whose
 * Message-ID is missing or empty are skipped.
 */
export function threadByReferences(messages: ThreadCandidate[]): Map<string, string[]> {
  const byId = new Map<string, ThreadCandidate>();
  for (const m of messages) {
    if (m.messageId) byId.set(m.messageId, m);
  }
  const parentOf = new Map<string, string | null>();
  for (const m of messages) {
    if (!m.messageId) continue;
    let parent: string | null = null;
    // Walk the References list right-to-left so the most recent ancestor
    // present in the input becomes the parent — matches RFC 5256 §4.1
    // step "link parent to child via the References chain".
    for (let i = m.references.length - 1; i >= 0; i--) {
      const ref = m.references[i];
      if (byId.has(ref) && ref !== m.messageId) {
        parent = ref;
        break;
      }
    }
    parentOf.set(m.messageId, parent);
  }
  // Walk each message up the parent chain to find its root.
  const rootOf = new Map<string, string>();
  function findRoot(id: string, seen: Set<string>): string {
    if (rootOf.has(id)) return rootOf.get(id)!;
    if (seen.has(id)) return id; // cycle break — own root
    seen.add(id);
    const parent = parentOf.get(id);
    const root = parent ? findRoot(parent, seen) : id;
    rootOf.set(id, root);
    return root;
  }
  const out = new Map<string, string[]>();
  for (const m of messages) {
    if (!m.messageId) continue;
    const root = findRoot(m.messageId, new Set());
    const list = out.get(root) ?? [];
    list.push(m.messageId);
    out.set(root, list);
  }
  return out;
}

/**
 * RFC 5256 §4.2 ORDEREDSUBJECT threading. Group messages by their normalised
 * subject and order each group by date ascending. Returns a map keyed by
 * the (lower-cased, prefix-stripped) subject → messageIds in date order.
 * Empty subjects collapse to the literal key "" (one bucket per
 * RFC 5256 — empty subjects all thread together).
 */
export function threadByOrderedSubject(messages: ThreadCandidate[]): Map<string, string[]> {
  const groups = new Map<string, ThreadCandidate[]>();
  for (const m of messages) {
    if (!m.messageId) continue;
    const key = normalizeSubjectForThreading(m.subject);
    const list = groups.get(key) ?? [];
    list.push(m);
    groups.set(key, list);
  }
  const out = new Map<string, string[]>();
  for (const [key, list] of groups) {
    list.sort((a, b) => parseDate(a.date) - parseDate(b.date));
    out.set(
      key,
      list.map((m) => m.messageId),
    );
  }
  return out;
}

/**
 * Hybrid: References-primary, subject-fallback. Messages with no parent
 * Message-ID present in the input set fall back to subject grouping so a
 * truncated thread head (common when only the latest reply landed in the
 * mailbox) still merges with siblings sharing the same base subject.
 *
 * Algorithm: run REFERENCES first; for each thread containing only orphans
 * (single-message threads whose root has neither references nor an
 * in-reply-to-resolvable parent), look up the subject group and fold the
 * orphan into the earliest existing thread that shares its base subject.
 * Returns the consolidated map keyed by root Message-ID.
 */
export function mergeReferencesAndSubjectThreading(
  messages: ThreadCandidate[],
): Map<string, string[]> {
  const refThreads = threadByReferences(messages);
  const byId = new Map<string, ThreadCandidate>();
  for (const m of messages) {
    if (m.messageId) byId.set(m.messageId, m);
  }
  // Build subject → earliest-rooted thread map for fallback lookup.
  const subjectToRoot = new Map<string, { root: string; date: number }>();
  for (const [root] of refThreads) {
    const rootMsg = byId.get(root);
    if (!rootMsg) continue;
    const subj = normalizeSubjectForThreading(rootMsg.subject);
    if (!subj) continue;
    const date = parseDate(rootMsg.date);
    const existing = subjectToRoot.get(subj);
    if (!existing || date < existing.date) {
      subjectToRoot.set(subj, { root, date });
    }
  }
  const merged = new Map<string, string[]>();
  for (const [root, ids] of refThreads) {
    const rootMsg = byId.get(root);
    const isOrphan = ids.length === 1 && (!rootMsg || rootMsg.references.length === 0);
    if (isOrphan && rootMsg) {
      const subj = normalizeSubjectForThreading(rootMsg.subject);
      const target = subj ? subjectToRoot.get(subj) : undefined;
      if (target && target.root !== root) {
        const list = merged.get(target.root) ?? [];
        list.push(...ids);
        merged.set(target.root, list);
        continue;
      }
    }
    const list = merged.get(root) ?? [];
    list.push(...ids);
    merged.set(root, list);
  }
  return merged;
}

// ── Internal helpers ─────────────────────────────────────────────────

function lookupHeader(headers: Record<string, string>, name: string): string | undefined {
  const lower = name.toLowerCase();
  for (const [k, v] of Object.entries(headers)) {
    if (k.toLowerCase() === lower) return v;
  }
  return undefined;
}

function stripAngleBrackets(s: string): string {
  const m = s.match(/<([^>]+)>/);
  if (m) return m[1].trim();
  return s.trim();
}

/**
 * RFC 5322 §3.6.4 msg-id list: any number of `<addr-spec>` tokens, optionally
 * separated by whitespace, comments, or commas (legacy clients). We tolerate
 * all of them and return the bracket-stripped ids in order.
 */
function parseMsgIdList(raw: string): string[] {
  const out: string[] = [];
  const re = /<([^>]+)>/g;
  let match: RegExpExecArray | null;
  // biome-ignore lint/suspicious/noAssignInExpressions: regex exec loop
  while ((match = re.exec(raw)) !== null) {
    const id = match[1].trim();
    if (id) out.push(id);
  }
  return out;
}

function parseDate(d: string): number {
  const t = Date.parse(d);
  return Number.isFinite(t) ? t : 0;
}

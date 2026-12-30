// JWZ-lite email threading — pure, dependency-free, deterministic.
//
// Two emails belong to the same thread when one's Message-ID appears in the
// other's In-Reply-To or References. We compute connected components with
// union-find and label each component by the lexicographically smallest member
// email id, so thread ids are stable regardless of input order. Algorithmic +
// correctness-critical → hand-authored (not code-gen).

/**
 * @typedef {Object} ThreadableEmail
 * @property {string} id                 internal email id
 * @property {string|null} messageId     RFC Message-ID
 * @property {string|null} inReplyTo      RFC In-Reply-To (a message-id)
 * @property {string[]} references        RFC References (message-ids)
 */

/**
 * Assign each email to a thread id (the smallest email.id in its component).
 * Pure: does not mutate input. Empty input → empty Map.
 * @param {ThreadableEmail[]} emails
 * @returns {Map<string, string>} email.id -> threadId
 */
export function assignThreads(emails) {
  const parent = new Map(); // email.id -> parent email.id (union-find forest)

  const find = (x) => {
    let root = x;
    while (parent.get(root) !== root) root = parent.get(root);
    // path compression
    while (parent.get(x) !== root) {
      const next = parent.get(x);
      parent.set(x, root);
      x = next;
    }
    return root;
  };

  const union = (a, b) => {
    const ra = find(a);
    const rb = find(b);
    if (ra === rb) return;
    // keep the lexicographically smaller id as the root → deterministic label
    if (ra < rb) parent.set(rb, ra);
    else parent.set(ra, rb);
  };

  // Every email is its own set to start.
  for (const e of emails) parent.set(e.id, e.id);

  // Index: Message-ID -> email.id (last writer wins on dup message-ids).
  const byMessageId = new Map();
  for (const e of emails) {
    if (e.messageId) byMessageId.set(e.messageId, e.id);
  }

  // Union each email with the emails its headers reference (when resolvable).
  for (const e of emails) {
    const links = [];
    if (e.inReplyTo) links.push(e.inReplyTo);
    if (Array.isArray(e.references)) links.push(...e.references);
    for (const mid of links) {
      const target = byMessageId.get(mid);
      if (target !== undefined && target !== e.id) union(e.id, target);
    }
  }

  const result = new Map();
  for (const e of emails) result.set(e.id, find(e.id));
  return result;
}

// Email/query filter + sort evaluation (RFC 8621 §4.4) — pure, deterministic.
//
// Evaluates a JMAP FilterCondition / FilterOperator tree + a sort spec against
// in-memory email records, returning the ordered id window { ids, total, position }.
// The SQLite store can push simple filters to SQL later; this is the reference
// semantics (and what unit tests + a memory store use). Pure, no I/O.

/**
 * @typedef {Object} QueryEmail
 * @property {string} id
 * @property {string[]} mailboxIds
 * @property {string[]} keywords
 * @property {{email:string,name?:string}[]} from
 * @property {{email:string,name?:string}[]} to
 * @property {string|null} subject
 * @property {string} preview     display preview text (lowercased at search time)
 * @property {number} receivedAt  epoch seconds
 * @property {number} sentAt      epoch seconds
 * @property {number} size
 * @property {boolean} hasAttachment
 */

const lc = (s) => (typeof s === "string" ? s.toLowerCase() : "");
const addrText = (arr) =>
  (Array.isArray(arr) ? arr : []).map((a) => `${lc(a.name)} ${lc(a.email)}`).join(" ");

function matchesCondition(email, c) {
  if (c.inMailbox !== undefined && !email.mailboxIds.includes(c.inMailbox)) return false;
  if (Array.isArray(c.inMailboxOtherThan) && email.mailboxIds.every((m) => c.inMailboxOtherThan.includes(m)))
    return false;
  if (c.hasKeyword !== undefined && !email.keywords.includes(c.hasKeyword)) return false;
  if (c.notKeyword !== undefined && email.keywords.includes(c.notKeyword)) return false;
  if (c.before !== undefined && !(email.receivedAt < c.before)) return false;
  if (c.after !== undefined && !(email.receivedAt >= c.after)) return false;
  if (c.minSize !== undefined && !(email.size >= c.minSize)) return false;
  if (c.maxSize !== undefined && !(email.size < c.maxSize)) return false;
  if (c.hasAttachment !== undefined && email.hasAttachment !== c.hasAttachment) return false;
  if (c.from !== undefined && !addrText(email.from).includes(lc(c.from))) return false;
  if (c.to !== undefined && !addrText(email.to).includes(lc(c.to))) return false;
  if (c.subject !== undefined && !lc(email.subject).includes(lc(c.subject))) return false;
  if (c.text !== undefined) {
    const hay = `${lc(email.subject)} ${lc(email.preview)} ${addrText(email.from)} ${addrText(email.to)}`;
    if (!hay.includes(lc(c.text))) return false;
  }
  return true;
}

/** Evaluate a FilterCondition or FilterOperator (AND/OR/NOT) against an email. */
export function matchesFilter(email, filter) {
  if (!filter) return true;
  if (typeof filter.operator === "string") {
    const conds = Array.isArray(filter.conditions) ? filter.conditions : [];
    if (filter.operator === "AND") return conds.every((f) => matchesFilter(email, f));
    if (filter.operator === "OR") return conds.some((f) => matchesFilter(email, f));
    if (filter.operator === "NOT") return !conds.some((f) => matchesFilter(email, f));
    return false;
  }
  return matchesCondition(email, filter);
}

const SORTABLE = {
  receivedAt: (e) => e.receivedAt,
  sentAt: (e) => e.sentAt,
  size: (e) => e.size,
  subject: (e) => lc(e.subject),
};

/** Stable multi-key sort. `sort` = [{property, isAscending?}]. Default: receivedAt desc. */
export function sortEmails(emails, sort) {
  const spec =
    Array.isArray(sort) && sort.length > 0 ? sort : [{ property: "receivedAt", isAscending: false }];
  const copy = emails.slice();
  copy.sort((a, b) => {
    for (const s of spec) {
      const get = SORTABLE[s.property];
      if (!get) continue;
      const av = get(a);
      const bv = get(b);
      if (av < bv) return s.isAscending === false ? 1 : -1;
      if (av > bv) return s.isAscending === false ? -1 : 1;
    }
    return a.id < b.id ? -1 : a.id > b.id ? 1 : 0; // deterministic tiebreak
  });
  return copy;
}

/**
 * @param {QueryEmail[]} emails
 * @param {{filter?:object, sort?:object[], position?:number, limit?:number}} q
 * @returns {{ids:string[], total:number, position:number}}
 */
export function queryEmails(emails, q = {}) {
  const matched = emails.filter((e) => matchesFilter(e, q.filter));
  const sorted = sortEmails(matched, q.sort);
  const total = sorted.length;
  let position = Number.isInteger(q.position) && q.position > 0 ? q.position : 0;
  if (position > total) position = total;
  const limit = Number.isInteger(q.limit) && q.limit >= 0 ? q.limit : total;
  const ids = sorted.slice(position, position + limit).map((e) => e.id);
  return { ids, total, position };
}

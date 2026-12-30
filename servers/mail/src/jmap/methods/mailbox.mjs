// JMAP Mailbox read methods (RFC 8621 §2): Mailbox/get and Mailbox/query.

import { jmapError } from "../dispatch.mjs";
import { acctOf } from "../common.mjs";

export function createMailboxHandlers(store, { mailboxCounts, MAILBOX_RIGHTS }) {
  return {
    "Mailbox/get": (args, ctx) => {
      const accountId = acctOf(args, ctx);
      const all = store.listMailboxes(accountId);
      const counts = mailboxCounts(accountId);
      const wanted = args.ids == null ? all : all.filter((m) => args.ids.includes(m.id));
      const found = new Set(wanted.map((m) => m.id));
      const list = wanted.map((m) => {
        const c = counts.get(m.id) ?? { total: 0, unread: 0, threads: new Set(), unreadThreads: new Set() };
        return {
          id: m.id,
          name: m.name,
          parentId: m.parentId ?? null,
          role: m.role ?? null,
          sortOrder: m.sortOrder ?? 0,
          totalEmails: c.total,
          unreadEmails: c.unread,
          totalThreads: c.threads.size,
          unreadThreads: c.unreadThreads.size,
          isSubscribed: true,
          myRights: { ...MAILBOX_RIGHTS },
        };
      });
      const notFound = args.ids == null ? [] : args.ids.filter((id) => !found.has(id));
      return { accountId, state: store.stateOf(accountId, "Mailbox"), list, notFound };
    },

    // Query the account's mailboxes (RFC 8621 §2.3). Account-scoped via acctOf so a
    // token for account A can never enumerate account B's folders. Supports the
    // spec FilterCondition (parentId, role, hasAnyRole, isSubscribed, name) and the
    // sort keys (sortOrder, name); results are paginated with position/limit/total.
    "Mailbox/query": (args, ctx) => {
      const accountId = acctOf(args, ctx);
      const all = store.listMailboxes(accountId);

      // Bound nested AND/OR/NOT recursion so a pathologically-nested filter can't
      // cause authenticated CPU/stack exhaustion (fail-closed: over-deep -> reject).
      const MAX_FILTER_DEPTH = 20;
      const matchesMailbox = (m, filter, depth = 0) => {
        if (!filter || typeof filter !== "object") return true;
        if (typeof filter.operator === "string") {
          if (depth >= MAX_FILTER_DEPTH) throw jmapError("unsupportedFilter");
          const conds = Array.isArray(filter.conditions) ? filter.conditions : [];
          if (filter.operator === "AND") return conds.every((f) => matchesMailbox(m, f, depth + 1));
          if (filter.operator === "OR") return conds.some((f) => matchesMailbox(m, f, depth + 1));
          if (filter.operator === "NOT") return !conds.some((f) => matchesMailbox(m, f, depth + 1));
          return false;
        }
        if (filter.parentId !== undefined && (m.parentId ?? null) !== (filter.parentId ?? null)) return false;
        if (filter.role !== undefined && (m.role ?? null) !== filter.role) return false;
        if (filter.hasAnyRole !== undefined && filter.hasAnyRole !== ((m.role ?? null) != null)) return false;
        // Every mailbox is subscribed in this server (see Mailbox/get isSubscribed:true).
        if (filter.isSubscribed !== undefined && filter.isSubscribed !== true) return false;
        if (filter.name !== undefined && !String(m.name ?? "").toLowerCase().includes(String(filter.name).toLowerCase())) return false;
        return true;
      };

      const matched = all.filter((m) => matchesMailbox(m, args.filter));

      const spec = Array.isArray(args.sort) && args.sort.length ? args.sort : [{ property: "sortOrder", isAscending: true }, { property: "name", isAscending: true }];
      const sortKey = { sortOrder: (m) => m.sortOrder ?? 0, name: (m) => String(m.name ?? "").toLowerCase() };
      const sorted = matched.slice().sort((a, b) => {
        for (const s of spec) {
          const get = sortKey[s.property];
          if (!get) continue;
          const av = get(a), bv = get(b);
          if (av < bv) return s.isAscending === false ? 1 : -1;
          if (av > bv) return s.isAscending === false ? -1 : 1;
        }
        return a.id < b.id ? -1 : a.id > b.id ? 1 : 0; // deterministic tiebreak
      });

      const total = sorted.length;
      let position = Number.isInteger(args.position) && args.position > 0 ? args.position : 0;
      if (position > total) position = total;
      const limit = Number.isInteger(args.limit) && args.limit >= 0 ? args.limit : total;
      const ids = sorted.slice(position, position + limit).map((m) => m.id);

      return {
        accountId,
        queryState: store.stateOf(accountId, "Mailbox"),
        canCalculateChanges: false,
        position,
        total,
        ids,
      };
    },
  };
}

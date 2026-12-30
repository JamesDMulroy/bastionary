// apps/web/src/lib/standards/jmap.ts
//
// Open Standards Interop — JMAP draft-ietf-jmap-core / RFC 8620 thin
// wrapper. Exposes the standard JMAP method namespaces (Account /
// Mailbox / Email / Thread) as a typed surface other Bastionary apps
// can consume without coupling to our internal `@bastionary-mail/core`
// `JMAPClient` shape. The wrapper itself is built ON TOP of the core
// client, so when the server adds a new spec method we only need to
// surface it here once.
//
// This module is the public-facing standards-compliance layer:
//
//   - `Account/get`          — RFC 8620 §1.6.2 (capabilities + name)
//   - `Mailbox/get` / `query` — RFC 8621 §2 (folder enumeration)
//   - `Email/get` / `query`  — RFC 8621 §4
//   - `Thread/get`           — RFC 8621 §3
//
// The wrapper deliberately exposes IDs, accountIds and capability
// URIs verbatim — it does not mutate or re-key them — so a JMAP
// command sent through this interface remains spec-conformant.
//
// References:
//   draft-ietf-jmap-core / RFC 8620  - JMAP Core
//   RFC 8621                          - JMAP for Mail
//   RFC 8887                          - JMAP for WebSocket (related, not used here)
//
// Created 2026-05-04 to back the Open Standards Interoperability feature.

import type {
  Email,
  EmailGetOptions,
  EmailQueryOptions,
  JMAPCapabilityUri,
  JMAPClient,
  JMAPGetResponse,
  JMAPQueryResponse,
  JMAPSession,
  Mailbox,
  MailboxGetOptions,
  MailboxQueryOptions,
  Thread,
  ThreadGetOptions,
} from "@bastionary-mail/core";
import { JMAP_CORE_CAPABILITY_URI, JMAP_MAIL_CAPABILITY_URI } from "@bastionary-mail/core";

// ── Account/get projection ───────────────────────────────────────────────────

/**
 * RFC 8620 §1.6.2 — JMAP Session "accounts" object, projected to the
 * fields most callers actually need. The full record is preserved on
 * `raw` so a caller that wants e.g. `accountCapabilities` can drop
 * down without a second fetch.
 */
export interface JmapAccountSummary {
  accountId: string;
  name: string;
  isPersonal: boolean;
  isReadOnly: boolean;
  capabilities: JMAPCapabilityUri[];
  /** Full session-account record verbatim from the server. */
  raw: JMAPSession["accounts"][string];
}

/**
 * Project `Account/get`-equivalent data from the JMAP session document
 * (RFC 8620 §1.6.2 — the session itself enumerates accounts; there is
 * no separate `Account/get` method in the spec). Returns one entry per
 * account the authenticated principal can see.
 */
export function listAccounts(session: JMAPSession): JmapAccountSummary[] {
  const out: JmapAccountSummary[] = [];
  for (const [accountId, record] of Object.entries(session.accounts)) {
    out.push({
      accountId,
      name: record.name,
      isPersonal: record.isPersonal === true,
      isReadOnly: record.isReadOnly === true,
      capabilities: Object.keys(record.accountCapabilities) as JMAPCapabilityUri[],
      raw: record,
    });
  }
  return out;
}

/**
 * Resolve the primary account id for a given capability URI (defaults
 * to the JMAP-Mail capability). RFC 8620 §1.6.2 mandates the session
 * include `primaryAccounts` keyed by capability URI; we just project.
 */
export function primaryAccountId(
  session: JMAPSession,
  capability: JMAPCapabilityUri = JMAP_MAIL_CAPABILITY_URI,
): string {
  const id = session.primaryAccounts[capability];
  if (!id) {
    throw new Error(`JMAP session has no primaryAccount for capability ${capability}`);
  }
  return id;
}

/** Returns true iff the session declares the JMAP-Core capability. */
export function supportsCore(session: JMAPSession): boolean {
  return JMAP_CORE_CAPABILITY_URI in session.capabilities;
}

/** Returns true iff the session declares the JMAP-Mail capability. */
export function supportsMail(session: JMAPSession): boolean {
  return JMAP_MAIL_CAPABILITY_URI in session.capabilities;
}

// ── Standards facade over JMAPClient ────────────────────────────────────────

export interface JmapStandardsFacade {
  /** Project the active session's accounts list. */
  accounts(): JmapAccountSummary[];
  /** Resolve the primary account id for a capability. */
  primaryAccount(capability?: JMAPCapabilityUri): string;
  /** RFC 8621 §2 Mailbox/get. */
  mailboxGet(options?: MailboxGetOptions): Promise<JMAPGetResponse<Mailbox>>;
  /** RFC 8621 §2 Mailbox/query. */
  mailboxQuery(options?: MailboxQueryOptions): Promise<JMAPQueryResponse>;
  /** RFC 8621 §4 Email/get. */
  emailGet(options?: EmailGetOptions): Promise<JMAPGetResponse<Email>>;
  /** RFC 8621 §4 Email/query. */
  emailQuery(options?: EmailQueryOptions): Promise<JMAPQueryResponse>;
  /** RFC 8621 §3 Thread/get. */
  threadGet(options?: ThreadGetOptions): Promise<JMAPGetResponse<Thread>>;
  /** Underlying client, exposed for callers that need uncommon methods. */
  rawClient(): JMAPClient;
}

/**
 * Build a thin standards-aligned facade over a `JMAPClient`. The
 * facade preserves spec method names + argument shapes verbatim and
 * adds no Bastionary-specific normalization, so consumers that talk
 * JMAP elsewhere can swap our endpoint in or out without code changes.
 */
export function createJmapStandardsFacade(client: JMAPClient): JmapStandardsFacade {
  return {
    accounts: () => listAccounts(client.session),
    primaryAccount: (capability?: JMAPCapabilityUri) =>
      primaryAccountId(client.session, capability),
    mailboxGet: (options?: MailboxGetOptions) => client.mailboxGet(options ?? {}),
    mailboxQuery: (options?: MailboxQueryOptions) => client.mailboxQuery(options ?? {}),
    emailGet: (options?: EmailGetOptions) => client.emailGet(options ?? {}),
    emailQuery: (options?: EmailQueryOptions) => client.emailQuery(options ?? {}),
    threadGet: (options?: ThreadGetOptions) => client.threadGet(options ?? {}),
    rawClient: () => client,
  };
}

// ── Spec-shape filter helpers (RFC 8621 §4.4) ───────────────────────────────

/**
 * Standards-aligned `Email/query` filter shapes. Matches RFC 8621 §4.4
 * exactly. We keep the helpers as pure builders so the rest of the app
 * can compose filters without sprinkling literal field names.
 */
export interface JmapEmailFilterCondition {
  inMailbox?: string;
  inMailboxOtherThan?: string[];
  before?: string; // UTC ISO instant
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
  header?: [string, string?];
}

export type JmapEmailFilter =
  | JmapEmailFilterCondition
  | { operator: "AND" | "OR" | "NOT"; conditions: JmapEmailFilter[] };

/** Compose a logical AND of N filter conditions, collapsing single-child cases. */
export function andFilters(...conditions: JmapEmailFilter[]): JmapEmailFilter {
  if (conditions.length === 0) return {};
  if (conditions.length === 1) return conditions[0];
  return { operator: "AND", conditions };
}

/** Compose a logical OR of N filter conditions, collapsing single-child cases. */
export function orFilters(...conditions: JmapEmailFilter[]): JmapEmailFilter {
  if (conditions.length === 0) return {};
  if (conditions.length === 1) return conditions[0];
  return { operator: "OR", conditions };
}

/** Wrap a filter in a logical NOT. */
export function notFilter(condition: JmapEmailFilter): JmapEmailFilter {
  return { operator: "NOT", conditions: [condition] };
}

// ── Spec-shape sort helpers (RFC 8620 §5.5) ─────────────────────────────────

export interface JmapComparator {
  property: string;
  isAscending?: boolean;
  collation?: string;
  /** RFC 8621 §4.4.2 thread keyword sort extension hook. */
  keyword?: string;
}

/** Build a `receivedAt`-descending comparator (inbox default). */
export function receivedAtDescending(): JmapComparator[] {
  return [{ property: "receivedAt", isAscending: false }];
}

/** Build a `sentAt`-descending comparator (Sent / Drafts default). */
export function sentAtDescending(): JmapComparator[] {
  return [{ property: "sentAt", isAscending: false }];
}

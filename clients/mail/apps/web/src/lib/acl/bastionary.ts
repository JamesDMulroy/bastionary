// apps/web/src/lib/acl/bastionary.ts
//
// Bastionary ReBAC (Relationship-Based Access Control) authorization
// helper for per-message and per-thread permission checks. Wraps the
// Bastionary platform's ACL API so the mail surface (web routes,
// programmable rules, share UI) can ask a single typed question:
// "is `subjectId` allowed to do `permission` on `resourceUri`?"
//
// Honors the existing tenant_id consumer convention: every check is
// scoped to the caller's Bastionary tenant so a Bastionary tenant
// cannot accidentally authorize a check against a different tenant's
// resource graph.
//
// The transport is plain HTTPS + Bearer token (matching the Bastionary
// admin API surface used by `apps/web/src/lib/provisioning/tenant.ts`)
// with a small in-memory positive-result cache to keep hot paths
// (inbox list rendering) under one round-trip per session.
//
// Created 2026-05-04 to back the [PLANNED] Bastionary-Native Auth +
// ACLs feature in FEATURES.md.

// ── Types ─────────────────────────────────────────────────────────────────────

export type AclPermission =
  | "mail.read"
  | "mail.send"
  | "mail.delete"
  | "mail.share"
  | "mail.label"
  | "mail.snooze"
  | "calendar.read"
  | "calendar.write"
  | "rules.read"
  | "rules.write";

export interface AclSubject {
  /** OIDC `sub` of the acting user. */
  sub: string;
  /** Bastionary tenant id (multi-tenant routing key). */
  tenantId: string;
}

export interface AclCheckRequest {
  subject: AclSubject;
  permission: AclPermission;
  /** URN-style resource id, e.g. "urn:bastionarymail:msg:<emailId>". */
  resourceUri: string;
}

export interface AclCheckResult {
  allowed: boolean;
  /** Truthy when allowed via an explicit grant rather than ownership. */
  viaGrant?: boolean;
  /** Decision reason — surfaced in audit log; never user-facing. */
  reason?: string;
}

export interface AclShareGrantRequest {
  subject: AclSubject;
  /** ReBAC subject the grant is being created for. */
  grantee: AclSubject;
  permission: AclPermission;
  resourceUri: string;
  /** Optional ISO-8601 expiry. If absent the grant is permanent. */
  expiresAtIso?: string;
}

export interface BastionaryAclConfig {
  /** Base URL of the Bastionary ReBAC API. */
  baseUrl: string;
  /** Bearer token from the deployment service-account. */
  bearerToken: string;
  /** Optional fetch override for testing. Defaults to globalThis.fetch. */
  fetchImpl?: typeof fetch;
  /** Positive-result TTL in milliseconds. Defaults to 60_000. */
  cacheTtlMs?: number;
}

// ── URN helpers ───────────────────────────────────────────────────────────────

const URN_PREFIX = "urn:bastionarymail";

export function messageResourceUri(emailId: string): string {
  return `${URN_PREFIX}:msg:${emailId}`;
}

export function threadResourceUri(threadId: string): string {
  return `${URN_PREFIX}:thread:${threadId}`;
}

export function calendarResourceUri(calendarId: string): string {
  return `${URN_PREFIX}:cal:${calendarId}`;
}

export function ruleResourceUri(ruleId: string): string {
  return `${URN_PREFIX}:rule:${ruleId}`;
}

export function parseResourceUri(uri: string): { kind: string; id: string } | null {
  if (!uri.startsWith(`${URN_PREFIX}:`)) return null;
  const tail = uri.slice(URN_PREFIX.length + 1);
  const colon = tail.indexOf(":");
  if (colon <= 0 || colon === tail.length - 1) return null;
  return { kind: tail.slice(0, colon), id: tail.slice(colon + 1) };
}

// ── Client ────────────────────────────────────────────────────────────────────

interface CacheEntry {
  expiresAtMs: number;
  result: AclCheckResult;
}

/**
 * Bastionary ReBAC client. Stateless except for the positive-cache —
 * one instance can be shared across an entire Next.js process. Falls
 * back to `deny` on transport failure so a Bastionary outage cannot
 * widen access (fail-closed by design).
 */
export class BastionaryAclClient {
  private readonly cache = new Map<string, CacheEntry>();
  private readonly cacheTtlMs: number;

  constructor(private readonly config: BastionaryAclConfig) {
    this.cacheTtlMs = config.cacheTtlMs ?? 60_000;
  }

  private cacheKey(req: AclCheckRequest): string {
    return `${req.subject.tenantId}|${req.subject.sub}|${req.permission}|${req.resourceUri}`;
  }

  private getCached(req: AclCheckRequest, nowMs: number): AclCheckResult | null {
    const k = this.cacheKey(req);
    const entry = this.cache.get(k);
    if (!entry) return null;
    if (entry.expiresAtMs <= nowMs) {
      this.cache.delete(k);
      return null;
    }
    return entry.result;
  }

  private setCached(req: AclCheckRequest, result: AclCheckResult, nowMs: number): void {
    // Only positive results are cached. Denials can flip to allow at
    // any time when an admin grants a share, so caching them would
    // create user-confusing latency.
    if (!result.allowed) return;
    const k = this.cacheKey(req);
    this.cache.set(k, { expiresAtMs: nowMs + this.cacheTtlMs, result });
  }

  private fetchImpl(): typeof fetch {
    return this.config.fetchImpl ?? globalThis.fetch.bind(globalThis);
  }

  async check(req: AclCheckRequest, nowMs: number = Date.now()): Promise<AclCheckResult> {
    if (!isWellFormed(req)) {
      return { allowed: false, reason: "malformed_request" };
    }
    const cached = this.getCached(req, nowMs);
    if (cached) return cached;

    const url = `${this.config.baseUrl.replace(/\/$/, "")}/v1/acl/check`;
    let response: Response;
    try {
      response = await this.fetchImpl()(url, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
          Authorization: `Bearer ${this.config.bearerToken}`,
          "X-Bastionary-Tenant": req.subject.tenantId,
        },
        body: JSON.stringify({
          subject: { sub: req.subject.sub, tenant_id: req.subject.tenantId },
          permission: req.permission,
          resource: req.resourceUri,
        }),
      });
    } catch {
      return { allowed: false, reason: "transport_error" };
    }

    if (!response.ok) {
      return { allowed: false, reason: `http_${response.status}` };
    }

    let payload: unknown;
    try {
      payload = await response.json();
    } catch {
      return { allowed: false, reason: "invalid_json" };
    }

    const result = parseAclCheckPayload(payload);
    this.setCached(req, result, nowMs);
    return result;
  }

  /**
   * Convenience wrapper for the most common case: "may this user read
   * this message?" Backed by `check()` so cache + fail-closed semantics
   * apply identically.
   */
  async canReadMessage(
    subject: AclSubject,
    emailId: string,
    nowMs: number = Date.now(),
  ): Promise<boolean> {
    const r = await this.check(
      { subject, permission: "mail.read", resourceUri: messageResourceUri(emailId) },
      nowMs,
    );
    return r.allowed;
  }

  async canShareMessage(
    subject: AclSubject,
    emailId: string,
    nowMs: number = Date.now(),
  ): Promise<boolean> {
    const r = await this.check(
      { subject, permission: "mail.share", resourceUri: messageResourceUri(emailId) },
      nowMs,
    );
    return r.allowed;
  }

  /**
   * Issue a share grant. The grantor must hold the `mail.share`
   * permission on the resource — this method does not silently
   * pre-check; the server is the authority. Caller should pre-check
   * if the UX needs to disable the button.
   */
  async grantShare(
    req: AclShareGrantRequest,
  ): Promise<{ ok: boolean; grantId?: string; reason?: string }> {
    if (
      !isWellFormed({
        subject: req.subject,
        permission: req.permission,
        resourceUri: req.resourceUri,
      })
    ) {
      return { ok: false, reason: "malformed_request" };
    }
    if (req.expiresAtIso && Number.isNaN(Date.parse(req.expiresAtIso))) {
      return { ok: false, reason: "invalid_expiry" };
    }
    const url = `${this.config.baseUrl.replace(/\/$/, "")}/v1/acl/grants`;
    let response: Response;
    try {
      response = await this.fetchImpl()(url, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
          Authorization: `Bearer ${this.config.bearerToken}`,
          "X-Bastionary-Tenant": req.subject.tenantId,
        },
        body: JSON.stringify({
          subject: { sub: req.subject.sub, tenant_id: req.subject.tenantId },
          grantee: { sub: req.grantee.sub, tenant_id: req.grantee.tenantId },
          permission: req.permission,
          resource: req.resourceUri,
          expires_at: req.expiresAtIso ?? null,
        }),
      });
    } catch {
      return { ok: false, reason: "transport_error" };
    }

    if (!response.ok) {
      return { ok: false, reason: `http_${response.status}` };
    }
    try {
      const json = (await response.json()) as { grant_id?: unknown };
      const id = typeof json.grant_id === "string" ? json.grant_id : undefined;
      // New grants invalidate any cached deny (we don't cache denies)
      // or stale allow under the same key. Wipe by composite prefix.
      const prefix = `${req.subject.tenantId}|`;
      for (const k of this.cache.keys()) if (k.startsWith(prefix)) this.cache.delete(k);
      return { ok: true, grantId: id };
    } catch {
      return { ok: true };
    }
  }

  /** Visible for tests. */
  cacheSize(): number {
    return this.cache.size;
  }
}

function isWellFormed(req: AclCheckRequest): boolean {
  if (!req.subject?.sub || typeof req.subject.sub !== "string") return false;
  if (!req.subject?.tenantId || typeof req.subject.tenantId !== "string") return false;
  if (!req.permission) return false;
  if (!req.resourceUri || !req.resourceUri.startsWith(`${URN_PREFIX}:`)) return false;
  return true;
}

function parseAclCheckPayload(raw: unknown): AclCheckResult {
  if (!raw || typeof raw !== "object") return { allowed: false, reason: "invalid_payload" };
  const r = raw as { allowed?: unknown; via_grant?: unknown; reason?: unknown };
  const allowed = r.allowed === true;
  return {
    allowed,
    viaGrant: r.via_grant === true ? true : undefined,
    reason: typeof r.reason === "string" ? r.reason : undefined,
  };
}

// ── Convenience: env-driven singleton ─────────────────────────────────────────

let cached: BastionaryAclClient | null = null;

/**
 * Returns a process-wide BastionaryAclClient configured from env vars
 * (`BASTIONARY_ACL_BASE_URL`, `BASTIONARY_ACL_BEARER_TOKEN`). Returns
 * null when either is missing — callers should treat that as "ACL
 * service unavailable" and apply their own local owner-only check.
 */
export function getBastionaryAclClient(): BastionaryAclClient | null {
  if (cached) return cached;
  const baseUrl = process.env.BASTIONARY_ACL_BASE_URL?.trim();
  const bearerToken = process.env.BASTIONARY_ACL_BEARER_TOKEN?.trim();
  if (!baseUrl || !bearerToken) return null;
  cached = new BastionaryAclClient({ baseUrl, bearerToken });
  return cached;
}

/**
 * Test-only reset hook so the env-driven singleton can be re-evaluated
 * after `process.env` is mutated by a test harness.
 */
export function _resetBastionaryAclClientForTests(): void {
  cached = null;
}

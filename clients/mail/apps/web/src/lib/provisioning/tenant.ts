/**
 * Bastionary tenant -> Stalwart JMAP account provisioning scaffold (Phase 5).
 *
 * NOTE: deploy gated. Actual Stalwart admin API calls land once approved.
 * This module covers the data plane: tenant model, mailbox slug rules,
 * deterministic account-id derivation, and the JSON wire-shapes the
 * provisioning daemon will use.
 *
 * References:
 *  - Stalwart admin API (publicly documented): /admin/v1/principals
 *  - Bastionary OIDC tenant_id claim (id_token.tenant_id, see oidc.ts::BastionaryClaims)
 *  - RFC 5321 §4.1.2 dot-atom local-part for mailbox slugs
 */

export interface TenantRecord {
  tenantId: string;
  primaryDomain: string;
  ownerEmail: string;
  createdAtIso: string;
}

export interface MailboxProvisionRequest {
  tenantId: string;
  domain: string;
  localPart: string;
  displayName?: string;
  initialQuotaBytes?: number;
}

export interface MailboxProvisionResult {
  ok: boolean;
  accountId: string;
  email: string;
  jmapSessionUrl: string;
  reason?: string;
}

const LOCAL_PART_RE = /^[a-z0-9](?:[a-z0-9._+-]{0,62}[a-z0-9])?$/;
const DOMAIN_RE = /^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}$/;

export function normalizeLocalPart(input: string): string {
  return input.trim().toLowerCase().replace(/\s+/g, ".");
}

export function isValidLocalPart(local: string): boolean {
  return LOCAL_PART_RE.test(local);
}

export function isValidDomain(domain: string): boolean {
  return DOMAIN_RE.test(domain.toLowerCase());
}

/** Deterministic account id: tenant + domain + local part. */
export function deriveAccountId(tenantId: string, domain: string, localPart: string): string {
  const safeTenant = tenantId.replace(/[^a-zA-Z0-9_-]/g, "");
  const safeDomain = domain.toLowerCase().replace(/[^a-z0-9.-]/g, "");
  const safeLocal = normalizeLocalPart(localPart);
  return `acct_${safeTenant}_${safeLocal}_at_${safeDomain.replace(/\./g, "_")}`;
}

export function validateProvisionRequest(
  req: MailboxProvisionRequest,
): { ok: true } | { ok: false; reason: string } {
  if (!req.tenantId || typeof req.tenantId !== "string") {
    return { ok: false, reason: "missing tenantId" };
  }
  const local = normalizeLocalPart(req.localPart);
  if (!isValidLocalPart(local)) {
    return { ok: false, reason: `invalid local-part "${req.localPart}"` };
  }
  if (!isValidDomain(req.domain)) {
    return { ok: false, reason: `invalid domain "${req.domain}"` };
  }
  if (
    req.initialQuotaBytes !== undefined &&
    (!Number.isFinite(req.initialQuotaBytes) || req.initialQuotaBytes < 0)
  ) {
    return { ok: false, reason: "invalid initialQuotaBytes" };
  }
  return { ok: true };
}

export function buildStalwartPrincipalPayload(
  req: MailboxProvisionRequest,
): Record<string, unknown> {
  const local = normalizeLocalPart(req.localPart);
  const email = `${local}@${req.domain.toLowerCase()}`;
  return {
    type: "individual",
    name: email,
    description: req.displayName ?? local,
    emails: [email],
    quota: req.initialQuotaBytes ?? 0,
    enabledPermissions: ["authenticate", "email-receive", "email-send"],
  };
}

/** Mock provision call shape; the real implementation will POST this to Stalwart admin API. */
export interface StalwartAdminCall {
  method: "POST" | "PUT" | "DELETE";
  url: string;
  body?: Record<string, unknown>;
}

export function planProvisionCalls(
  req: MailboxProvisionRequest,
  adminBaseUrl: string,
): StalwartAdminCall[] {
  const validation = validateProvisionRequest(req);
  if (!validation.ok) return [];
  return [
    {
      method: "POST",
      url: `${adminBaseUrl.replace(/\/$/, "")}/admin/v1/principals`,
      body: buildStalwartPrincipalPayload(req),
    },
  ];
}

export function deprovisionPlan(accountId: string, adminBaseUrl: string): StalwartAdminCall[] {
  return [
    {
      method: "DELETE",
      url: `${adminBaseUrl.replace(/\/$/, "")}/admin/v1/principals/${encodeURIComponent(accountId)}`,
    },
  ];
}

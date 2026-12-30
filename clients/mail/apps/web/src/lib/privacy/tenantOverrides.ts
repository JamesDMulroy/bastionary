// apps/web/src/lib/privacy/tenantOverrides.ts
//
// Per-tenant privacy posture overrides registry. Lives here (not in the
// route module) because Next.js App Router forbids non-HTTP-verb
// exports from `route.ts` files. Production swaps this for a tenant-
// store adapter.

import type { CertPin, RetentionRule } from "./posture";

export interface TenantPrivacyOverrides {
  certPins?: CertPin[];
  retentionRules?: RetentionRule[];
  additionalAllowedOrigins?: string[];
  appVersion?: string;
}

const tenantOverrides = new Map<string, TenantPrivacyOverrides>();

export function getTenantPrivacyOverrides(tenantId: string): TenantPrivacyOverrides {
  return tenantOverrides.get(tenantId) ?? {};
}

export function setTenantPrivacyOverrides(
  tenantId: string,
  overrides: TenantPrivacyOverrides | null,
): void {
  if (overrides === null) tenantOverrides.delete(tenantId);
  else tenantOverrides.set(tenantId, overrides);
}

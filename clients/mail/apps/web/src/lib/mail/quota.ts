// apps/web/src/lib/mail/quota.ts
// Per-Mailbox Storage Quota — RFC 2087 IMAP QUOTA model translated
// onto a JMAP-friendly typed surface. We track quota at the mailbox
// level (Stalwart enforces at the principal level too, but the UI
// needs per-mailbox numbers for the "Storage" sidebar).
//
// We keep the math in bytes; humanization happens in `formatQuotaWarning`
// so the API stays exact and lossless. Warning thresholds are 80% / 95%
// (matches a popular email provider's triggers).
//
// Created 2026-05-03 to back the [CLAIM] claim in FEATURES.md.

export interface QuotaSpec {
  mailboxId: string;
  /** Hard limit in bytes. 0 means "unlimited" — `wouldExceedAfterAdd` always returns false. */
  limitBytes: number;
  /** Currently consumed bytes. */
  currentBytes: number;
}

export interface QuotaSummary {
  mailboxId: string;
  limitBytes: number;
  currentBytes: number;
  /** 0..1 fraction of consumption. Always 0 when `limitBytes === 0` (unlimited). */
  usageRatio: number;
  state: "ok" | "warning" | "critical" | "exceeded" | "unlimited";
}

const WARNING_THRESHOLD = 0.8;
const CRITICAL_THRESHOLD = 0.95;

function classifyState(spec: QuotaSpec): { ratio: number; state: QuotaSummary["state"] } {
  if (spec.limitBytes <= 0) return { ratio: 0, state: "unlimited" };
  const ratio = spec.currentBytes / spec.limitBytes;
  if (ratio >= 1) return { ratio, state: "exceeded" };
  if (ratio >= CRITICAL_THRESHOLD) return { ratio, state: "critical" };
  if (ratio >= WARNING_THRESHOLD) return { ratio, state: "warning" };
  return { ratio, state: "ok" };
}

/**
 * Translate RFC 2087 mailbox quotas into a JMAP-style typed summary
 * usable directly by the sidebar / settings UI.
 */
export function getQuotaSummary(specs: QuotaSpec[]): QuotaSummary[] {
  return specs.map((spec) => {
    const { ratio, state } = classifyState(spec);
    return {
      mailboxId: spec.mailboxId,
      limitBytes: spec.limitBytes,
      currentBytes: spec.currentBytes,
      usageRatio: ratio,
      state,
    };
  });
}

/**
 * Predicate: would adding `addBytes` to this mailbox cross its hard limit?
 * Unlimited quotas (limit = 0) always return false. Negative additions
 * are treated as zero so callers can pass a delta safely.
 */
export function wouldExceedAfterAdd(quota: QuotaSpec, addBytes: number): boolean {
  if (quota.limitBytes <= 0) return false;
  const delta = addBytes > 0 ? addBytes : 0;
  return quota.currentBytes + delta > quota.limitBytes;
}

const UNITS = ["B", "KB", "MB", "GB", "TB"] as const;

function humanBytes(n: number): string {
  if (n <= 0) return "0 B";
  let i = 0;
  let v = n;
  while (v >= 1024 && i < UNITS.length - 1) {
    v /= 1024;
    i++;
  }
  const fixed = i === 0 ? v.toFixed(0) : v.toFixed(i);
  return `${fixed} ${UNITS[i]}`;
}

/**
 * Build a UI-ready warning string for a quota summary. Returns the
 * empty string for `ok` / `unlimited` states so the caller can render
 * nothing without a special case.
 */
export function formatQuotaWarning(q: QuotaSummary): string {
  const used = humanBytes(q.currentBytes);
  const limit = humanBytes(q.limitBytes);
  const pct = Math.round(q.usageRatio * 100);
  switch (q.state) {
    case "ok":
    case "unlimited":
      return "";
    case "warning":
      return `Storage almost full — ${used} of ${limit} used (${pct}%).`;
    case "critical":
      return `Storage nearly full — ${used} of ${limit} used (${pct}%). Free up space soon.`;
    case "exceeded":
      return `Storage full — ${used} of ${limit} used. Sending and receiving may be blocked.`;
  }
}

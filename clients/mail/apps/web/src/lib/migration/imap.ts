/**
 * IMAP Migration Tool scaffold (Phase 5).
 *
 * The IMAP client and import worker run server-side and are not part of
 * this module. This module covers the data plane:
 * job model, progress tracking, dedupe identity, and JMAP-side reconciliation.
 *
 * References:
 *  - RFC 3501 (IMAP4rev1) — folder list / FETCH semantics
 *  - RFC 5322 §3.6.4 — Message-ID for dedupe
 *  - a mainstream webmail account-migration flow as the UX baseline
 */

export type MigrationJobStatus =
  | "pending"
  | "estimating"
  | "running"
  | "paused"
  | "succeeded"
  | "failed"
  | "cancelled";

export interface ImapCredentials {
  host: string;
  port: number;
  username: string;
  /** App-password / token. Never logged. */
  passwordRef: string;
  useTls: boolean;
}

export interface MigrationJob {
  id: string;
  accountId: string;
  source: ImapCredentials;
  status: MigrationJobStatus;
  totalMessages: number;
  importedMessages: number;
  skippedDuplicates: number;
  failedMessages: number;
  startedAtIso?: string;
  finishedAtIso?: string;
  lastError?: string;
}

export interface MigrationEstimate {
  folderCount: number;
  estimatedMessageCount: number;
  estimatedBytes: number;
  estimatedDurationSeconds: number;
}

export interface ImapFolderSummary {
  name: string;
  messageCount: number;
  unseenCount: number;
}

const AVG_MESSAGE_BYTES = 24 * 1024;
const MESSAGES_PER_SECOND = 8;

export function estimateMigrationDuration(folders: ImapFolderSummary[]): MigrationEstimate {
  let total = 0;
  for (const f of folders) {
    if (Number.isFinite(f.messageCount) && f.messageCount > 0) {
      total += f.messageCount;
    }
  }
  const bytes = total * AVG_MESSAGE_BYTES;
  const seconds = Math.max(60, Math.ceil(total / MESSAGES_PER_SECOND));
  return {
    folderCount: folders.length,
    estimatedMessageCount: total,
    estimatedBytes: bytes,
    estimatedDurationSeconds: seconds,
  };
}

export function buildJobId(accountId: string, nowMs: number = Date.now()): string {
  const ts = nowMs.toString(36);
  const rand = Math.floor(Math.random() * 0xffffff)
    .toString(36)
    .padStart(5, "0");
  return `mig_${accountId}_${ts}_${rand}`;
}

export function newJob(
  accountId: string,
  source: ImapCredentials,
  nowMs: number = Date.now(),
): MigrationJob {
  return {
    id: buildJobId(accountId, nowMs),
    accountId,
    source: { ...source, passwordRef: source.passwordRef ? "[REF]" : "" },
    status: "pending",
    totalMessages: 0,
    importedMessages: 0,
    skippedDuplicates: 0,
    failedMessages: 0,
  };
}

/** RFC 5322 §3.6.4 dedupe key: prefer Message-ID; fall back to subject+date+from hash. */
export function dedupeKey(headers: Record<string, string | undefined>): string {
  const msgId = headers["message-id"] ?? headers["Message-ID"] ?? headers["Message-Id"];
  if (msgId && typeof msgId === "string") {
    const trimmed = msgId.trim().replace(/^<|>$/g, "");
    if (trimmed) return `mid:${trimmed.toLowerCase()}`;
  }
  const subject = (headers.subject ?? headers.Subject ?? "").trim().toLowerCase();
  const from = (headers.from ?? headers.From ?? "").trim().toLowerCase();
  const date = (headers.date ?? headers.Date ?? "").trim();
  return `fb:${subject}|${from}|${date}`;
}

export function applyProgress(
  job: MigrationJob,
  delta: { imported?: number; duplicates?: number; failed?: number; total?: number },
): MigrationJob {
  return {
    ...job,
    importedMessages: job.importedMessages + (delta.imported ?? 0),
    skippedDuplicates: job.skippedDuplicates + (delta.duplicates ?? 0),
    failedMessages: job.failedMessages + (delta.failed ?? 0),
    totalMessages: delta.total ?? job.totalMessages,
  };
}

export function progressPercent(job: MigrationJob): number {
  if (job.totalMessages <= 0) return 0;
  const done = job.importedMessages + job.skippedDuplicates + job.failedMessages;
  return Math.min(100, Math.floor((done / job.totalMessages) * 100));
}

export type MigrationTransition = "start" | "pause" | "resume" | "cancel" | "complete" | "fail";

export function transitionStatus(
  current: MigrationJobStatus,
  t: MigrationTransition,
): MigrationJobStatus | null {
  const allowed: Record<MigrationTransition, MigrationJobStatus[]> = {
    start: ["pending", "paused", "estimating"],
    pause: ["running"],
    resume: ["paused"],
    cancel: ["pending", "estimating", "running", "paused"],
    complete: ["running"],
    fail: ["estimating", "running"],
  };
  if (!allowed[t].includes(current)) return null;
  switch (t) {
    case "start":
      return "running";
    case "pause":
      return "paused";
    case "resume":
      return "running";
    case "cancel":
      return "cancelled";
    case "complete":
      return "succeeded";
    case "fail":
      return "failed";
  }
}

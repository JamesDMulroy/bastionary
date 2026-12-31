// This is a Phase-1 in-memory store: the hash chain is volatile (wiped on restart) and per-process,
// TODO(bastionary, 2026-12-31): persist the chain to a durable append-only store and reload+verify on boot before this is treated as a production audit log.
import { createHash } from "node:crypto";
import { logger } from "@/lib/logger";

export type AuditEventType =
  | "auth.login" | "auth.logout" | "auth.refresh" | "auth.failed"
  | "acl.grant" | "acl.revoke" | "acl.change"
  | "data.create" | "data.update" | "data.delete";

export interface AuditEventInput {
  type: AuditEventType;
  actor: string;
  outcome: "success" | "failure";
  target?: string;
  ip?: string;
  detail?: Record<string, unknown>;
}

export interface AuditEvent extends AuditEventInput {
  id: string;
  ts: string;
  seq: number;
  prevHash: string;
  hash: string;
}

export interface AuditFilter {
  actor?: string;
  type?: AuditEventType;
  since?: string;
}

const auditChain: AuditEvent[] = [];

export function hashEvent(base: Omit<AuditEvent, "hash" | "id">): string {
  return createHash("sha256").update(JSON.stringify(base)).digest("hex");
}

export function recordAuditEvent(input: AuditEventInput): AuditEvent {
  const seq = auditChain.length;
  const prevHash = seq === 0 ? "GENESIS" : auditChain[seq - 1].hash;
  const ts = new Date().toISOString();
  const id = `evt_${seq}_${Date.now().toString(36)}`;
  const base: Omit<AuditEvent, "hash" | "id"> = { seq, ts, prevHash, type: input.type, actor: input.actor, outcome: input.outcome, target: input.target, ip: input.ip, detail: input.detail };
  const hash = hashEvent(base);
  const event = Object.freeze({ ...base, id, hash }) as AuditEvent;
  auditChain.push(event);
  logger.info("audit", { type: input.type, actor: input.actor, outcome: input.outcome });
  return event;
}

export function getAuditEvents(filter?: AuditFilter): AuditEvent[] {
  let result = auditChain.slice();
  if (filter?.actor) result = result.filter((e) => e.actor === filter.actor);
  if (filter?.type) result = result.filter((e) => e.type === filter.type);
  if (filter?.since) {
    const s = filter.since;
    result = result.filter((e) => e.ts >= s);
  }
  return result;
}

export function verifyAuditChain(): { ok: boolean; brokenAt?: number } {
  for (let i = 0; i < auditChain.length; i++) {
    const e = auditChain[i];
    const expectedPrev = i === 0 ? "GENESIS" : auditChain[i - 1].hash;
    const base: Omit<AuditEvent, "hash" | "id"> = { seq: e.seq, ts: e.ts, prevHash: e.prevHash, type: e.type, actor: e.actor, outcome: e.outcome, target: e.target, ip: e.ip, detail: e.detail };
    if (e.prevHash !== expectedPrev || hashEvent(base) !== e.hash) return { ok: false, brokenAt: i };
  }
  return { ok: true };
}

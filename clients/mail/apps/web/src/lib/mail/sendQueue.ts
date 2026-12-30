// apps/web/src/lib/mail/sendQueue.ts
//
// Send-undo + scheduled-send queue — "Undo Send" support.
//
// Compose hands a fully-built draft + dispatch options to `enqueueSend`,
// which materialises a `PendingSend` row in localStorage. The compose UI
// shows a countdown using `formatRemainingUndoSeconds`; clicking Undo
// flips the row to `undone` before the window expires. A scheduler tick
// drains rows whose `scheduledIso` AND `undoableUntilIso` are both in the
// past, calling the supplied `sender` (typically a JMAP EmailSubmission
// helper) to actually push the message over SMTP per RFC 5321.
//
// Pure TS, no new deps. Storage is injectable so tests can pass a fake
// Storage; in the browser it defaults to window.localStorage. SSR-safe.
//
// Created 2026-05-03 to back the [BUILT] claim in FEATURES.md.

import type { DraftSnapshot } from "./draftAutosave.js";

export type PendingSendStatus = "pending" | "sent" | "undone" | "cancelled";

export interface PendingSend {
  id: string;
  draftId: string;
  scheduledIso: string;
  undoableUntilIso: string;
  status: PendingSendStatus;
  attempts: number;
}

const KEY_PREFIX = "bastionarymail.send.";
const DEFAULT_UNDO_WINDOW_SEC = 30; // default Undo Send window.

export function sendStorageKey(id: string): string {
  return `${KEY_PREFIX}${id}`;
}

// ── Enqueue ──────────────────────────────────────────────────────────────────

export interface EnqueueOpts {
  undoWindowSec?: number;
  scheduledIso?: string;
}

function newPendingId(): string {
  // Crypto.randomUUID where available; fall back to a timestamp+rand combo
  // so tests under bare Node still get a unique-ish id without new deps.
  const g = globalThis as { crypto?: { randomUUID?: () => string } };
  if (g.crypto?.randomUUID) return g.crypto.randomUUID();
  return `ps_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 10)}`;
}

export function enqueueSend(draft: DraftSnapshot, opts: EnqueueOpts = {}): PendingSend {
  const undoWindowSec = opts.undoWindowSec ?? DEFAULT_UNDO_WINDOW_SEC;
  const now = Date.now();
  const scheduledMs = opts.scheduledIso ? Date.parse(opts.scheduledIso) : now;
  // Bad input → pin to now rather than NaN-poisoning the queue.
  const safeScheduledMs = Number.isNaN(scheduledMs) ? now : scheduledMs;
  // Undo window starts at enqueue time: the countdown begins
  // the moment you click Send, not when a future-scheduled send fires.
  const undoableUntilMs = now + Math.max(0, undoWindowSec) * 1000;

  return {
    id: newPendingId(),
    draftId: draft.id,
    scheduledIso: new Date(safeScheduledMs).toISOString(),
    undoableUntilIso: new Date(undoableUntilMs).toISOString(),
    status: "pending",
    attempts: 0,
  };
}

// ── Serialization ────────────────────────────────────────────────────────────

export function serializePending(p: PendingSend): string {
  return JSON.stringify(p);
}

export function deserializePending(s: string): PendingSend | null {
  let raw: unknown;
  try {
    raw = JSON.parse(s);
  } catch {
    return null;
  }
  if (!raw || typeof raw !== "object") return null;
  const o = raw as Record<string, unknown>;

  const isStr = (v: unknown): v is string => typeof v === "string";
  const isStatus = (v: unknown): v is PendingSendStatus =>
    v === "pending" || v === "sent" || v === "undone" || v === "cancelled";

  if (
    !isStr(o.id) ||
    !isStr(o.draftId) ||
    !isStr(o.scheduledIso) ||
    !isStr(o.undoableUntilIso) ||
    !isStatus(o.status) ||
    typeof o.attempts !== "number" ||
    !Number.isFinite(o.attempts)
  ) {
    return null;
  }

  if (Number.isNaN(Date.parse(o.scheduledIso))) return null;
  if (Number.isNaN(Date.parse(o.undoableUntilIso))) return null;

  return {
    id: o.id,
    draftId: o.draftId,
    scheduledIso: o.scheduledIso,
    undoableUntilIso: o.undoableUntilIso,
    status: o.status,
    attempts: o.attempts,
  };
}

// ── Storage backing ──────────────────────────────────────────────────────────

interface StorageLike {
  readonly length: number;
  key(index: number): string | null;
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
  removeItem(key: string): void;
}

function defaultStorage(): StorageLike | null {
  if (typeof globalThis === "undefined") return null;
  const g = globalThis as { localStorage?: StorageLike };
  return g.localStorage ?? null;
}

export class LocalSendQueue {
  private readonly storage: StorageLike | null;

  constructor(storage?: StorageLike | null) {
    this.storage = storage === undefined ? defaultStorage() : storage;
  }

  save(p: PendingSend): void {
    if (!this.storage) return;
    try {
      this.storage.setItem(sendStorageKey(p.id), serializePending(p));
    } catch {
      // Quota / private mode / disabled — silently drop.
    }
  }

  load(id: string): PendingSend | null {
    if (!this.storage) return null;
    const raw = this.storage.getItem(sendStorageKey(id));
    if (raw == null) return null;
    return deserializePending(raw);
  }

  list(): PendingSend[] {
    if (!this.storage) return [];
    const out: PendingSend[] = [];
    for (let i = 0; i < this.storage.length; i++) {
      const k = this.storage.key(i);
      if (!k || !k.startsWith(KEY_PREFIX)) continue;
      const raw = this.storage.getItem(k);
      if (raw == null) continue;
      const parsed = deserializePending(raw);
      if (!parsed) continue;
      out.push(parsed);
    }
    out.sort((a, b) =>
      a.scheduledIso < b.scheduledIso ? -1 : a.scheduledIso > b.scheduledIso ? 1 : 0,
    );
    return out;
  }

  remove(id: string): void {
    if (!this.storage) return;
    this.storage.removeItem(sendStorageKey(id));
  }

  private mutate(id: string, fn: (p: PendingSend) => PendingSend): void {
    const cur = this.load(id);
    if (!cur) return;
    this.save(fn(cur));
  }

  markSent(id: string): void {
    this.mutate(id, (p) => ({ ...p, status: "sent" }));
  }

  markUndone(id: string): void {
    this.mutate(id, (p) => ({ ...p, status: "undone" }));
  }

  markCancelled(id: string): void {
    this.mutate(id, (p) => ({ ...p, status: "cancelled" }));
  }

  bumpAttempt(id: string): void {
    this.mutate(id, (p) => ({ ...p, attempts: p.attempts + 1 }));
  }

  /**
   * Pending entries whose scheduled time has arrived AND whose undo window
   * has already closed. Dispatch happens only after both gates pass.
   */
  dueNow(now: Date = new Date()): PendingSend[] {
    const t = now.getTime();
    return this.list().filter((p) => {
      if (p.status !== "pending") return false;
      const sched = Date.parse(p.scheduledIso);
      const undo = Date.parse(p.undoableUntilIso);
      if (Number.isNaN(sched) || Number.isNaN(undo)) return false;
      return sched <= t && undo <= t;
    });
  }

  /**
   * Drop settled rows (sent/undone/cancelled) older than `maxAgeMs` so the
   * queue doesn't grow unbounded. Returns the count removed.
   */
  purgeSettled(maxAgeMs: number): number {
    if (!this.storage) return 0;
    const cutoff = Date.now() - maxAgeMs;
    const toRemove: string[] = [];
    for (let i = 0; i < this.storage.length; i++) {
      const k = this.storage.key(i);
      if (!k || !k.startsWith(KEY_PREFIX)) continue;
      const raw = this.storage.getItem(k);
      if (raw == null) continue;
      const parsed = deserializePending(raw);
      if (!parsed) {
        // Corrupt — purge so it doesn't accumulate.
        toRemove.push(k);
        continue;
      }
      if (parsed.status === "pending") continue;
      const t = Date.parse(parsed.scheduledIso);
      if (Number.isNaN(t) || t < cutoff) toRemove.push(k);
    }
    for (const k of toRemove) this.storage.removeItem(k);
    return toRemove.length;
  }
}

// ── UI helpers ───────────────────────────────────────────────────────────────

/**
 * Seconds remaining in the undo window, clamped to ≥0. Used by the compose
 * toast countdown. Returns 0 once the window has closed.
 */
export function formatRemainingUndoSeconds(p: PendingSend, now: Date = new Date()): number {
  const until = Date.parse(p.undoableUntilIso);
  if (Number.isNaN(until)) return 0;
  const remainingMs = until - now.getTime();
  if (remainingMs <= 0) return 0;
  return Math.ceil(remainingMs / 1000);
}

export function isUndoableNow(p: PendingSend, now: Date = new Date()): boolean {
  if (p.status !== "pending") return false;
  const until = Date.parse(p.undoableUntilIso);
  if (Number.isNaN(until)) return false;
  return now.getTime() < until;
}

// ── Scheduler ────────────────────────────────────────────────────────────────

export interface SchedulerTickResult {
  sent: number;
  failed: number;
}

/**
 * Drain `dueNow()` and dispatch each row through `sender`. On `ok: true`
 * the row is marked `sent`; on `ok: false` the attempt counter bumps and
 * the row stays pending so the next tick can retry. Throws from `sender`
 * are caught and treated as a failed attempt — the queue must never be
 * left wedged by one bad submission.
 */
export async function schedulerTick(
  queue: LocalSendQueue,
  sender: (p: PendingSend) => Promise<{ ok: boolean }>,
): Promise<SchedulerTickResult> {
  const due = queue.dueNow();
  let sent = 0;
  let failed = 0;
  for (const p of due) {
    queue.bumpAttempt(p.id);
    let ok = false;
    try {
      const res = await sender(p);
      ok = !!res?.ok;
    } catch {
      ok = false;
    }
    if (ok) {
      queue.markSent(p.id);
      sent++;
    } else {
      failed++;
    }
  }
  return { sent, failed };
}

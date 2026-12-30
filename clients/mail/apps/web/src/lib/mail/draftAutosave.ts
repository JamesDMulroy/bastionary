// apps/web/src/lib/mail/draftAutosave.ts
//
// Draft auto-save + restore — compose-style local persistence.
//
// The composer continuously snapshots its in-flight DraftSnapshot to
// localStorage so a crashed tab, power loss, or accidental navigation
// never loses user-typed content. On open, the composer rehydrates the
// most-recent snapshot for the active accountId. When the JMAP server
// later returns a server-side draft (Email/set with $draft keyword),
// `mergeRemoteDraft` reconciles using last-writer-wins on `updatedAtIso`.
//
// Pure TS, no new deps. Storage layer is injectable so tests can pass a
// fake Storage; in the browser it defaults to window.localStorage.
//
// Created 2026-05-03 to back the [BUILT] claim in FEATURES.md.

export interface DraftSnapshot {
  id: string;
  accountId: string;
  subject: string;
  to: string[];
  cc: string[];
  bcc: string[];
  body: string;
  isHtml: boolean;
  attachmentBlobIds: string[];
  updatedAtIso: string;
}

const KEY_PREFIX = "bastionarymail.draft.";

export function draftStorageKey(id: string): string {
  return `${KEY_PREFIX}${id}`;
}

// ── Serialization ────────────────────────────────────────────────────────────

export function serializeDraft(d: DraftSnapshot): string {
  return JSON.stringify(d);
}

export function deserializeDraft(s: string): DraftSnapshot | null {
  let raw: unknown;
  try {
    raw = JSON.parse(s);
  } catch {
    return null;
  }
  if (!raw || typeof raw !== "object") return null;
  const o = raw as Record<string, unknown>;

  const isStr = (v: unknown): v is string => typeof v === "string";
  const isStrArr = (v: unknown): v is string[] =>
    Array.isArray(v) && v.every((x) => typeof x === "string");

  if (
    !isStr(o.id) ||
    !isStr(o.accountId) ||
    !isStr(o.subject) ||
    !isStrArr(o.to) ||
    !isStrArr(o.cc) ||
    !isStrArr(o.bcc) ||
    !isStr(o.body) ||
    typeof o.isHtml !== "boolean" ||
    !isStrArr(o.attachmentBlobIds) ||
    !isStr(o.updatedAtIso)
  ) {
    return null;
  }

  // Reject unparseable timestamps so list() sort stays sane.
  if (Number.isNaN(Date.parse(o.updatedAtIso))) return null;

  return {
    id: o.id,
    accountId: o.accountId,
    subject: o.subject,
    to: o.to,
    cc: o.cc,
    bcc: o.bcc,
    body: o.body,
    isHtml: o.isHtml,
    attachmentBlobIds: o.attachmentBlobIds,
    updatedAtIso: o.updatedAtIso,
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

export class LocalDraftStore {
  private readonly storage: StorageLike | null;

  constructor(storage?: StorageLike | null) {
    this.storage = storage === undefined ? defaultStorage() : storage;
  }

  save(d: DraftSnapshot): void {
    if (!this.storage) return;
    try {
      this.storage.setItem(draftStorageKey(d.id), serializeDraft(d));
    } catch {
      // Quota exceeded / private mode / disabled — silently drop.
    }
  }

  load(id: string): DraftSnapshot | null {
    if (!this.storage) return null;
    const raw = this.storage.getItem(draftStorageKey(id));
    if (raw == null) return null;
    return deserializeDraft(raw);
  }

  list(accountId: string): DraftSnapshot[] {
    if (!this.storage) return [];
    const out: DraftSnapshot[] = [];
    for (let i = 0; i < this.storage.length; i++) {
      const k = this.storage.key(i);
      if (!k || !k.startsWith(KEY_PREFIX)) continue;
      const raw = this.storage.getItem(k);
      if (raw == null) continue;
      const parsed = deserializeDraft(raw);
      if (!parsed) continue;
      if (parsed.accountId !== accountId) continue;
      out.push(parsed);
    }
    out.sort((a, b) =>
      a.updatedAtIso < b.updatedAtIso ? 1 : a.updatedAtIso > b.updatedAtIso ? -1 : 0,
    );
    return out;
  }

  remove(id: string): void {
    if (!this.storage) return;
    this.storage.removeItem(draftStorageKey(id));
  }

  purgeOlderThan(maxAgeMs: number): number {
    if (!this.storage) return 0;
    const cutoff = Date.now() - maxAgeMs;
    const toRemove: string[] = [];
    for (let i = 0; i < this.storage.length; i++) {
      const k = this.storage.key(i);
      if (!k || !k.startsWith(KEY_PREFIX)) continue;
      const raw = this.storage.getItem(k);
      if (raw == null) continue;
      const parsed = deserializeDraft(raw);
      if (!parsed) {
        // Corrupt entry — purge as well so it doesn't accumulate.
        toRemove.push(k);
        continue;
      }
      const t = Date.parse(parsed.updatedAtIso);
      if (Number.isNaN(t) || t < cutoff) toRemove.push(k);
    }
    for (const k of toRemove) this.storage.removeItem(k);
    return toRemove.length;
  }
}

// ── Debounced autosave ───────────────────────────────────────────────────────

export interface DebouncedAutosaver {
  trigger(): void;
  cancel(): void;
}

export function debouncedAutosave(
  getter: () => DraftSnapshot,
  store: LocalDraftStore,
  debounceMs = 1500,
): DebouncedAutosaver {
  let handle: ReturnType<typeof setTimeout> | null = null;

  const cancel = (): void => {
    if (handle != null) {
      clearTimeout(handle);
      handle = null;
    }
  };

  const trigger = (): void => {
    cancel();
    handle = setTimeout(() => {
      handle = null;
      try {
        const snap = getter();
        store.save(snap);
      } catch {
        // Getter threw (e.g., composer unmounted) — drop this tick.
      }
    }, debounceMs);
  };

  return { trigger, cancel };
}

// ── Remote merge ─────────────────────────────────────────────────────────────

export function mergeRemoteDraft(local: DraftSnapshot, remote: DraftSnapshot): DraftSnapshot {
  const lt = Date.parse(local.updatedAtIso);
  const rt = Date.parse(remote.updatedAtIso);
  // NaN comparisons are always false → fall through to remote-wins on ties,
  // which follows the "server is canonical when timestamps match" rule.
  if (!Number.isNaN(lt) && !Number.isNaN(rt)) {
    return lt > rt ? local : remote;
  }
  if (Number.isNaN(rt) && !Number.isNaN(lt)) return local;
  return remote;
}

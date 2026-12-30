"use client";

import { type FormEvent, useCallback, useEffect, useState } from "react";

type AppPassword = { id: string; label: string; createdAt: number; lastUsedAt: number | null };
type Created = AppPassword & { secret: string };

const field =
  "w-full rounded-xl border border-[var(--bm-border)] bg-[rgba(140,175,228,0.08)] px-4 py-2.5 text-sm text-[var(--bm-fg)] outline-none transition focus:border-[rgba(91,180,255,0.42)] focus:ring-2 focus:ring-[rgba(91,180,255,0.18)]";
const primary =
  "inline-flex shrink-0 rounded-full bg-[linear-gradient(135deg,var(--bm-brand),var(--bm-accent))] px-5 py-2.5 text-sm font-semibold text-slate-950 shadow-[0_18px_40px_rgba(43,149,255,0.22)] transition hover:brightness-105 disabled:opacity-60";
const secondary =
  "inline-flex shrink-0 rounded-full border border-[var(--bm-border)] px-4 py-1.5 text-sm font-medium text-[var(--bm-fg)] transition hover:bg-[rgba(140,175,228,0.08)] disabled:opacity-60";

const API = "/api/account/app-passwords";

function when(ms: number | null): string {
  return ms ? new Date(ms).toLocaleString() : "never";
}

export function AppPasswords() {
  const [list, setList] = useState<AppPassword[] | null>(null);
  const [label, setLabel] = useState("");
  const [created, setCreated] = useState<Created | null>(null);
  const [copied, setCopied] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const r = await fetch(API, { cache: "no-store" });
      if (!r.ok) throw new Error(String(r.status));
      setList(((await r.json()) as { list: AppPassword[] }).list);
    } catch {
      setError("Could not load your app passwords.");
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function create(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setCopied(false);
    try {
      const r = await fetch(API, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ label: label.trim() || "Device" }),
      });
      if (r.status === 409) throw new Error("You have the most app passwords allowed. Revoke one first.");
      if (!r.ok) throw new Error("Could not make an app password. Try again.");
      setCreated((await r.json()) as Created);
      setLabel("");
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not make an app password.");
    } finally {
      setBusy(false);
    }
  }

  async function revoke(item: AppPassword) {
    setBusy(true);
    setError(null);
    try {
      const r = await fetch(`${API}/${encodeURIComponent(item.id)}`, { method: "DELETE" });
      if (!r.ok && r.status !== 404) throw new Error();
      if (created?.id === item.id) setCreated(null);
      await load();
    } catch {
      setError(`Could not revoke "${item.label}". Try again.`);
    } finally {
      setBusy(false);
    }
  }

  async function copy() {
    if (!created) return;
    try {
      await navigator.clipboard.writeText(created.secret);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  }

  return (
    <div className="mt-6 space-y-6">
      <form
        onSubmit={create}
        className="rounded-2xl border border-[var(--bm-border)] bg-[var(--bm-surface)] p-6"
      >
        <label htmlFor="app-password-label" className="mb-1.5 block text-xs font-medium uppercase tracking-[0.16em] text-[var(--bm-fg-muted)]">
          New app password for
        </label>
        <div className="flex flex-wrap gap-3">
          <input
            id="app-password-label"
            className={`${field} min-w-0 flex-1 basis-56`}
            placeholder="e.g. iPhone"
            maxLength={64}
            value={label}
            onChange={(e) => setLabel(e.target.value)}
          />
          <button type="submit" className={primary} disabled={busy}>
            Make password
          </button>
        </div>
        {created ? (
          <div className="mt-5 rounded-xl border border-[rgba(91,180,255,0.42)] p-4" role="status">
            <p className="text-sm text-[var(--bm-fg)]">
              Password for <strong>{created.label}</strong>. Copy it now: it will not be shown again.
            </p>
            <div className="mt-3 flex flex-wrap items-center gap-3">
              <code className="break-all rounded-lg bg-[rgba(140,175,228,0.08)] px-3 py-2 font-mono text-base tracking-wider text-[var(--bm-fg)]">
                {created.secret}
              </code>
              <button type="button" className={secondary} onClick={copy}>
                {copied ? "Copied" : "Copy"}
              </button>
              <button type="button" className={secondary} onClick={() => setCreated(null)}>
                Done
              </button>
            </div>
          </div>
        ) : null}
      </form>

      {error ? (
        <p className="text-sm text-red-400" role="alert">
          {error}
        </p>
      ) : null}

      <section className="rounded-2xl border border-[var(--bm-border)] bg-[var(--bm-surface)] p-6">
        <h2 className="text-base font-semibold text-[var(--bm-fg)]">Devices with access</h2>
        {list === null ? (
          <p className="mt-3 text-sm text-[var(--bm-fg-muted)]">Loading…</p>
        ) : list.length === 0 ? (
          <p className="mt-3 text-sm text-[var(--bm-fg-muted)]">No app passwords yet.</p>
        ) : (
          <ul className="mt-3 divide-y divide-[var(--bm-border)]">
            {list.map((item) => (
              <li key={item.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div className="min-w-0">
                  <p className="truncate text-sm font-medium text-[var(--bm-fg)]">{item.label}</p>
                  <p className="text-xs text-[var(--bm-fg-muted)]">
                    Made {when(item.createdAt)} · last used {when(item.lastUsedAt)}
                  </p>
                </div>
                <button type="button" className={secondary} disabled={busy} onClick={() => revoke(item)}>
                  Revoke
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

"use client";

import { type FormEvent, useEffect, useState } from "react";
import { getBrowserJmapClient } from "@/lib/jmap/client";
import {
  type ForwardingResult,
  getForwarding,
  reasonText,
  setForwarding,
  verifyForwarding,
} from "@/lib/mail/forwarding";

type Status =
  | { kind: "loading" }
  | { kind: "ready" }
  | { kind: "busy" }
  | { kind: "done"; message: string }
  | { kind: "error"; message: string };

const field =
  "w-full rounded-xl border border-[var(--bm-border)] bg-[rgba(140,175,228,0.08)] px-4 py-2.5 text-sm text-[var(--bm-fg)] outline-none transition focus:border-[rgba(91,180,255,0.42)] focus:ring-2 focus:ring-[rgba(91,180,255,0.18)]";
const label = "mb-1.5 block text-xs font-medium uppercase tracking-[0.16em] text-[var(--bm-fg-muted)]";
const primary =
  "inline-flex rounded-full bg-[linear-gradient(135deg,var(--bm-brand),var(--bm-accent))] px-5 py-2.5 text-sm font-semibold text-slate-950 shadow-[0_18px_40px_rgba(43,149,255,0.22)] transition hover:brightness-105 disabled:opacity-60";
const secondary =
  "inline-flex rounded-full border border-[var(--bm-border)] px-5 py-2.5 text-sm font-medium text-[var(--bm-fg)] transition hover:bg-[rgba(140,175,228,0.08)] disabled:opacity-60";

export function ForwardingForm() {
  const [state, setState] = useState<ForwardingResult | null>(null);
  const [address, setAddress] = useState("");
  const [keepCopy, setKeepCopy] = useState(true);
  const [code, setCode] = useState("");
  const [status, setStatus] = useState<Status>({ kind: "loading" });

  function show(next: ForwardingResult) {
    setState(next);
    setKeepCopy(next.keepCopy);
    setAddress(next.pendingAddress ?? next.address ?? "");
  }

  // biome-ignore lint/correctness/useExhaustiveDependencies: load once on mount
  useEffect(() => {
    let live = true;
    getBrowserJmapClient()
      .then(getForwarding)
      .then((f) => {
        if (!live) return;
        show(f);
        setStatus({ kind: "ready" });
      })
      .catch(() => live && setStatus({ kind: "error", message: "Could not load your forwarding settings." }));
    return () => {
      live = false;
    };
  }, []);

  async function run(action: () => Promise<ForwardingResult>, success: (r: ForwardingResult) => string) {
    setStatus({ kind: "busy" });
    try {
      const r = await action();
      setState(r);
      setKeepCopy(r.keepCopy);
      if (r.ok) {
        setCode("");
        setStatus({ kind: "done", message: success(r) });
      } else {
        setStatus({ kind: "error", message: reasonText(r.reason) });
      }
    } catch {
      setStatus({ kind: "error", message: "Could not reach the mail server. Try again." });
    }
  }

  async function save(event: FormEvent) {
    event.preventDefault();
    const client = await getBrowserJmapClient();
    await run(
      () => setForwarding(client, address.trim(), keepCopy),
      (r) => (r.pendingAddress ? `We sent a code to ${r.pendingAddress}. Enter it below.` : "Saved."),
    );
  }

  async function verify(event: FormEvent) {
    event.preventDefault();
    const client = await getBrowserJmapClient();
    await run(() => verifyForwarding(client, code), (r) => `Forwarding to ${r.address} is on.`);
  }

  async function stop() {
    const client = await getBrowserJmapClient();
    await run(() => setForwarding(client, null), () => "Forwarding is off.");
    setAddress("");
  }

  const busy = status.kind === "loading" || status.kind === "busy";

  return (
    <div className="mt-10 space-y-6">
      <form
        onSubmit={save}
        className="space-y-6 rounded-2xl border border-[var(--bm-border)] bg-[var(--bm-surface)] p-6"
      >
        <p className="text-sm text-[var(--bm-fg)]">
          {state?.verified && state.address ? (
            <>
              Forwarding to <strong>{state.address}</strong>
              {state.keepCopy ? ", with a copy kept here." : ". No copy is kept here."}
            </>
          ) : (
            "Nothing is forwarded."
          )}
        </p>

        <div>
          <label htmlFor="forward-address" className={label}>
            Forward to
          </label>
          <input
            id="forward-address"
            type="email"
            autoComplete="email"
            value={address}
            maxLength={320}
            disabled={busy}
            placeholder="you@example.com"
            onChange={(e) => setAddress(e.target.value)}
            className={field}
          />
        </div>

        <label className="flex cursor-pointer items-center gap-3 text-sm text-[var(--bm-fg)]">
          <input
            type="checkbox"
            checked={keepCopy}
            disabled={busy}
            onChange={(e) => setKeepCopy(e.target.checked)}
            className="h-4 w-4 cursor-pointer accent-[var(--bm-brand)]"
          />
          Keep a copy in this mailbox
        </label>

        <p className="text-xs text-[var(--bm-fg-muted)]">
          A new address gets an email with a 6-digit code. Nothing is forwarded there until you enter it.
        </p>

        <div className="flex flex-wrap items-center gap-3">
          <button type="submit" disabled={busy} className={primary}>
            {state?.verified && address.trim().toLowerCase() === state.address?.toLowerCase() ? "Save" : "Send code"}
          </button>
          {state?.verified && (
            <button type="button" disabled={busy} onClick={stop} className={secondary}>
              Stop forwarding
            </button>
          )}
        </div>
      </form>

      {state?.pendingAddress && (
        <form
          onSubmit={verify}
          className="space-y-4 rounded-2xl border border-[var(--bm-border)] bg-[var(--bm-surface)] p-6"
        >
          <div>
            <label htmlFor="forward-code" className={label}>
              Code sent to {state.pendingAddress}
            </label>
            <input
              id="forward-code"
              type="text"
              inputMode="numeric"
              autoComplete="one-time-code"
              pattern="[0-9]{6}"
              maxLength={6}
              value={code}
              disabled={busy}
              placeholder="123456"
              onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))}
              className={`${field} max-w-[12rem] tracking-[0.3em]`}
            />
          </div>
          <p className="text-xs text-[var(--bm-fg-muted)]">The code works for 30 minutes.</p>
          <button type="submit" disabled={busy || code.length !== 6} className={primary}>
            Turn on forwarding
          </button>
        </form>
      )}

      <output aria-live="polite" className="text-sm text-[var(--bm-fg-muted)]">
        {status.kind === "loading" && "Loading…"}
        {status.kind === "done" && status.message}
        {status.kind === "error" && <span className="text-[#ff9b9b]">{status.message}</span>}
      </output>
    </div>
  );
}

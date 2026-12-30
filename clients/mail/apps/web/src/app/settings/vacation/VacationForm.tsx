"use client";

import { type FormEvent, useEffect, useState } from "react";
import { getBrowserJmapClient } from "@/lib/jmap/client";
import {
  getVacation,
  setVacation,
  toLocalInput,
  toUtcDate,
  type VacationResponse,
  validateVacation,
} from "@/lib/mail/vacation";

type Status =
  | { kind: "loading" }
  | { kind: "ready" }
  | { kind: "saving" }
  | { kind: "saved" }
  | { kind: "error"; message: string };

const field =
  "w-full rounded-xl border border-[var(--bm-border)] bg-[rgba(140,175,228,0.08)] px-4 py-2.5 text-sm text-[var(--bm-fg)] outline-none transition focus:border-[rgba(91,180,255,0.42)] focus:ring-2 focus:ring-[rgba(91,180,255,0.18)]";
const label = "mb-1.5 block text-xs font-medium uppercase tracking-[0.16em] text-[var(--bm-fg-muted)]";

export function VacationForm() {
  const [enabled, setEnabled] = useState(false);
  const [subject, setSubject] = useState("");
  const [message, setMessage] = useState("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [status, setStatus] = useState<Status>({ kind: "loading" });

  function show(v: VacationResponse) {
    setEnabled(v.isEnabled);
    setSubject(v.subject ?? "");
    setMessage(v.textBody ?? "");
    setFrom(toLocalInput(v.fromDate));
    setTo(toLocalInput(v.toDate));
  }

  // biome-ignore lint/correctness/useExhaustiveDependencies: load once on mount
  useEffect(() => {
    let live = true;
    getBrowserJmapClient()
      .then(getVacation)
      .then((v) => {
        if (!live) return;
        show(v);
        setStatus({ kind: "ready" });
      })
      .catch(() => live && setStatus({ kind: "error", message: "Could not load your out-of-office reply." }));
    return () => {
      live = false;
    };
  }, []);

  async function save(event: FormEvent) {
    event.preventDefault();
    const next: VacationResponse = {
      isEnabled: enabled,
      subject: subject.trim() || null,
      textBody: message.trim() ? message : null,
      htmlBody: null,
      fromDate: toUtcDate(from),
      toDate: toUtcDate(to),
    };
    const problem = validateVacation(next);
    if (problem) {
      setStatus({ kind: "error", message: problem });
      return;
    }
    setStatus({ kind: "saving" });
    try {
      show(await setVacation(await getBrowserJmapClient(), next));
      setStatus({ kind: "saved" });
    } catch {
      setStatus({ kind: "error", message: "Could not save. Check the dates and try again." });
    }
  }

  const busy = status.kind === "loading" || status.kind === "saving";

  return (
    <form
      onSubmit={save}
      className="mt-10 space-y-6 rounded-2xl border border-[var(--bm-border)] bg-[var(--bm-surface)] p-6"
    >
      <label className="flex cursor-pointer items-center justify-between gap-4">
        <span>
          <span className="block text-base font-medium text-[var(--bm-fg)]">Out of office</span>
          <span className="block text-sm text-[var(--bm-fg-muted)]">
            Each sender gets one reply every 7 days. Mailing lists and automatic mail get none.
          </span>
        </span>
        <input
          type="checkbox"
          role="switch"
          aria-checked={enabled}
          checked={enabled}
          disabled={busy}
          onChange={(e) => setEnabled(e.target.checked)}
          className="h-5 w-9 shrink-0 cursor-pointer accent-[var(--bm-brand)]"
        />
      </label>

      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="vacation-from" className={label}>
            Starts
          </label>
          <input
            id="vacation-from"
            type="datetime-local"
            value={from}
            disabled={busy}
            onChange={(e) => setFrom(e.target.value)}
            className={field}
          />
        </div>
        <div>
          <label htmlFor="vacation-to" className={label}>
            Ends
          </label>
          <input
            id="vacation-to"
            type="datetime-local"
            value={to}
            disabled={busy}
            onChange={(e) => setTo(e.target.value)}
            className={field}
          />
        </div>
      </div>
      <p className="-mt-3 text-xs text-[var(--bm-fg-muted)]">
        Leave the dates empty to reply from now until you switch it off.
      </p>

      <div>
        <label htmlFor="vacation-subject" className={label}>
          Subject
        </label>
        <input
          id="vacation-subject"
          type="text"
          value={subject}
          maxLength={998}
          disabled={busy}
          placeholder="Auto: (their subject)"
          onChange={(e) => setSubject(e.target.value)}
          className={field}
        />
      </div>

      <div>
        <label htmlFor="vacation-message" className={label}>
          Message
        </label>
        <textarea
          id="vacation-message"
          rows={6}
          value={message}
          disabled={busy}
          placeholder="I'm away until Monday and will reply when I'm back."
          onChange={(e) => setMessage(e.target.value)}
          className={`${field} resize-y`}
        />
      </div>

      <div className="flex flex-wrap items-center gap-4">
        <button
          type="submit"
          disabled={busy}
          className="inline-flex rounded-full bg-[linear-gradient(135deg,var(--bm-brand),var(--bm-accent))] px-5 py-2.5 text-sm font-semibold text-slate-950 shadow-[0_18px_40px_rgba(43,149,255,0.22)] transition hover:brightness-105 disabled:opacity-60"
        >
          {status.kind === "saving" ? "Saving…" : "Save"}
        </button>
        <output aria-live="polite" className="text-sm text-[var(--bm-fg-muted)]">
          {status.kind === "loading" && "Loading…"}
          {status.kind === "saved" && "Saved."}
          {status.kind === "error" && <span className="text-[#ff9b9b]">{status.message}</span>}
        </output>
      </div>
    </form>
  );
}

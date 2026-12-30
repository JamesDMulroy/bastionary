const snoozeOptions = ["1 hour", "3 hours", "Tomorrow", "Next week"];

export function SnoozeSection() {
  return (
    <section className="mt-10">
      <p className="mb-3 text-xs uppercase tracking-[0.2em] text-[var(--bm-fg-muted)]">
        Snooze Defaults
      </p>

      <div className="max-w-sm rounded-2xl border border-[var(--bm-border)] bg-[var(--bm-surface)] p-5">
        <label htmlFor="snooze-default" className="sr-only">
          Snooze default duration
        </label>
        <select
          id="snooze-default"
          defaultValue="1 hour"
          className="w-full rounded-xl border border-[var(--bm-border)] bg-[rgba(140,175,228,0.08)] px-4 py-2.5 text-sm text-[var(--bm-fg)] outline-none transition focus:border-[rgba(91,180,255,0.42)] focus:ring-2 focus:ring-[rgba(91,180,255,0.18)]"
        >
          {snoozeOptions.map((option) => (
            <option key={option} value={option}>
              {option}
            </option>
          ))}
        </select>
      </div>
    </section>
  );
}

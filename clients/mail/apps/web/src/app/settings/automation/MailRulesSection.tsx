import { RulesList } from "./RulesList";

export function MailRulesSection() {
  return (
    <section className="mt-10">
      <div className="mb-4 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="mb-3 text-xs uppercase tracking-[0.2em] text-[var(--bm-fg-muted)]">
            Mail Rules
          </p>
          <p className="text-sm text-[var(--bm-fg-muted)]">
            Keep recurring mail organized before it reaches your inbox.
          </p>
        </div>

        <button
          type="button"
          className="inline-flex self-start rounded-full bg-[linear-gradient(135deg,var(--bm-brand),var(--bm-accent))] px-5 py-2.5 text-sm font-semibold text-slate-950 shadow-[0_18px_40px_rgba(43,149,255,0.22)] transition hover:brightness-105"
        >
          Create Rule
        </button>
      </div>

      <RulesList />
    </section>
  );
}

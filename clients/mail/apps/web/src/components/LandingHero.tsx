export default function LandingHero() {
  return (
    <section className="mx-auto flex w-full max-w-3xl flex-col items-center px-6 py-24 text-center">
      <p className="text-xs font-semibold uppercase tracking-[0.18em] text-[var(--bm-brand)]">
        Self-hosted email for people who own their domain
      </p>
      <h1 className="mt-4 text-5xl font-bold tracking-[-0.03em] text-[var(--bm-fg)]">Bastionary Mail</h1>
      <p className="mt-6 max-w-xl text-base leading-relaxed text-[var(--bm-fg-muted)]">
        A modern, privacy-focused email client suite for web, iOS, and Android. Your mail lives on
        infrastructure you control — no ads, no per-seat licensing, no proprietary lock-in.
      </p>
      <div className="mt-10 flex flex-wrap items-center justify-center gap-4">
        <a
          href="/login"
          className="rounded-lg bg-[var(--bm-brand)] px-6 py-3 text-sm font-semibold text-[#04101f] transition hover:bg-[var(--bm-brand-strong)]"
        >
          Open your inbox
        </a>
        <a
          href="#features"
          className="rounded-lg border border-[var(--bm-border-strong)] px-6 py-3 text-sm font-semibold text-[var(--bm-fg)] transition hover:border-[var(--bm-brand)]"
        >
          See features
        </a>
      </div>
    </section>
  );
}

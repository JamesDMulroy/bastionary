import Link from "next/link";

export default function NotFound() {
  return (
    <main className="min-h-screen bg-[var(--bm-bg)] px-6 py-16 text-[var(--bm-fg)]">
      <div className="mx-auto flex min-h-[calc(100vh-8rem)] max-w-6xl items-center justify-center">
        <div className="w-full max-w-lg rounded-[2rem] border border-[var(--bm-border)] bg-[var(--bm-surface)] p-10 shadow-[var(--bm-shadow)] backdrop-blur">
          <div className="text-center">
            <p className="text-7xl font-semibold tracking-[-0.08em] text-[var(--bm-fg-muted)]">
              404
            </p>
            <h1 className="mt-4 text-3xl font-semibold tracking-[-0.03em] text-[var(--bm-fg)]">
              Page not found
            </h1>
            <p className="mt-4 text-base leading-7 text-[var(--bm-fg-muted)]">
              The page you&apos;re looking for doesn&apos;t exist or has moved.
            </p>
          </div>

          <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:justify-center">
            <Link
              href="/inbox"
              className="inline-flex items-center justify-center rounded-full bg-[linear-gradient(135deg,_var(--bm-brand),_var(--bm-accent))] px-6 py-3 text-sm font-semibold text-slate-950 transition hover:brightness-110"
            >
              Go to Inbox
            </Link>
            <Link
              href="/login"
              className="inline-flex items-center justify-center rounded-full border border-[var(--bm-border)] px-6 py-3 text-sm font-medium text-[var(--bm-fg-muted)] transition hover:text-[var(--bm-fg)]"
            >
              Go to Login
            </Link>
          </div>
        </div>
      </div>
    </main>
  );
}

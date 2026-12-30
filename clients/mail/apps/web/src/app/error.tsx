"use client";

import { useEffect } from "react";

type GlobalErrorProps = {
  error: Error & { digest?: string };
  reset: () => void;
};

export default function ErrorPage({ error, reset }: GlobalErrorProps) {
  const supportReference = typeof error.digest === "string" && /^[A-Za-z0-9_-]{1,64}$/.test(error.digest)
    ? error.digest
    : null;

  useEffect(() => {
    if (supportReference) {
      console.error("Bastionary Mail route failed; support reference:", supportReference);
    } else {
      console.error("Bastionary Mail route failed.");
    }
  }, [supportReference]);

  return (
    <div className="flex min-h-screen items-center justify-center bg-[radial-gradient(circle_at_top,rgba(91,180,255,0.18),transparent_34%),linear-gradient(180deg,rgba(11,21,36,0.94),var(--bm-bg))] px-6 py-12 text-[var(--bm-fg)]">
      <div className="w-full max-w-lg rounded-[2rem] border border-[var(--bm-border)] bg-[var(--bm-surface)] p-8 shadow-[var(--bm-shadow)] backdrop-blur-xl sm:p-10">
        <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full border border-[rgba(255,124,157,0.28)] bg-[rgba(255,124,157,0.12)] text-[var(--bm-danger)]">
          <svg
            aria-hidden="true"
            viewBox="0 0 24 24"
            className="h-8 w-8"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="M12 3.75 21 19.5H3L12 3.75Z" />
            <path d="M12 9v4.5" />
            <circle cx="12" cy="16.5" r="0.75" fill="currentColor" stroke="none" />
          </svg>
        </div>

        <div className="mt-6 text-center">
          <h1 className="text-3xl font-semibold tracking-[-0.02em] text-[var(--bm-fg)]">
            Something went wrong
          </h1>
          <p className="mt-3 text-sm leading-6 text-[var(--bm-fg-muted)]">
            An unexpected error occurred. Try again or reload the page.
          </p>
        </div>

        {supportReference ? (
          <div className="mt-6 rounded-2xl border border-[var(--bm-border)] bg-[rgba(8,17,31,0.72)] px-4 py-3 text-left">
            <p className="text-xs font-medium uppercase tracking-[0.18em] text-[var(--bm-fg-muted)]">
              Support Reference
            </p>
            <code className="mt-2 block overflow-x-auto font-mono text-sm text-[var(--bm-fg)]">
              {supportReference}
            </code>
          </div>
        ) : null}

        <div className="mt-8 flex flex-col gap-3 sm:flex-row">
          <button
            type="button"
            onClick={reset}
            className="inline-flex flex-1 items-center justify-center rounded-full bg-[linear-gradient(135deg,var(--bm-brand),var(--bm-accent))] px-5 py-3 text-sm font-semibold text-[#04111f] transition hover:brightness-110 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--bm-brand)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--bm-bg)]"
          >
            Try Again
          </button>
          <button
            type="button"
            onClick={() => window.location.reload()}
            className="inline-flex flex-1 items-center justify-center rounded-full border border-[var(--bm-border)] bg-[rgba(255,255,255,0.02)] px-5 py-3 text-sm font-semibold text-[var(--bm-fg)] transition hover:border-[rgba(140,175,228,0.28)] hover:bg-[rgba(255,255,255,0.04)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--bm-brand)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--bm-bg)]"
          >
            Reload Page
          </button>
        </div>
      </div>
    </div>
  );
}

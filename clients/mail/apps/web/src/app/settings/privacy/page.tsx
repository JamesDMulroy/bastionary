"use client";

import { useEffect, useState } from "react";

const ALWAYS_ON = [
  {
    title: "Remote images and tracking pixels are blocked",
    description:
      "The client's security policy loads images only from this server or from the message itself, so senders cannot see when you open mail.",
  },
  {
    title: "No read receipts",
    description: "This client never sends read receipts.",
  },
  {
    title: "Scripts in mail never run",
    description: "Message HTML is sanitized before display, and links open in a new tab without telling the site where you came from.",
  },
];

export default function PrivacySettingsPage() {
  const [loading, setLoading] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), 4000);
    return () => clearTimeout(t);
  }, [toast]);

  const handleExport = async () => {
    setLoading(true);
    try {
      const res = await fetch("/api/gdpr/export", { method: "POST" });
      if (!res.ok) throw new Error("failed");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "my-data.json";
      a.click();
      URL.revokeObjectURL(url);
      setToast("Your data download has started.");
    } catch {
      setToast("Export failed. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto w-full max-w-4xl">
      <h1 className="text-3xl font-semibold tracking-[-0.02em] text-[var(--bm-fg)]">Privacy</h1>
      <p className="mt-2 max-w-2xl text-sm text-[var(--bm-fg-muted)] sm:text-base">
        These protections are always on. How long mail is kept is set by whoever runs your mail server.
      </p>
      <div className="mt-8 space-y-4">
        {ALWAYS_ON.map((item) => (
          <div
            key={item.title}
            className="rounded-2xl border border-[var(--bm-border)] bg-[var(--bm-surface)] px-5 py-4"
          >
            <h2 className="font-semibold text-[var(--bm-fg)]">{item.title}</h2>
            <p className="mt-1 text-sm text-[var(--bm-fg-muted)]">{item.description}</p>
          </div>
        ))}
      </div>
      <section className="mt-10 rounded-2xl border border-[var(--bm-border)] bg-[var(--bm-surface)] p-5">
        <h2 className="text-lg font-semibold text-[var(--bm-fg)]">Your Data</h2>
        <p className="mt-2 text-sm text-[var(--bm-fg-muted)]">
          Download a copy of your account data including profile and settings. Email content is not
          included; it stays reachable over IMAP and JMAP.
        </p>
        <button
          type="button"
          onClick={handleExport}
          disabled={loading}
          className="mt-4 rounded-full bg-[var(--bm-brand)] px-4 py-2 text-sm font-medium text-[#08111f] disabled:opacity-60"
        >
          {loading ? "Preparing export..." : "Download My Data"}
        </button>
        {toast ? (
          <output className="mt-3 block text-sm text-[var(--bm-fg-muted)]">
            {toast}
          </output>
        ) : null}
      </section>
    </div>
  );
}

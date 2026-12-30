import { ForwardingForm } from "./ForwardingForm";

export default function ForwardingSettingsPage() {
  return (
    <div className="mx-auto w-full max-w-3xl">
      <header>
        <h1 className="text-3xl font-semibold tracking-[-0.02em] text-[var(--bm-fg)]">Forwarding</h1>
        <p className="mt-2 max-w-2xl text-sm text-[var(--bm-fg-muted)] sm:text-base">
          Send a copy of every message you receive to another address. Your mail server does the forwarding,
          so it works with this window closed.
        </p>
      </header>
      <ForwardingForm />
    </div>
  );
}

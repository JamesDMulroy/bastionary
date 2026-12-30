import { VacationForm } from "./VacationForm";

export default function VacationSettingsPage() {
  return (
    <div className="mx-auto w-full max-w-3xl">
      <header>
        <h1 className="text-3xl font-semibold tracking-[-0.02em] text-[var(--bm-fg)]">Out of office</h1>
        <p className="mt-2 max-w-2xl text-sm text-[var(--bm-fg-muted)] sm:text-base">
          Reply automatically while you are away. Your mail server sends the reply, so it works with this
          window closed.
        </p>
      </header>
      <VacationForm />
    </div>
  );
}

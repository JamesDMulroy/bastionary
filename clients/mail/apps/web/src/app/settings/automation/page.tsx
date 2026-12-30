import type { CSSProperties } from "react";
import { MailRulesSection } from "./MailRulesSection";
import { SnoozeSection } from "./SnoozeSection";

export default function AutomationSettingsPage() {
  return (
    <div
      className="mx-auto w-full max-w-4xl"
      style={
        {
          "--bm-bg": "#08111f",
          "--bm-surface": "rgba(11,21,36,0.86)",
          "--bm-fg": "#edf4ff",
          "--bm-fg-muted": "#a4b6cf",
          "--bm-border": "rgba(140,175,228,0.16)",
          "--bm-brand": "#5bb4ff",
          "--bm-accent": "#2ae6b8",
        } as CSSProperties
      }
    >
      <header>
        <h1 className="text-3xl font-semibold tracking-[-0.02em] text-[var(--bm-fg)]">
          Automation
        </h1>
        <p className="mt-2 max-w-2xl text-sm text-[var(--bm-fg-muted)] sm:text-base">
          Set rules that sort and label messages, and snooze mail until later.
        </p>
      </header>
      <MailRulesSection />
      <SnoozeSection />
    </div>
  );
}

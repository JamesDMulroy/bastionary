"use client";

import { useTheme } from "@/lib/theme/theme-provider";

export default function ThemeToggle() {
  const { theme, toggleTheme } = useTheme();
  const isDark = theme === "dark";

  return (
    <button
      type="button"
      onClick={toggleTheme}
      aria-pressed={isDark}
      className="inline-flex items-center gap-2 rounded-xl border border-[var(--bm-border)] bg-[var(--bm-surface)] px-3 py-2 text-sm font-medium text-[var(--bm-fg-muted)] transition hover:bg-[rgba(143,210,255,0.08)] hover:text-[var(--bm-fg)]"
    >
      <span aria-hidden="true">{isDark ? "Sun" : "Moon"}</span>
      <span>{isDark ? "Light mode" : "Dark mode"}</span>
    </button>
  );
}

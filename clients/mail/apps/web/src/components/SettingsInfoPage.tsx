import type { CSSProperties, ReactNode } from "react";

export type SettingsInfoSection = {
  heading: string;
  body: ReactNode;
  link?: { href: string; label: string };
};

const PAGE_STYLE = {
  "--bm-surface": "rgba(11,21,36,0.86)",
  "--bm-fg": "#edf4ff",
  "--bm-fg-muted": "#a4b6cf",
  "--bm-border": "rgba(140,175,228,0.16)",
  "--bm-brand": "#5bb4ff",
} as CSSProperties;

/**
 * A settings page that states where a setting really lives on a
 * self-hosted Bastionary install. It never shows sample data.
 */
export function SettingsInfoPage({
  title,
  intro,
  sections,
}: {
  title: string;
  intro: string;
  sections: SettingsInfoSection[];
}) {
  return (
    <div className="mx-auto w-full max-w-4xl" style={PAGE_STYLE}>
      <header>
        <h1 className="text-3xl font-semibold tracking-[-0.02em] text-[var(--bm-fg)]">{title}</h1>
        <p className="mt-2 max-w-2xl text-sm text-[var(--bm-fg-muted)] sm:text-base">{intro}</p>
      </header>
      {sections.map((section) => (
        <section
          key={section.heading}
          className="mt-6 rounded-[1.5rem] border border-[var(--bm-border)] bg-[var(--bm-surface)] p-6"
        >
          <h2 className="text-lg font-semibold text-[var(--bm-fg)]">{section.heading}</h2>
          <div className="mt-2 space-y-2 text-sm text-[var(--bm-fg-muted)]">{section.body}</div>
          {section.link ? (
            <a
              className="mt-4 inline-block text-sm font-medium text-[var(--bm-brand)] underline-offset-4 hover:underline"
              href={section.link.href}
              rel="noopener noreferrer"
            >
              {section.link.label}
            </a>
          ) : null}
        </section>
      ))}
    </div>
  );
}

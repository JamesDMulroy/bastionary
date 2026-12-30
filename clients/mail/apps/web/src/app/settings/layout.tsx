"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type * as React from "react";
import ThemeToggle from "@/components/ThemeToggle";

type SettingsLayoutProps = {
  children: React.ReactNode;
};

const navigationItems = [
  { href: "/settings/access", label: "Access" },
  { href: "/settings/automation", label: "Automation" },
  { href: "/settings/calendar-sync", label: "Calendar sync" },
  { href: "/settings/crypto", label: "Encryption" },
  { href: "/settings/interop", label: "Interoperability" },
  { href: "/settings/migration", label: "Data Migration" },
  { href: "/settings/privacy", label: "Privacy" },
  { href: "/settings/vacation", label: "Out of office" },
  { href: "/settings/forwarding", label: "Forwarding" },
];

function isActivePath(pathname: string, href: string) {
  return pathname === href || pathname.startsWith(`${href}/`);
}

export default function SettingsLayout({ children }: SettingsLayoutProps) {
  const pathname = usePathname();

  return (
    <div className="min-h-screen bg-[var(--bm-bg)] text-[var(--bm-fg)]">
      <div className="grid min-h-screen md:grid-cols-[240px_minmax(0,1fr)]">
        <aside className="border-b border-[var(--bm-border)] bg-[var(--bm-surface)] backdrop-blur-xl md:h-screen md:overflow-y-auto md:border-b-0 md:border-r">
          <div className="flex flex-col gap-6 p-4 md:p-5">
            <div className="md:sticky md:top-0 md:z-10 md:-mx-5 md:border-b md:border-[var(--bm-border)] md:bg-[var(--bm-surface)] md:px-5 md:pb-4 md:pt-5 md:backdrop-blur-xl">
              <Link
                href="/inbox"
                className="inline-flex items-center rounded-xl px-3 py-2 text-sm font-medium text-[var(--bm-fg-muted)] transition hover:bg-[rgba(143,210,255,0.08)] hover:text-[var(--bm-fg)]"
              >
                Back to Inbox
              </Link>
            </div>

            <nav aria-label="Settings" className="space-y-1">
              {navigationItems.map((item) => {
                const active = isActivePath(pathname, item.href);

                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    className={[
                      "block rounded-xl px-3 py-2.5 text-sm font-medium transition",
                      active
                        ? "bg-[rgba(91,180,255,0.14)] text-[var(--bm-brand-strong)] rounded-xl"
                        : "text-[var(--bm-fg-muted)] hover:bg-[rgba(143,210,255,0.08)] hover:text-[var(--bm-fg)] rounded-xl",
                    ].join(" ")}
                  >
                    {item.label}
                  </Link>
                );
              })}
            </nav>
          </div>
        </aside>

        <div className="min-w-0 bg-[linear-gradient(180deg,var(--bm-bg-elevated),var(--bm-bg)]">
          <header className="sticky top-0 z-20 border-b border-[var(--bm-border)] bg-[var(--bm-surface)] backdrop-blur-xl">
            <div className="flex flex-col gap-3 px-4 py-4 sm:px-6 md:flex-row md:items-center md:justify-between md:px-8">
              <div>
                <p className="text-xs font-semibold uppercase tracking-[0.24em] text-[var(--bm-brand)]">
                  Bastionary Mail
                </p>
                <h1 className="mt-1 text-2xl font-semibold text-[var(--bm-fg)]">Settings</h1>
              </div>
              <div className="flex flex-col gap-3 md:flex-row md:items-center md:gap-4">
                <p className="max-w-2xl text-sm text-[var(--bm-fg-muted)]">
                  Privacy, encryption, automation and app access for your self-hosted inbox.
                </p>
                <ThemeToggle />
              </div>
            </div>
          </header>

          <main className="h-[calc(100vh-97px)] overflow-y-auto px-4 py-5 sm:px-6 md:px-8 md:py-8">
            {children}
          </main>
        </div>
      </div>
    </div>
  );
}

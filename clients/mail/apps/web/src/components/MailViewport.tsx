"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ComposerProvider, useComposer } from "./ComposerContext";
import { FolderSidebar } from "./FolderSidebar";
import { KeyboardShortcuts } from "./KeyboardShortcuts";
import { MessageList } from "./MessageList";
import { ReadPane } from "./ReadPane";
import { SearchBar } from "./SearchBar";

function paneFromPath(pathname: string): "folders" | "list" | "read" {
  const segments = pathname.split("/").filter(Boolean);
  if (segments.length >= 3) {
    return "read";
  }
  if (segments.length >= 2) {
    return "list";
  }
  return "folders";
}

function ComposeLauncher() {
  const composer = useComposer();
  return (
    <button
      type="button"
      onClick={() => composer.open("new")}
      className="rounded-full bg-[linear-gradient(135deg,_var(--bm-brand),_var(--bm-accent))] px-5 py-2 text-sm font-semibold text-slate-950 shadow-[var(--bm-shadow)] hover:brightness-110"
    >
      Compose
    </button>
  );
}

export function MailViewport({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const activePane = paneFromPath(pathname);

  return (
    <ComposerProvider>
      <KeyboardShortcuts />
      <div className="flex min-h-screen flex-col">
        <a
          href="#mail-main-content"
          className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-full focus:bg-[var(--bm-brand)] focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-slate-950"
        >
          Skip to main content
        </a>
        <h1 className="sr-only">Bastionary Mail</h1>
        <header className="sticky top-0 z-20 flex flex-col gap-3 border-b border-[var(--bm-border)] bg-[rgba(8,17,31,0.84)] px-4 py-3 backdrop-blur md:flex-row md:items-center md:gap-6 md:px-6">
          <div className="flex items-center justify-between gap-3 md:flex-shrink-0">
            <p className="text-xs font-semibold uppercase tracking-[0.22em] text-[var(--bm-fg-muted)]">
              Bastionary Mail
            </p>
            <div className="flex items-center gap-2">
              <Link
                href="/calendar"
                className="rounded-full border border-[var(--bm-border)] px-4 py-2 text-sm text-[var(--bm-fg-muted)] hover:text-[var(--bm-fg)]"
              >
                Calendar
              </Link>
              <ComposeLauncher />
            </div>
          </div>
          <div className="flex flex-1 items-center justify-center md:justify-start">
            <SearchBar />
          </div>
          <div className="grid grid-cols-3 gap-2 text-xs font-semibold uppercase tracking-[0.18em] text-[var(--bm-fg-muted)] md:hidden">
            <span
              className={activePane === "folders" ? "text-[var(--bm-brand-strong)]" : undefined}
            >
              Folders
            </span>
            <span className={activePane === "list" ? "text-[var(--bm-brand-strong)]" : undefined}>
              Messages
            </span>
            <span className={activePane === "read" ? "text-[var(--bm-brand-strong)]" : undefined}>
              Reader
            </span>
          </div>
        </header>
        <div
          id="mail-main-content"
          // Tablets get two panes (folders plus the list or the open message); three from lg up.
          // The first column is auto: the sidebar owns its (resizable) width.
          className="grid min-h-0 flex-1 md:grid-cols-[auto_minmax(0,1fr)] lg:grid-cols-[auto_minmax(20rem,26rem)_minmax(0,1fr)] xl:grid-cols-[auto_minmax(24rem,30rem)_minmax(0,1fr)]"
        >
          <section
            aria-label="Folders"
            className={activePane === "folders" ? "block min-h-0" : "hidden min-h-0 md:block"}
          >
            <FolderSidebar />
          </section>
          <section
            aria-label="Message list"
            className={
              activePane === "list"
                ? "block min-h-0"
                : activePane === "read"
                  ? "hidden min-h-0 lg:block"
                  : "hidden min-h-0 md:block"
            }
          >
            <MessageList />
          </section>
          <section
            aria-label="Reader"
            className={activePane === "read" ? "block min-h-0" : "hidden min-h-0 lg:block"}
          >
            <ReadPane>{children}</ReadPane>
          </section>
        </div>
      </div>
    </ComposerProvider>
  );
}

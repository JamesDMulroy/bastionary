"use client";

import type { Mailbox } from "@bastionary-mail/core";
import Link from "next/link";
import { useMemo, useState } from "react";
import { KEYWORD_VIEWS, type KeywordViewId } from "@/lib/mail/labels";
import { useMailShell } from "./MailShellContext";

function roleLabel(mailbox: Mailbox): string {
  if (!mailbox.role) {
    return mailbox.name;
  }

  return mailbox.role[0].toUpperCase() + mailbox.role.slice(1);
}

export function FolderSidebar() {
  const { mailboxes, selectedMailboxId } = useMailShell();
  const [collapsedIds, setCollapsedIds] = useState<Set<string>>(new Set());
  const [isCollapsed, setIsCollapsed] = useState(false);
  const [sidebarWidth, setSidebarWidth] = useState(280);

  const grouped = useMemo(() => {
    const children = new Map<string | null, Mailbox[]>();
    for (const mailbox of mailboxes) {
      const key = mailbox.parentId;
      const list = children.get(key) ?? [];
      list.push(mailbox);
      children.set(key, list);
    }
    return children;
  }, [mailboxes]);

  function toggleMailbox(mailboxId: string) {
    setCollapsedIds((current) => {
      const next = new Set(current);
      if (next.has(mailboxId)) {
        next.delete(mailboxId);
      } else {
        next.add(mailboxId);
      }
      return next;
    });
  }

  function handlePointerDown(event: React.PointerEvent<HTMLDivElement>) {
    const startX = event.clientX;
    const startWidth = sidebarWidth;

    function handlePointerMove(moveEvent: PointerEvent) {
      const delta = moveEvent.clientX - startX;
      setSidebarWidth(Math.max(220, Math.min(420, startWidth + delta)));
    }

    function handlePointerUp() {
      window.removeEventListener("pointermove", handlePointerMove);
      window.removeEventListener("pointerup", handlePointerUp);
    }

    window.addEventListener("pointermove", handlePointerMove);
    window.addEventListener("pointerup", handlePointerUp);
  }

  function handleResizeKeyDown(event: React.KeyboardEvent<HTMLDivElement>) {
    if (event.key === "ArrowLeft") {
      event.preventDefault();
      setSidebarWidth((current) => Math.max(220, current - 16));
    } else if (event.key === "ArrowRight") {
      event.preventDefault();
      setSidebarWidth((current) => Math.min(420, current + 16));
    }
  }

  function renderViews(): React.ReactNode {
    return (Object.keys(KEYWORD_VIEWS) as KeywordViewId[]).map((id) => {
      const isSelected = id === selectedMailboxId;
      return (
        <Link
          key={id}
          href={`/inbox/${id}`}
          aria-current={isSelected ? "page" : undefined}
          className={`flex items-center gap-3 rounded-2xl px-3 py-2 pl-10 text-sm transition ${
            isSelected
              ? "bg-[rgba(91,180,255,0.14)] text-[var(--bm-brand-strong)]"
              : "text-[var(--bm-fg-muted)] hover:bg-[rgba(143,210,255,0.08)] hover:text-[var(--bm-fg)]"
          }`}
        >
          <span aria-hidden="true">{id === "starred" ? "★" : "⏰"}</span>
          <span className="truncate">{KEYWORD_VIEWS[id].name}</span>
        </Link>
      );
    });
  }

  function renderBranch(parentId: string | null, depth = 0): React.ReactNode {
    const branch = grouped.get(parentId) ?? [];

    return branch.map((mailbox) => {
      const hasChildren = (grouped.get(mailbox.id)?.length ?? 0) > 0;
      const isCollapsedBranch = collapsedIds.has(mailbox.id);
      const isSelected = mailbox.id === selectedMailboxId;

      return (
        <div key={mailbox.id} className="space-y-1">
          <div
            className={`group flex items-center gap-2 rounded-2xl px-3 py-2 text-sm transition ${
              isSelected
                ? "bg-[rgba(91,180,255,0.14)] text-[var(--bm-brand-strong)]"
                : "text-[var(--bm-fg-muted)] hover:bg-[rgba(143,210,255,0.08)] hover:text-[var(--bm-fg)]"
            }`}
            style={{ paddingLeft: `${depth * 14 + 12}px` }}
          >
            <button
              type="button"
              aria-label={
                hasChildren
                  ? isCollapsedBranch
                    ? "Expand mailbox"
                    : "Collapse mailbox"
                  : "Mailbox"
              }
              className={`flex size-5 items-center justify-center rounded-full text-[10px] ${
                hasChildren ? "bg-[rgba(143,210,255,0.08)]" : "opacity-0"
              }`}
              onClick={() => hasChildren && toggleMailbox(mailbox.id)}
            >
              {hasChildren ? (isCollapsedBranch ? "+" : "−") : ""}
            </button>
            <Link
              href={`/inbox/${mailbox.id}`}
              aria-current={isSelected ? "page" : undefined}
              aria-label={`${roleLabel(mailbox)}${mailbox.unreadEmails ? `, ${mailbox.unreadEmails} unread` : ""}`}
              className="flex min-w-0 flex-1 items-center justify-between gap-3"
            >
              <span className="truncate">{roleLabel(mailbox)}</span>
              <span className="rounded-full bg-[rgba(143,210,255,0.08)] px-2 py-0.5 text-[11px] text-[var(--bm-fg-muted)]">
                {mailbox.unreadEmails}
              </span>
            </Link>
          </div>
          {hasChildren && !isCollapsedBranch ? renderBranch(mailbox.id, depth + 1) : null}
        </div>
      );
    });
  }

  return (
    <aside
      aria-label="Mailboxes"
      // Full width on phones; from md up the grid column follows this width, so dragging
      // or collapsing the sidebar resizes the panes beside it instead of covering them.
      className="relative flex h-full min-h-0 w-full border-r border-[var(--bm-border)] bg-[var(--bm-surface)]/95 backdrop-blur md:w-[var(--bm-sidebar-w)]"
      style={{ "--bm-sidebar-w": `${isCollapsed ? 88 : sidebarWidth}px` } as React.CSSProperties}
    >
      <div className="scrollbar-thin flex min-h-0 flex-1 flex-col overflow-y-auto px-4 py-5">
        <div className="mb-5 flex items-center justify-between gap-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-[var(--bm-fg-muted)]">
              Bastionary
            </p>
            <h2 className="text-lg font-semibold text-[var(--bm-fg)]">Mailboxes</h2>
          </div>
          <button
            type="button"
            className="rounded-full border border-[var(--bm-border)] px-3 py-1 text-xs text-[var(--bm-fg-muted)] hover:border-[var(--bm-border-strong)] hover:text-[var(--bm-fg)]"
            onClick={() => setIsCollapsed((current) => !current)}
          >
            {isCollapsed ? "Expand" : "Collapse"}
          </button>
        </div>
        {isCollapsed ? (
          <div className="space-y-3">
            {mailboxes
              .filter((mailbox) => mailbox.parentId === null)
              .map((mailbox) => (
                <Link
                  key={mailbox.id}
                  href={`/inbox/${mailbox.id}`}
                  aria-current={mailbox.id === selectedMailboxId ? "page" : undefined}
                  aria-label={roleLabel(mailbox)}
                  title={roleLabel(mailbox)}
                  className={`flex items-center justify-center rounded-2xl px-3 py-3 text-xs font-semibold ${
                    mailbox.id === selectedMailboxId
                      ? "bg-[rgba(91,180,255,0.14)] text-[var(--bm-brand-strong)]"
                      : "bg-[rgba(143,210,255,0.06)] text-[var(--bm-fg-muted)]"
                  }`}
                >
                  {(roleLabel(mailbox)[0] ?? "#").toUpperCase()}
                </Link>
              ))}
          </div>
        ) : (
          <div className="space-y-1">
            {mailboxes.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-[var(--bm-border)] px-4 py-6 text-sm text-[var(--bm-fg-muted)]">
                No mailboxes available for this account.
              </div>
            ) : (
              <>
                {renderBranch(null)}
                <div className="my-3 border-t border-[var(--bm-border)]" />
                {renderViews()}
              </>
            )}
          </div>
        )}
      </div>
      <div
        role="separator"
        aria-orientation="vertical"
        aria-label="Resize sidebar"
        tabIndex={0}
        className="absolute right-0 top-0 hidden h-full w-2 cursor-col-resize md:block"
        onPointerDown={handlePointerDown}
        onKeyDown={handleResizeKeyDown}
      />
    </aside>
  );
}

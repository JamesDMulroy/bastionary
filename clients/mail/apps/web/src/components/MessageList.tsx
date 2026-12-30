"use client";

import { archiveEmail, trashEmail } from "@/lib/jmap/actions";
import { getBrowserJmapClient } from "@/lib/jmap/client";
import type { Email } from "@bastionarymail/core";
import { useVirtualizer } from "@tanstack/react-virtual";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useEffectEvent, useRef, useState } from "react";
import { useMailShell } from "./MailShellContext";

const PAGE_SIZE = 50;

function formatRelativeDate(value: string | null): string {
  if (!value) {
    return "";
  }

  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }

  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  }).format(date);
}

function unread(email: Email): boolean {
  return email.keywords.$seen !== true;
}

function mailboxLabel(
  selectedMailboxId: string | null,
  mailboxes: ReturnType<typeof useMailShell>["mailboxes"],
): string {
  if (!selectedMailboxId) {
    return "Inbox";
  }

  const mailbox = mailboxes.find((candidate) => candidate.id === selectedMailboxId);
  return mailbox?.name ?? "Mailbox";
}

export function MessageList() {
  const pathname = usePathname();
  const router = useRouter();
  const {
    accountId,
    selectedMailboxId,
    messages,
    nextPosition,
    total,
    appendMessages,
    mailboxes,
    removeMessage,
  } = useMailShell();
  const parentRef = useRef<HTMLDivElement | null>(null);
  const [loadingMore, setLoadingMore] = useState(false);
  const [dragOffsets, setDragOffsets] = useState<Record<string, number>>({});

  const currentMailboxLabel = mailboxLabel(selectedMailboxId, mailboxes);
  const rowVirtualizer = useVirtualizer({
    count: messages.length,
    getScrollElement: () => parentRef.current,
    estimateSize: () => 96,
    overscan: 10,
  });

  const loadMore = useEffectEvent(async () => {
    if (!accountId || !selectedMailboxId || nextPosition === null || loadingMore) {
      return;
    }

    setLoadingMore(true);
    try {
      const client = await getBrowserJmapClient();
      const query = await client.emailQuery({
        accountId,
        filter: { inMailbox: selectedMailboxId },
        sort: [{ property: "receivedAt", isAscending: false }],
        position: nextPosition,
        limit: PAGE_SIZE,
        calculateTotal: true,
      });

      let page: Email[] = [];
      if (query.ids.length > 0) {
        const response = await client.emailGet({
          accountId,
          ids: query.ids,
          properties: [
            "id",
            "threadId",
            "mailboxIds",
            "keywords",
            "from",
            "to",
            "subject",
            "preview",
            "receivedAt",
            "sentAt",
            "hasAttachment",
            "size",
          ],
          fetchTextBodyValues: false,
          fetchHTMLBodyValues: false,
        });
        const byId = new Map(response.list.map((email) => [email.id, email]));
        page = query.ids
          .map((id) => byId.get(id))
          .filter((email): email is Email => Boolean(email));
      }

      const totalCount = query.total ?? nextPosition + page.length;
      const next = nextPosition + page.length < totalCount ? nextPosition + page.length : null;
      appendMessages(page, next, totalCount);
    } finally {
      setLoadingMore(false);
    }
  });

  useEffect(() => {
    const items = rowVirtualizer.getVirtualItems();
    const last = items.at(-1);
    if (!last) {
      return;
    }

    if (last.index >= messages.length - 8) {
      void loadMore();
    }
  }, [loadMore, messages.length, rowVirtualizer]);

  const selectedMessageId = pathname.split("/").filter(Boolean)[2] ?? null;

  async function runSwipeAction(email: Email, direction: "archive" | "trash") {
    if (!accountId) {
      return;
    }

    if (direction === "archive") {
      await archiveEmail(accountId, email, mailboxes);
    } else {
      await trashEmail(accountId, email, mailboxes);
    }

    removeMessage(email.id);
    router.replace(selectedMailboxId ? `/inbox/${selectedMailboxId}` : "/inbox");
  }

  function beginSwipe(email: Email, event: React.PointerEvent<HTMLAnchorElement>) {
    const startX = event.clientX;
    const startY = event.clientY;

    function handlePointerMove(moveEvent: PointerEvent) {
      const deltaX = moveEvent.clientX - startX;
      const deltaY = Math.abs(moveEvent.clientY - startY);
      if (deltaY > 24) {
        return;
      }
      setDragOffsets((current) => ({
        ...current,
        [email.id]: Math.max(-120, Math.min(120, deltaX)),
      }));
    }

    function handlePointerUp(upEvent: PointerEvent) {
      const deltaX = upEvent.clientX - startX;
      window.removeEventListener("pointermove", handlePointerMove);
      window.removeEventListener("pointerup", handlePointerUp);

      setDragOffsets((current) => ({ ...current, [email.id]: 0 }));

      if (deltaX > 90) {
        void runSwipeAction(email, "archive");
      } else if (deltaX < -90) {
        void runSwipeAction(email, "trash");
      }
    }

    window.addEventListener("pointermove", handlePointerMove);
    window.addEventListener("pointerup", handlePointerUp);
  }

  return (
    <div className="flex h-full min-h-0 flex-col border-r border-[var(--bm-border)] bg-[rgba(9,17,30,0.82)]">
      <div className="border-b border-[var(--bm-border)] px-5 py-4">
        <p className="text-xs font-semibold uppercase tracking-[0.18em] text-[var(--bm-fg-muted)]">
          Mailbox
        </p>
        <h2 className="mt-1 text-lg font-semibold text-[var(--bm-fg)]">{currentMailboxLabel}</h2>
        <p className="mt-1 text-sm text-[var(--bm-fg-muted)]">{total} messages</p>
      </div>
      <div ref={parentRef} className="scrollbar-thin min-h-0 flex-1 overflow-y-auto">
        {messages.length === 0 ? (
          <div className="flex h-full items-center justify-center px-6 text-center text-sm text-[var(--bm-fg-muted)]">
            {selectedMailboxId
              ? "No messages in this mailbox yet."
              : "Select a folder to load mail."}
          </div>
        ) : (
          <ul
            aria-label="Messages"
            className="relative list-none"
            style={{
              height: `${rowVirtualizer.getTotalSize()}px`,
            }}
          >
            {rowVirtualizer.getVirtualItems().map((virtualRow) => {
              const email = messages[virtualRow.index];
              if (!email || !selectedMailboxId) {
                return null;
              }

              const from = email.from?.[0]?.name || email.from?.[0]?.email || "Unknown sender";
              const isSelected = selectedMessageId === email.id;

              return (
                <li
                  key={email.id}
                  className="absolute left-0 top-0 w-full px-3 py-2"
                  style={{ transform: `translateY(${virtualRow.start}px)` }}
                >
                  <div className="group relative">
                    <Link
                      href={`/inbox/${selectedMailboxId}/${email.id}`}
                      aria-current={isSelected ? "page" : undefined}
                      aria-label={`${unread(email) ? "Unread. " : ""}From ${from}: ${email.subject || "(No subject)"}`}
                      className={`block rounded-[1.35rem] border px-4 py-3 transition ${
                        isSelected
                          ? "border-[rgba(91,180,255,0.28)] bg-[rgba(91,180,255,0.12)]"
                          : "border-transparent bg-[rgba(143,210,255,0.03)] hover:border-[var(--bm-border)] hover:bg-[rgba(143,210,255,0.06)]"
                      }`}
                      style={{ transform: `translateX(${dragOffsets[email.id] ?? 0}px)` }}
                      onPointerDown={(event) => beginSwipe(email, event)}
                    >
                      <div className="flex items-start justify-between gap-4">
                        <div className="min-w-0">
                          <p
                            className={`truncate text-sm ${unread(email) ? "font-semibold text-[var(--bm-fg)]" : "text-[var(--bm-fg-muted)]"}`}
                          >
                            {from}
                          </p>
                          <p
                            className={`truncate ${unread(email) ? "font-semibold text-[var(--bm-fg)]" : "text-[var(--bm-fg)]"}`}
                          >
                            {email.subject || "(No subject)"}
                          </p>
                        </div>
                        <div className="shrink-0 text-right text-xs text-[var(--bm-fg-muted)]">
                          <p>{formatRelativeDate(email.receivedAt)}</p>
                          <p>{email.hasAttachment ? "Attachment" : ""}</p>
                        </div>
                      </div>
                      <p className="mt-2 line-clamp-2 text-sm text-[var(--bm-fg-muted)]">
                        {email.preview || "No preview available."}
                      </p>
                    </Link>
                    <div className="pointer-events-none absolute right-4 top-1/2 flex -translate-y-1/2 gap-2 opacity-0 transition group-hover:pointer-events-auto group-hover:opacity-100 group-focus-within:pointer-events-auto group-focus-within:opacity-100">
                      <button
                        type="button"
                        aria-label={`Archive message from ${from}`}
                        onClick={() => void runSwipeAction(email, "archive")}
                        className="rounded-full bg-[rgba(42,230,184,0.18)] px-3 py-1 text-xs font-medium text-[var(--bm-accent)]"
                      >
                        Archive
                      </button>
                      <button
                        type="button"
                        aria-label={`Move message from ${from} to trash`}
                        onClick={() => void runSwipeAction(email, "trash")}
                        className="rounded-full bg-[rgba(255,124,157,0.18)] px-3 py-1 text-xs font-medium text-[var(--bm-danger)]"
                      >
                        Trash
                      </button>
                    </div>
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </div>
      {loadingMore ? (
        <div className="border-t border-[var(--bm-border)] px-4 py-3 text-center text-xs uppercase tracking-[0.16em] text-[var(--bm-fg-muted)]">
          Loading more…
        </div>
      ) : null}
    </div>
  );
}

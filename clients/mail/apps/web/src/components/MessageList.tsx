"use client";

import { archiveEmail, setKeyword, snoozeEmails, trashEmail } from "@/lib/jmap/actions";
import { getBrowserJmapClient } from "@/lib/jmap/client";
import {
  isStarred,
  isUnread,
  isKeywordView,
  KEYWORD_VIEWS,
  viewQueryFilter,
} from "@/lib/mail/labels";
import { snoozeChoices } from "@/lib/mail/snooze";
import type { Email } from "@bastionary-mail/core";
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

function mailboxLabel(
  selectedMailboxId: string | null,
  mailboxes: ReturnType<typeof useMailShell>["mailboxes"],
): string {
  if (!selectedMailboxId) {
    return "Inbox";
  }
  if (isKeywordView(selectedMailboxId)) {
    return KEYWORD_VIEWS[selectedMailboxId].name;
  }

  const mailbox = mailboxes.find((candidate) => candidate.id === selectedMailboxId);
  return mailbox?.name ?? "Mailbox";
}

/** What an empty list says: the Starred and Snoozed views are not folders. */
function emptyViewText(viewId: string): string {
  if (viewId === "starred") {
    return "No starred messages. Star a message to keep it here.";
  }
  if (viewId === "snoozed") {
    return "Nothing snoozed. Snoozed mail returns to your inbox at the time you pick.";
  }
  return "This folder is empty.";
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
    updateMessage,
  } = useMailShell();
  const parentRef = useRef<HTMLDivElement | null>(null);
  const [loadingMore, setLoadingMore] = useState(false);
  const [dragOffsets, setDragOffsets] = useState<Record<string, number>>({});
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
  const [bulkActionRunning, setBulkActionRunning] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  const currentMailboxLabel = mailboxLabel(selectedMailboxId, mailboxes);
  const selectedEmails = messages.filter((email) => selectedIds.has(email.id));
  const allLoadedSelected =
    messages.length > 0 && messages.every((email) => selectedIds.has(email.id));

  useEffect(() => {
    setSelectedIds(selectedMailboxId === null ? new Set() : new Set());
    setActionError(null);
  }, [selectedMailboxId]);
  const rowVirtualizer = useVirtualizer({
    count: messages.length,
    getScrollElement: () => parentRef.current,
    // Rows differ in height (preview length, star and select controls), so each one is
    // measured after it renders; this is only the first guess.
    estimateSize: () => 132,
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
        filter: viewQueryFilter(selectedMailboxId),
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

    try {
      if (direction === "archive") {
        await archiveEmail(accountId, email, mailboxes);
      } else {
        await trashEmail(accountId, email, mailboxes);
      }

      removeMessage(email.id);
      router.replace(selectedMailboxId ? `/inbox/${selectedMailboxId}` : "/inbox");
    } catch {
      setActionError("Could not move the message.");
    }
  }

  async function runReadAction(email: Email) {
    if (!accountId) {
      return;
    }

    try {
      updateMessage(await setKeyword(accountId, email, "$seen", isUnread(email)));
    } catch {
      setActionError("Could not update the message.");
    }
  }

  async function runBulkAction(
    action: "archive" | "trash" | "read" | "unread" | "star" | "snooze",
    until?: Date,
  ) {
    if (!accountId || selectedEmails.length === 0 || (action === "snooze" && !until)) {
      return;
    }

    setBulkActionRunning(true);
    setActionError(null);
    try {
      if (action === "archive" || action === "trash") {
        await Promise.all(
          selectedEmails.map(async (email) => {
            if (action === "archive") {
              await archiveEmail(accountId, email, mailboxes);
            } else {
              await trashEmail(accountId, email, mailboxes);
            }
            removeMessage(email.id);
          }),
        );
      } else if (action === "snooze" && until) {
        await snoozeEmails(
          selectedEmails.map((email) => email.id),
          until,
        );
        for (const email of selectedEmails) {
          removeMessage(email.id);
        }
      } else {
        const keyword = action === "star" ? "$flagged" : "$seen";
        const on = action === "star" || action === "read";
        await Promise.all(
          selectedEmails.map(async (email) => {
            updateMessage(await setKeyword(accountId, email, keyword, on));
          }),
        );
      }
      setSelectedIds(new Set());
    } catch {
      setActionError("Could not complete the bulk action.");
    } finally {
      setBulkActionRunning(false);
    }
  }

  function toggleSelected(emailId: string) {
    setSelectedIds((current) => {
      const next = new Set(current);
      if (next.has(emailId)) {
        next.delete(emailId);
      } else {
        next.add(emailId);
      }
      return next;
    });
  }

  function toggleAllLoaded() {
    setSelectedIds((current) => {
      const next = new Set(current);
      if (allLoadedSelected) {
        for (const email of messages) {
          next.delete(email.id);
        }
      } else {
        for (const email of messages) {
          next.add(email.id);
        }
      }
      return next;
    });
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
      {selectedIds.size > 0 ? (
        <div className="sticky top-0 z-10 flex flex-wrap items-center gap-2 border-b border-[var(--bm-border)] bg-[rgba(9,17,30,0.96)] px-3 py-2">
          <label className="flex items-center gap-2 text-xs text-[var(--bm-fg-muted)]">
            <input
              type="checkbox"
              aria-label="Select all loaded messages"
              checked={allLoadedSelected}
              onChange={toggleAllLoaded}
              disabled={bulkActionRunning}
            />
            {selectedIds.size} selected
          </label>
          <button
            type="button"
            onClick={() => void runBulkAction("archive")}
            disabled={bulkActionRunning}
            className="rounded-full border border-[var(--bm-border)] px-3 py-1 text-xs text-[var(--bm-fg-muted)] hover:bg-[var(--bm-hover)]"
          >
            Archive
          </button>
          <button
            type="button"
            onClick={() => void runBulkAction("trash")}
            disabled={bulkActionRunning}
            className="rounded-full border border-[var(--bm-border)] px-3 py-1 text-xs text-[var(--bm-fg-muted)] hover:bg-[var(--bm-hover)]"
          >
            Delete
          </button>
          <button
            type="button"
            onClick={() => void runBulkAction("read")}
            disabled={bulkActionRunning}
            className="rounded-full border border-[var(--bm-border)] px-3 py-1 text-xs text-[var(--bm-fg-muted)] hover:bg-[var(--bm-hover)]"
          >
            Mark read
          </button>
          <button
            type="button"
            onClick={() => void runBulkAction("unread")}
            disabled={bulkActionRunning}
            className="rounded-full border border-[var(--bm-border)] px-3 py-1 text-xs text-[var(--bm-fg-muted)] hover:bg-[var(--bm-hover)]"
          >
            Mark unread
          </button>
          <button
            type="button"
            onClick={() => void runBulkAction("star")}
            disabled={bulkActionRunning}
            className="rounded-full border border-[var(--bm-border)] px-3 py-1 text-xs text-[var(--bm-fg-muted)] hover:bg-[var(--bm-hover)]"
          >
            Star
          </button>
          <select
            aria-label="Snooze selected messages"
            defaultValue=""
            disabled={bulkActionRunning}
            onChange={(event) => {
              const choice = snoozeChoices(new Date()).find(
                (item) => item.id === event.target.value,
              );
              if (choice) {
                void runBulkAction("snooze", choice.at);
              }
            }}
            className="rounded-full border border-[var(--bm-border)] bg-transparent px-3 py-1 text-xs text-[var(--bm-fg-muted)]"
          >
            <option value="">Snooze</option>
            {snoozeChoices(new Date()).map((choice) => (
              <option key={choice.id} value={choice.id}>
                {choice.label}
              </option>
            ))}
          </select>
          <button
            type="button"
            onClick={() => setSelectedIds(new Set())}
            disabled={bulkActionRunning}
            className="rounded-full border border-[var(--bm-border)] px-3 py-1 text-xs text-[var(--bm-fg-muted)] hover:bg-[var(--bm-hover)]"
          >
            Clear
          </button>
          {actionError ? (
            <p role="alert" className="basis-full text-xs text-red-600">
              {actionError}
            </p>
          ) : null}
        </div>
      ) : actionError ? (
        <p
          role="alert"
          className="border-b border-[var(--bm-border)] px-4 py-2 text-xs text-red-600"
        >
          {actionError}
        </p>
      ) : null}
      <div ref={parentRef} className="scrollbar-thin min-h-0 flex-1 overflow-y-auto">
        {messages.length === 0 ? (
          <div className="flex h-full items-center justify-center px-6 text-center text-sm text-[var(--bm-fg-muted)]">
            {selectedMailboxId ? emptyViewText(selectedMailboxId) : "Select a folder to load mail."}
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
              const unreadMessage = isUnread(email);

              return (
                <li
                  key={email.id}
                  ref={rowVirtualizer.measureElement}
                  data-index={virtualRow.index}
                  className="absolute left-0 top-0 w-full px-3 py-2"
                  style={{ transform: `translateY(${virtualRow.start}px)` }}
                >
                  <div className="group relative">
                    <Link
                      href={`/inbox/${selectedMailboxId}/${email.id}`}
                      aria-current={isSelected ? "page" : undefined}
                      aria-label={`${unreadMessage ? "Unread. " : ""}From ${from}: ${email.subject || "(No subject)"}`}
                      className={`block rounded-[1.35rem] border px-4 py-3 transition ${
                        isSelected
                          ? "border-[rgba(91,180,255,0.28)] bg-[rgba(91,180,255,0.12)]"
                          : "border-transparent bg-[rgba(143,210,255,0.03)] hover:border-[var(--bm-border)] hover:bg-[rgba(143,210,255,0.06)]"
                      }`}
                      style={{ transform: `translateX(${dragOffsets[email.id] ?? 0}px)` }}
                      onPointerDown={(event) => beginSwipe(email, event)}
                    >
                      {/* Checkbox and star sit in a narrow left column, beside the sender, not on a line of their own. */}
                      <div className="flex gap-3">
                        <div className="flex shrink-0 items-center gap-2 self-start">
                          <input
                            type="checkbox"
                            aria-label="Select message"
                            checked={selectedIds.has(email.id)}
                            onClick={(event) => {
                              event.preventDefault();
                              event.stopPropagation();
                            }}
                            onChange={() => toggleSelected(email.id)}
                          />
                          <button
                            type="button"
                            aria-label={isStarred(email) ? "Unstar" : "Star"}
                            aria-pressed={isStarred(email)}
                            onClick={(event) => {
                              event.preventDefault();
                              event.stopPropagation();
                              if (accountId) {
                                void setKeyword(accountId, email, "$flagged", !isStarred(email))
                                  .then(updateMessage)
                                  .catch(() => setActionError("Could not update the message."));
                              }
                            }}
                            className={
                              isStarred(email) ? "text-amber-500" : "text-[var(--bm-fg-muted)]"
                            }
                          >
                            {isStarred(email) ? "★" : "☆"}
                          </button>
                        </div>
                        <div className="min-w-0 flex-1">
                          <div className="flex items-start justify-between gap-4">
                            <div className="min-w-0">
                              <p
                                className={`flex items-center gap-2 truncate text-sm ${unreadMessage ? "font-semibold text-[var(--bm-fg)]" : "text-[var(--bm-fg-muted)]"}`}
                              >
                                {unreadMessage ? (
                                  <span
                                    aria-hidden="true"
                                    className="h-2 w-2 shrink-0 rounded-full bg-[var(--bm-accent)]"
                                  />
                                ) : null}
                                {from}
                              </p>
                              <p
                                className={`truncate ${unreadMessage ? "font-semibold text-[var(--bm-fg)]" : "text-[var(--bm-fg)]"}`}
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
                        </div>
                      </div>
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
                        aria-label={
                          unreadMessage
                            ? `Mark message from ${from} as read`
                            : `Mark message from ${from} as unread`
                        }
                        onClick={() => void runReadAction(email)}
                        className="rounded-full border border-[var(--bm-border)] bg-[rgba(143,210,255,0.08)] px-3 py-1 text-xs font-medium text-[var(--bm-fg-muted)]"
                      >
                        {unreadMessage ? "Mark read" : "Mark unread"}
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

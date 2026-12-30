"use client";

import {
  archiveEmail,
  changeLabels,
  moveEmail,
  setKeyword,
  snoozeEmails,
  trashEmail,
} from "@/lib/jmap/actions";
import type { EmailAddress } from "@bastionary-mail/core";
import { sanitizeHtml } from "@bastionary-mail/core";
import {
  isReservedLabel,
  isStarred,
  isUnread,
  labelToKeyword,
  messageLabels,
} from "@/lib/mail/labels";
import { resolveHtml } from "@/lib/mail/body";
import { snoozeChoices, snoozedUntil } from "@/lib/mail/snooze";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useRef, useState, useTransition } from "react";
import { useComposer } from "./ComposerContext";
import { ConversationThread } from "./ConversationThread";
import { useMailShell } from "./MailShellContext";

function formatAddresses(addresses: EmailAddress[] | null | undefined): string {
  return (addresses ?? [])
    .map((address) => (address.name ? `${address.name} <${address.email}>` : address.email))
    .join(", ");
}

function formatTimestamp(value: string | null): string {
  if (!value) {
    return "—";
  }

  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

export function ReadPane({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [isPending, startTransition] = useTransition();
  const [actionError, setActionError] = useState<string | null>(null);
  const [openMenu, setOpenMenu] = useState<"move" | "snooze" | null>(null);
  const [labelName, setLabelName] = useState("");
  const [customSnooze, setCustomSnooze] = useState("");
  const menuRef = useRef<HTMLDivElement>(null);
  const { accountId, currentEmail, selectedMailboxId, mailboxes, removeMessage, updateMessage } =
    useMailShell();
  const composer = useComposer();

  useEffect(() => {
    if (!openMenu) {
      return;
    }

    function handleDocumentClick(event: MouseEvent) {
      if (event.target instanceof Node && !menuRef.current?.contains(event.target)) {
        setOpenMenu(null);
      }
    }

    function handleDocumentKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpenMenu(null);
      }
    }

    document.addEventListener("mousedown", handleDocumentClick);
    document.addEventListener("keydown", handleDocumentKeyDown);
    return () => {
      document.removeEventListener("mousedown", handleDocumentClick);
      document.removeEventListener("keydown", handleDocumentKeyDown);
    };
  }, [openMenu]);

  const sanitizedHtml = useMemo(() => sanitizeHtml(resolveHtml(currentEmail)), [currentEmail]);

  async function performMailboxAction(kind: "archive" | "trash") {
    if (!accountId || !currentEmail) {
      return;
    }

    setActionError(null);

    try {
      if (kind === "archive") {
        await archiveEmail(accountId, currentEmail, mailboxes);
      } else {
        await trashEmail(accountId, currentEmail, mailboxes);
      }

      removeMessage(currentEmail.id);
      startTransition(() => {
        router.replace(selectedMailboxId ? `/inbox/${selectedMailboxId}` : "/inbox");
      });
    } catch (error: unknown) {
      setActionError(error instanceof Error ? error.message : "Unable to update message.");
    }
  }

  function leaveMessage() {
    if (!currentEmail) {
      return;
    }

    removeMessage(currentEmail.id);
    router.replace(selectedMailboxId ? `/inbox/${selectedMailboxId}` : "/inbox");
  }

  function runAction(action: () => Promise<void>) {
    setActionError(null);
    startTransition(async () => {
      try {
        await action();
      } catch (error: unknown) {
        setActionError(error instanceof Error ? error.message : "Unable to update message.");
      }
    });
  }

  function markUnread() {
    if (!accountId || !currentEmail) {
      return;
    }

    const email = currentEmail;
    runAction(async () => {
      updateMessage(await setKeyword(accountId, email, "$seen", false));
      leaveMessage();
    });
  }

  function toggleStar() {
    if (!accountId || !currentEmail) {
      return;
    }

    const email = currentEmail;
    runAction(async () => {
      updateMessage(await setKeyword(accountId, email, "$flagged", !isStarred(email)));
    });
  }

  function moveTo(mailboxId: string) {
    if (!accountId || !currentEmail) {
      return;
    }

    const email = currentEmail;
    setOpenMenu(null);
    runAction(async () => {
      await moveEmail(accountId, email, mailboxId);
      leaveMessage();
    });
  }

  function snoozeUntil(at: Date) {
    if (!currentEmail) {
      return;
    }

    const email = currentEmail;
    if (at.getTime() <= Date.now()) {
      setActionError("Snooze time must be in the future.");
      return;
    }

    setOpenMenu(null);
    runAction(async () => {
      await snoozeEmails([email.id], at);
      leaveMessage();
    });
  }

  function addLabel() {
    if (!currentEmail) {
      return;
    }

    const name = labelName.trim();
    if (!name || isReservedLabel(name)) {
      setActionError("Enter a non-reserved label name.");
      return;
    }

    const email = currentEmail;
    setLabelName("");
    runAction(async () => {
      await changeLabels([email.id], { add: [name] });
      const keywords = { ...(email.keywords ?? {}) };
      keywords[labelToKeyword(name)] = true;
      updateMessage({ ...email, keywords });
    });
  }

  function removeLabel(name: string) {
    if (!currentEmail) {
      return;
    }

    const email = currentEmail;
    runAction(async () => {
      await changeLabels([email.id], { remove: [name] });
      const keywords = { ...(email.keywords ?? {}) };
      delete keywords[labelToKeyword(name)];
      updateMessage({ ...email, keywords });
    });
  }

  function composeReply(mode: "reply" | "replyAll" | "forward") {
    if (!currentEmail) {
      return;
    }

    composer.open(mode, currentEmail);
  }

  if (!currentEmail) {
    return (
      <div className="flex h-full min-h-0 items-center justify-center bg-[rgba(8,17,31,0.72)] px-6 text-center">
        <div className="max-w-md space-y-3">
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[var(--bm-fg-muted)]">
            Reader
          </p>
          <h2 className="text-2xl font-semibold text-[var(--bm-fg)]">Select a message</h2>
          <p className="text-sm text-[var(--bm-fg-muted)]">
            Pick a message from the list to read it here, then reply, archive, snooze or label it.
          </p>
          {children}
        </div>
      </div>
    );
  }

  return (
    <article className="scrollbar-thin flex h-full min-h-0 flex-col overflow-y-auto bg-[rgba(8,17,31,0.72)]">
      <header className="border-b border-[var(--bm-border)] px-6 py-5">
        {/* Title, toolbar and labels stack left-aligned; a wrapping row pushed them apart on wide screens. */}
        <div className="flex max-w-6xl flex-col items-start gap-4">
          <div className="space-y-2">
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-[var(--bm-fg-muted)]">
              Message
            </p>
            <h1 className="text-2xl font-semibold text-[var(--bm-fg)]">
              {currentEmail.subject || "(No subject)"}
            </h1>
            <p className="text-sm text-[var(--bm-fg-muted)]">
              From {formatAddresses(currentEmail.from)}
            </p>
            <p className="text-sm text-[var(--bm-fg-muted)]">
              To {formatAddresses(currentEmail.to)}
            </p>
          </div>
          {/* Phones: an even three-column grid (nine buttons, three full rows). From sm up the groups wrap as units, never leaving one button alone. */}
          <div className="grid grid-cols-3 gap-2 sm:flex sm:flex-wrap sm:gap-x-4 sm:gap-y-2">
            <div className="contents sm:flex sm:flex-wrap sm:gap-2">
              <button
                type="button"
                className="rounded-full border border-[var(--bm-border)] px-2 py-2 sm:px-4 text-sm text-[var(--bm-fg-muted)] hover:border-[var(--bm-border-strong)] hover:text-[var(--bm-fg)]"
                onClick={() => composeReply("reply")}
              >
                Reply
              </button>
              <button
                type="button"
                className="rounded-full border border-[var(--bm-border)] px-2 py-2 sm:px-4 text-sm text-[var(--bm-fg-muted)] hover:border-[var(--bm-border-strong)] hover:text-[var(--bm-fg)]"
                onClick={() => composeReply("replyAll")}
              >
                Reply all
              </button>
              <button
                type="button"
                className="rounded-full border border-[var(--bm-border)] px-2 py-2 sm:px-4 text-sm text-[var(--bm-fg-muted)] hover:border-[var(--bm-border-strong)] hover:text-[var(--bm-fg)]"
                onClick={() => composeReply("forward")}
              >
                Forward
              </button>
            </div>
            <div className="contents sm:flex sm:flex-wrap sm:gap-2">
              <button
                type="button"
                className="rounded-full bg-[rgba(42,230,184,0.18)] px-4 py-2 text-sm font-medium text-[var(--bm-accent)]"
                disabled={isPending}
                onClick={() => void performMailboxAction("archive")}
              >
                Archive
              </button>
              <button
                type="button"
                className="rounded-full bg-[rgba(255,124,157,0.18)] px-4 py-2 text-sm font-medium text-[var(--bm-danger)]"
                disabled={isPending}
                onClick={() => void performMailboxAction("trash")}
              >
                Delete
              </button>
            </div>
            <div className="contents sm:flex sm:flex-wrap sm:gap-2">
              <button
                type="button"
                className="rounded-full border border-[var(--bm-border)] px-2 py-2 sm:px-4 text-sm text-[var(--bm-fg-muted)] hover:border-[var(--bm-border-strong)] hover:text-[var(--bm-fg)]"
                aria-label={isStarred(currentEmail) ? "Unstar" : "Star"}
                aria-pressed={isStarred(currentEmail)}
                disabled={isPending}
                onClick={() => toggleStar()}
              >
                <span className={isStarred(currentEmail) ? "text-amber-500" : undefined}>
                  {isStarred(currentEmail) ? <>&#9733;</> : <>&#9734;</>}
                </span>{" "}
                Star
              </button>
              <button
                type="button"
                className="rounded-full border border-[var(--bm-border)] px-2 py-2 sm:px-4 text-sm text-[var(--bm-fg-muted)] hover:border-[var(--bm-border-strong)] hover:text-[var(--bm-fg)]"
                aria-label="Mark unread"
                aria-pressed={isUnread(currentEmail)}
                disabled={isPending}
                onClick={() => markUnread()}
              >
                Unread
              </button>
              <div ref={menuRef} className="relative grid sm:block">
                <button
                  type="button"
                  className="rounded-full border border-[var(--bm-border)] px-2 py-2 sm:px-4 text-sm text-[var(--bm-fg-muted)] hover:border-[var(--bm-border-strong)] hover:text-[var(--bm-fg)]"
                  aria-haspopup="menu"
                  aria-expanded={openMenu === "move"}
                  disabled={isPending}
                  onClick={() => setOpenMenu(openMenu === "move" ? null : "move")}
                >
                  Move
                </button>
                {openMenu === "move" ? (
                  <div
                    className="absolute right-0 z-20 mt-2 min-w-48 rounded-xl border border-[var(--bm-border)] bg-[var(--bm-surface)] p-2 shadow-lg"
                    role="menu"
                  >
                    {mailboxes
                      .filter((mailbox) => !currentEmail.mailboxIds[mailbox.id])
                      .map((mailbox) => (
                        <button
                          key={mailbox.id}
                          type="button"
                          className="block w-full rounded-lg px-3 py-2 text-left text-sm text-[var(--bm-fg-muted)] hover:bg-[var(--bm-surface-soft)] hover:text-[var(--bm-fg)]"
                          role="menuitem"
                          disabled={isPending}
                          onClick={() => moveTo(mailbox.id)}
                        >
                          {mailbox.name}
                        </button>
                      ))}
                  </div>
                ) : null}
              </div>
              <div className="relative grid sm:block">
                <button
                  type="button"
                  className="rounded-full border border-[var(--bm-border)] px-2 py-2 sm:px-4 text-sm text-[var(--bm-fg-muted)] hover:border-[var(--bm-border-strong)] hover:text-[var(--bm-fg)]"
                  aria-haspopup="menu"
                  aria-expanded={openMenu === "snooze"}
                  disabled={isPending}
                  onClick={() => setOpenMenu(openMenu === "snooze" ? null : "snooze")}
                >
                  Snooze
                </button>
                {openMenu === "snooze" ? (
                  <div
                    className="absolute right-0 z-20 mt-2 min-w-64 rounded-xl border border-[var(--bm-border)] bg-[var(--bm-surface)] p-2 shadow-lg"
                    role="menu"
                  >
                    {snoozeChoices(new Date()).map((choice) => (
                      <button
                        key={choice.id}
                        type="button"
                        className="block w-full rounded-lg px-3 py-2 text-left text-sm text-[var(--bm-fg-muted)] hover:bg-[var(--bm-surface-soft)] hover:text-[var(--bm-fg)]"
                        role="menuitem"
                        disabled={isPending}
                        onClick={() => snoozeUntil(choice.at)}
                      >
                        {choice.label} &middot;{" "}
                        {new Intl.DateTimeFormat(undefined, {
                          weekday: "short",
                          hour: "numeric",
                          minute: "2-digit",
                        }).format(choice.at)}
                      </button>
                    ))}
                    <div className="mt-1 border-t border-[var(--bm-border)] pt-2">
                      <label className="block px-3 text-xs text-[var(--bm-fg-muted)]">
                        Pick date &amp; time
                        <input
                          type="datetime-local"
                          value={customSnooze}
                          disabled={isPending}
                          onChange={(event) => setCustomSnooze(event.target.value)}
                          className="mt-1 w-full rounded-lg border border-[var(--bm-border)] bg-[var(--bm-surface-strong)] px-2 py-1 text-sm text-[var(--bm-fg)]"
                        />
                      </label>
                      <button
                        type="button"
                        className="mt-2 w-full rounded-lg border border-[var(--bm-border)] px-3 py-2 text-sm text-[var(--bm-fg-muted)] hover:border-[var(--bm-border-strong)] hover:text-[var(--bm-fg)]"
                        disabled={isPending || !customSnooze}
                        onClick={() => {
                          const at = new Date(customSnooze);
                          if (Number.isNaN(at.getTime())) {
                            setActionError("Choose a valid snooze time.");
                            return;
                          }
                          snoozeUntil(at);
                        }}
                      >
                        Snooze
                      </button>
                    </div>
                  </div>
                ) : null}
              </div>
            </div>
          </div>
          {snoozedUntil(currentEmail.keywords) ? (
            <p className="mt-3 text-sm text-[var(--bm-fg-muted)]">
              Snoozed until{" "}
              {formatTimestamp(snoozedUntil(currentEmail.keywords)?.toISOString() ?? null)}
            </p>
          ) : null}
          <div className="flex flex-wrap items-center gap-2">
            {messageLabels(currentEmail).map((label) => (
              <span
                key={label}
                className="inline-flex items-center gap-1 rounded-full border border-[var(--bm-border)] px-3 py-1 text-xs text-[var(--bm-fg-muted)]"
              >
                {label}
                <button
                  type="button"
                  aria-label={`Remove label ${label}`}
                  disabled={isPending}
                  onClick={() => removeLabel(label)}
                  className="text-[var(--bm-fg-muted)] hover:text-[var(--bm-fg)]"
                >
                  &times;
                </button>
              </span>
            ))}
            <input
              type="text"
              value={labelName}
              disabled={isPending}
              aria-label="Add label"
              placeholder="+ Label"
              onChange={(event) => setLabelName(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter") {
                  event.preventDefault();
                  addLabel();
                }
              }}
              className="w-24 rounded-full border border-[var(--bm-border)] bg-transparent px-3 py-1 text-xs text-[var(--bm-fg)] placeholder:text-[var(--bm-fg-muted)]"
            />
          </div>
        </div>
        {actionError ? <p className="mt-3 text-sm text-[var(--bm-danger)]">{actionError}</p> : null}
      </header>
      <div className="grid max-w-6xl gap-6 px-6 py-6 xl:grid-cols-[minmax(0,1fr)_18rem]">
        <div className="min-w-0 space-y-4">
          {currentEmail ? (
            <div className="overflow-hidden rounded-[1.5rem] border border-[var(--bm-border)] empty:hidden">
              <ConversationThread accountId={accountId} email={currentEmail} />
            </div>
          ) : null}
          <section className="min-w-0 rounded-[1.5rem] border border-[var(--bm-border)] bg-[var(--bm-surface-strong)] p-6 shadow-[var(--bm-shadow)]">
            <div
              className="prose-mail max-w-none"
              // biome-ignore lint/security/noDangerouslySetInnerHtml: email body is sanitized via isomorphic-dompurify before render
              dangerouslySetInnerHTML={{ __html: sanitizedHtml }}
            />
          </section>
        </div>
        <aside className="space-y-4">
          <div className="rounded-[1.5rem] border border-[var(--bm-border)] bg-[var(--bm-surface)] p-5">
            <h2 className="text-sm font-semibold uppercase tracking-[0.16em] text-[var(--bm-fg-muted)]">
              Metadata
            </h2>
            <dl className="mt-4 space-y-3 text-sm">
              <div>
                <dt className="text-[var(--bm-fg-muted)]">Received</dt>
                <dd className="text-[var(--bm-fg)]">{formatTimestamp(currentEmail.receivedAt)}</dd>
              </div>
              <div>
                <dt className="text-[var(--bm-fg-muted)]">Sent</dt>
                <dd className="text-[var(--bm-fg)]">{formatTimestamp(currentEmail.sentAt)}</dd>
              </div>
              <div>
                <dt className="text-[var(--bm-fg-muted)]">Cc</dt>
                <dd className="text-[var(--bm-fg)]">{formatAddresses(currentEmail.cc) || "—"}</dd>
              </div>
              <div>
                <dt className="text-[var(--bm-fg-muted)]">Reply-To</dt>
                <dd className="text-[var(--bm-fg)]">
                  {formatAddresses(currentEmail.replyTo) || "—"}
                </dd>
              </div>
            </dl>
          </div>
          <div className="rounded-[1.5rem] border border-[var(--bm-border)] bg-[var(--bm-surface)] p-5">
            <h2 className="text-sm font-semibold uppercase tracking-[0.16em] text-[var(--bm-fg-muted)]">
              Attachments
            </h2>
            <div className="mt-4 space-y-3">
              {(currentEmail.attachments ?? []).length === 0 ? (
                <p className="text-sm text-[var(--bm-fg-muted)]">No attachments.</p>
              ) : (
                currentEmail.attachments?.map((attachment) => (
                  <a
                    key={
                      attachment.partId ?? attachment.blobId ?? attachment.name ?? attachment.type
                    }
                    href={`/api/jmap/proxy?download=${encodeURIComponent(attachment.blobId ?? "")}&accountId=${encodeURIComponent(
                      accountId ?? "",
                    )}&type=${encodeURIComponent(attachment.type)}&name=${encodeURIComponent(attachment.name ?? "attachment")}`}
                    download={attachment.name ?? "attachment"}
                    className="block rounded-2xl border border-[var(--bm-border)] px-4 py-3 text-sm text-[var(--bm-fg)] hover:border-[var(--bm-border-strong)]"
                  >
                    <p className="font-medium">{attachment.name ?? "Attachment"}</p>
                    <p className="text-xs text-[var(--bm-fg-muted)]">
                      {attachment.type} • {Math.round(attachment.size / 1024)} KB
                    </p>
                  </a>
                ))
              )}
            </div>
          </div>
        </aside>
      </div>
    </article>
  );
}

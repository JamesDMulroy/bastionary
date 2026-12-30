"use client";

import { archiveEmail, trashEmail } from "@/lib/jmap/actions";
import type { Email, EmailAddress } from "@bastionarymail/core";
import { sanitizeHtml } from "@bastionarymail/core";
import { useRouter } from "next/navigation";
import { useMemo, useState, useTransition } from "react";
import { useComposer } from "./ComposerContext";
import { useMailShell } from "./MailShellContext";

function formatAddresses(addresses: EmailAddress[] | null | undefined): string {
  return (addresses ?? [])
    .map((address) => (address.name ? `${address.name} <${address.email}>` : address.email))
    .join(", ");
}

function resolveHtml(email: Email | null): string {
  if (!email) {
    return "";
  }

  const htmlPart = email.htmlBody?.find(
    (part) => part.partId && email.bodyValues[part.partId]?.value,
  );
  if (htmlPart?.partId) {
    return email.bodyValues[htmlPart.partId]?.value ?? "";
  }

  const textPart = email.textBody?.find(
    (part) => part.partId && email.bodyValues[part.partId]?.value,
  );
  if (textPart?.partId) {
    const text = email.bodyValues[textPart.partId]?.value ?? "";
    return text
      .split("\n")
      .map(
        (line) =>
          `<p>${line.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;")}</p>`,
      )
      .join("");
  }

  return "";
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
  const { accountId, currentEmail, selectedMailboxId, mailboxes, removeMessage } = useMailShell();
  const composer = useComposer();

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
            Read Pane
          </p>
          <h2 className="text-2xl font-semibold text-[var(--bm-fg)]">Select a message</h2>
          <p className="text-sm text-[var(--bm-fg-muted)]">
            Preview the full email, inspect attachments, and trigger archive or trash actions
            without exposing bearer tokens to the browser.
          </p>
          {children}
        </div>
      </div>
    );
  }

  return (
    <article className="scrollbar-thin flex h-full min-h-0 flex-col overflow-y-auto bg-[rgba(8,17,31,0.72)]">
      <header className="border-b border-[var(--bm-border)] px-6 py-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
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
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              className="rounded-full border border-[var(--bm-border)] px-4 py-2 text-sm text-[var(--bm-fg-muted)] hover:border-[var(--bm-border-strong)] hover:text-[var(--bm-fg)]"
              onClick={() => composeReply("reply")}
            >
              Reply
            </button>
            <button
              type="button"
              className="rounded-full border border-[var(--bm-border)] px-4 py-2 text-sm text-[var(--bm-fg-muted)] hover:border-[var(--bm-border-strong)] hover:text-[var(--bm-fg)]"
              onClick={() => composeReply("replyAll")}
            >
              Reply all
            </button>
            <button
              type="button"
              className="rounded-full border border-[var(--bm-border)] px-4 py-2 text-sm text-[var(--bm-fg-muted)] hover:border-[var(--bm-border-strong)] hover:text-[var(--bm-fg)]"
              onClick={() => composeReply("forward")}
            >
              Forward
            </button>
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
        </div>
        {actionError ? <p className="mt-3 text-sm text-[var(--bm-danger)]">{actionError}</p> : null}
      </header>
      <div className="grid gap-6 px-6 py-6 xl:grid-cols-[minmax(0,1fr)_18rem]">
        <section className="min-w-0 rounded-[1.5rem] border border-[var(--bm-border)] bg-[var(--bm-surface-strong)] p-6 shadow-[var(--bm-shadow)]">
          <div
            className="prose-mail max-w-none"
            // biome-ignore lint/security/noDangerouslySetInnerHtml: email body is sanitized via isomorphic-dompurify before render
            dangerouslySetInnerHTML={{ __html: sanitizedHtml }}
          />
        </section>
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

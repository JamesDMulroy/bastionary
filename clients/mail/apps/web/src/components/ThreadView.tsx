"use client";

import type { Email } from "@bastionarymail/core";
import { type ThreadNode, type ThreadableMessage, threadMessages } from "@bastionarymail/core";
import Link from "next/link";
import { useMemo } from "react";

interface ThreadViewProps {
  emails: Email[];
  selectedMailboxId: string | null;
  selectedEmailId: string | null;
}

function emailToThreadable(email: Email): ThreadableMessage {
  const messageId = email.messageId?.[0] ?? null;
  return {
    id: email.id,
    messageId,
    inReplyTo: email.inReplyTo ?? null,
    references: email.references ?? null,
    subject: email.subject ?? null,
    receivedAt: email.receivedAt ?? "",
  };
}

function flattenWithDepth(roots: ThreadNode[]): ThreadNode[] {
  const out: ThreadNode[] = [];
  function walk(node: ThreadNode) {
    out.push(node);
    for (const child of node.children) {
      walk(child);
    }
  }
  for (const root of roots) {
    walk(root);
  }
  return out;
}

function formatTimestamp(value: string | null): string {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  }).format(date);
}

function senderLabel(email: Email): string {
  const first = email.from?.[0];
  if (!first) return "Unknown sender";
  return first.name || first.email;
}

export function ThreadView({ emails, selectedMailboxId, selectedEmailId }: ThreadViewProps) {
  const flattened = useMemo(() => {
    if (emails.length === 0) return [] as ThreadNode[];
    const threadable = emails.map(emailToThreadable);
    const roots = threadMessages(threadable);
    return flattenWithDepth(roots);
  }, [emails]);

  const emailById = useMemo(() => {
    const map = new Map<string, Email>();
    for (const email of emails) {
      map.set(email.id, email);
    }
    return map;
  }, [emails]);

  if (flattened.length === 0) {
    return (
      <div className="px-4 py-3 text-sm text-[var(--bm-fg-muted)]">No messages in this thread.</div>
    );
  }

  return (
    <ul className="flex flex-col gap-1">
      {flattened.map((node) => {
        if (!node.message) return null;
        const email = emailById.get(node.message.id);
        if (!email) return null;
        const isSelected = selectedEmailId === email.id;
        const indent = Math.min(node.depth, 6) * 16;
        const href = selectedMailboxId ? `/inbox/${selectedMailboxId}/${email.id}` : "/inbox";
        const unread = email.keywords.$seen !== true;

        return (
          <li key={node.id} style={{ paddingLeft: `${indent}px` }}>
            <Link
              href={href}
              className={`flex items-start justify-between gap-3 rounded-2xl border px-3 py-2 text-sm transition ${
                isSelected
                  ? "border-[rgba(91,180,255,0.32)] bg-[rgba(91,180,255,0.12)]"
                  : "border-transparent hover:border-[var(--bm-border)] hover:bg-[rgba(143,210,255,0.05)]"
              }`}
            >
              <div className="min-w-0 flex-1">
                <p
                  className={`truncate ${
                    unread ? "font-semibold text-[var(--bm-fg)]" : "text-[var(--bm-fg-muted)]"
                  }`}
                >
                  {node.depth > 0 ? (
                    <span className="mr-2 text-[var(--bm-fg-muted)]">↳</span>
                  ) : null}
                  {senderLabel(email)}
                </p>
                <p className="truncate text-xs text-[var(--bm-fg-muted)]">
                  {email.subject || "(No subject)"}
                </p>
              </div>
              <span className="shrink-0 text-xs text-[var(--bm-fg-muted)]">
                {formatTimestamp(email.receivedAt)}
              </span>
            </Link>
          </li>
        );
      })}
    </ul>
  );
}

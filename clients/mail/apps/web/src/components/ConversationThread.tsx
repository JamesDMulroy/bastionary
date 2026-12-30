"use client";

import type { Email, EmailAddress } from "@bastionary-mail/core";
import { sanitizeHtml } from "@bastionary-mail/core";
import { useEffect, useState, type JSX } from "react";
import { getBrowserJmapClient } from "@/lib/jmap/client";
import { resolveHtml } from "@/lib/mail/body";
import { isUnread } from "@/lib/mail/labels";

type Summary = {
  id: string;
  threadId: string;
  mailboxIds: string[];
  keywords: Record<string, true>;
  from: EmailAddress[] | null;
  to: EmailAddress[] | null;
  subject: string;
  sentAt: string;
  receivedAt: string;
  preview: string;
  hasAttachment: boolean;
  size: number;
};

type ThreadResponse = {
  threadId: string;
  emailIds: string[];
  emails: Summary[];
};

type BodyState =
  | { status: "loading" }
  | { status: "loaded"; html: string }
  | { status: "error" };

function senderLabel(addresses: EmailAddress[] | null): string {
  const sender = addresses?.[0];
  return sender?.name?.trim() || sender?.email || "Unknown sender";
}

export function ConversationThread({ accountId, email }: { accountId: string | null; email: Email }): JSX.Element | null {
  const [messages, setMessages] = useState<Summary[]>([]);
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [showEarlier, setShowEarlier] = useState(false);
  const [bodyStates, setBodyStates] = useState<Record<string, BodyState>>({});

  useEffect(() => {
    let cancelled = false;
    setMessages([]);
    setExpandedId(null);
    setShowEarlier(false);
    setBodyStates({});

    void fetch("/api/mail/thread", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ emailId: email.id }),
    })
      .then((response) => {
        if (!response.ok) {
          throw new Error("Failed to load conversation");
        }
        return response.json() as Promise<ThreadResponse>;
      })
      .then((data) => {
        if (cancelled) {
          return;
        }
        setMessages(
          data.emails
            .filter((message) => message.id !== email.id)
            .sort((left, right) => Date.parse(left.receivedAt) - Date.parse(right.receivedAt)),
        );
      })
      .catch(() => {
        if (!cancelled) {
          setMessages([]);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [email.id]);

  if (messages.length === 0) {
    return null;
  }

  const earlierCount = messages.length > 3 ? messages.length - 2 : 0;
  const visibleMessages = earlierCount > 0 && !showEarlier ? messages.slice(-2) : messages;

  const loadBody = async (id: string) => {
    setBodyStates((current) => ({ ...current, [id]: { status: "loading" } }));
    try {
      const client = await getBrowserJmapClient();
      const response = await client.emailGet({
        accountId: accountId ?? undefined,
        ids: [id],
        properties: ["id", "htmlBody", "textBody", "bodyValues"],
        fetchTextBodyValues: true,
        fetchHTMLBodyValues: true,
        maxBodyValueBytes: 256000,
      });
      const loadedEmail = response.list[0];
      if (!loadedEmail) {
        throw new Error("Message not found");
      }
      setBodyStates((current) => ({
        ...current,
        [id]: { status: "loaded", html: sanitizeHtml(resolveHtml(loadedEmail)) },
      }));
    } catch {
      setBodyStates((current) => ({ ...current, [id]: { status: "error" } }));
    }
  };

  const toggleMessage = (id: string) => {
    if (expandedId === id) {
      setExpandedId(null);
      return;
    }
    setExpandedId(id);
    if (!bodyStates[id]) {
      void loadBody(id);
    }
  };

  return (
    <section aria-label="Earlier messages in this conversation" className="bg-[var(--bm-bg)]">
      {earlierCount > 0 && !showEarlier ? (
        <button
          type="button"
          className="w-full border-b border-[var(--bm-border)] px-3 py-3 text-left text-sm text-[var(--bm-accent)] hover:bg-[var(--bm-surface-soft)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--bm-accent)]"
          onClick={() => setShowEarlier(true)}
        >
          {earlierCount} earlier messages
        </button>
      ) : null}
      {visibleMessages.map((message) => {
        const body = bodyStates[message.id];
        const expanded = expandedId === message.id;
        const unread = isUnread({ ...email, keywords: message.keywords });

        return (
          <div key={message.id} className="border-b border-[var(--bm-border)]">
            <button
              type="button"
              aria-expanded={expanded}
              className="block w-full px-3 py-3 text-left hover:bg-[var(--bm-surface-soft)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--bm-accent)]"
              onClick={() => toggleMessage(message.id)}
            >
              <span className="flex items-center justify-between gap-3 text-sm text-[var(--bm-fg)]">
                <span className={unread ? "font-bold" : "font-medium"}>{senderLabel(message.from)}</span>
                <span className="shrink-0 text-xs text-[var(--bm-fg-muted)]">{new Date(message.receivedAt).toLocaleString()}</span>
              </span>
              <span className="mt-1 block truncate text-sm text-[var(--bm-fg-muted)]">{message.preview}</span>
            </button>
            {expanded ? (
              <div className="px-3 pb-3 text-sm text-[var(--bm-fg)]">
                {body?.status === "loading" || !body ? <p>Loading…</p> : null}
                {body?.status === "error" ? <p role="alert">Could not load this message.</p> : null}
                {body?.status === "loaded" ? (
                  <div
                    // biome-ignore lint/security/noDangerouslySetInnerHtml: sanitized by sanitizeHtml
                    dangerouslySetInnerHTML={{ __html: body.html }}
                  />
                ) : null}
              </div>
            ) : null}
          </div>
        );
      })}
    </section>
  );
}

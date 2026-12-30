"use client";

import { getBrowserJmapClient } from "@/lib/jmap/client";
import type { Email } from "@bastionary-mail/core";
import Link from "next/link";
import { useEffect, useId, useRef, useState } from "react";
import { useMailShell } from "./MailShellContext";

interface SearchHit {
  email: Email;
  mailboxId: string | null;
}

const RESULT_PROPERTIES = [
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
];

function pickPrimaryMailboxId(email: Email): string | null {
  const ids = Object.keys(email.mailboxIds);
  return ids[0] ?? null;
}

function formatTimestamp(value: string | null): string {
  if (!value) {
    return "";
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric" }).format(date);
}

export function SearchBar() {
  const { accountId } = useMailShell();
  const inputId = useId();
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchHit[]>([]);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!query.trim() || !accountId) {
      setResults([]);
      setError(null);
      setLoading(false);
      return;
    }

    let active = true;
    const handle = window.setTimeout(async () => {
      setLoading(true);
      setError(null);
      try {
        const client = await getBrowserJmapClient();
        const queryResponse = await client.emailQuery({
          accountId,
          filter: { text: query.trim() },
          sort: [{ property: "receivedAt", isAscending: false }],
          limit: 20,
          calculateTotal: false,
        });

        let hits: SearchHit[] = [];
        if (queryResponse.ids.length > 0) {
          const detail = await client.emailGet({
            accountId,
            ids: queryResponse.ids,
            properties: RESULT_PROPERTIES,
            fetchTextBodyValues: false,
            fetchHTMLBodyValues: false,
          });
          const byId = new Map(detail.list.map((email) => [email.id, email]));
          hits = queryResponse.ids
            .map((id) => byId.get(id))
            .filter((email): email is Email => Boolean(email))
            .map((email) => ({ email, mailboxId: pickPrimaryMailboxId(email) }));
        }

        if (active) {
          setResults(hits);
        }
      } catch (searchError: unknown) {
        if (active) {
          setError(searchError instanceof Error ? searchError.message : "Search failed.");
          setResults([]);
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }, 220);

    return () => {
      active = false;
      window.clearTimeout(handle);
    };
  }, [accountId, query]);

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (!containerRef.current) {
        return;
      }
      if (!containerRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    }

    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  return (
    <div ref={containerRef} className="relative w-full max-w-xl">
      <label htmlFor={inputId} className="sr-only">
        Search mail
      </label>
      <input
        id={inputId}
        type="search"
        autoComplete="off"
        value={query}
        onChange={(event) => {
          setQuery(event.target.value);
          setOpen(true);
        }}
        onFocus={() => setOpen(true)}
        placeholder="Search mail (text, from, subject)"
        className="w-full rounded-full border border-[var(--bm-border)] bg-[rgba(143,210,255,0.06)] px-5 py-2.5 text-sm text-[var(--bm-fg)] outline-none transition focus:border-[var(--bm-border-strong)]"
      />
      {open && query.trim().length > 0 ? (
        <div className="absolute left-0 right-0 top-full z-30 mt-2 max-h-[60vh] overflow-y-auto rounded-2xl border border-[var(--bm-border)] bg-[rgba(8,17,31,0.96)] p-2 shadow-[var(--bm-shadow)] backdrop-blur">
          {loading ? (
            <div className="px-4 py-3 text-sm text-[var(--bm-fg-muted)]">Searching…</div>
          ) : error ? (
            <div className="px-4 py-3 text-sm text-[var(--bm-danger)]">{error}</div>
          ) : results.length === 0 ? (
            <div className="px-4 py-3 text-sm text-[var(--bm-fg-muted)]">No matches yet.</div>
          ) : (
            <ul className="space-y-1">
              {results.map((hit) => {
                const sender =
                  hit.email.from?.[0]?.name || hit.email.from?.[0]?.email || "Unknown sender";
                const target = hit.mailboxId ? `/inbox/${hit.mailboxId}/${hit.email.id}` : "/inbox";
                return (
                  <li key={hit.email.id}>
                    <Link
                      href={target}
                      className="flex flex-col rounded-xl px-3 py-2 text-sm text-[var(--bm-fg)] hover:bg-[rgba(143,210,255,0.08)]"
                      onClick={() => setOpen(false)}
                    >
                      <span className="flex items-center justify-between gap-3">
                        <span className="truncate font-medium">{sender}</span>
                        <span className="shrink-0 text-xs text-[var(--bm-fg-muted)]">
                          {formatTimestamp(hit.email.receivedAt)}
                        </span>
                      </span>
                      <span className="truncate text-sm text-[var(--bm-fg-muted)]">
                        {hit.email.subject || "(No subject)"}
                      </span>
                      <span className="line-clamp-1 text-xs text-[var(--bm-fg-muted)]">
                        {hit.email.preview ?? ""}
                      </span>
                    </Link>
                  </li>
                );
              })}
            </ul>
          )}
        </div>
      ) : null}
    </div>
  );
}

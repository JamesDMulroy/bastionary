"use client";

import { getBrowserJmapClient } from "@/lib/jmap/client";
import { bodyPartForCreate, type Email, type EmailAddress, type Identity, type Mailbox } from "@bastionarymail/core";
import { useEffect, useMemo, useRef, useState } from "react";
import { LexicalBody } from "./LexicalBody";
import { useMailShell } from "./MailShellContext";

export type ComposerMode = "new" | "reply" | "replyAll" | "forward";

export interface ComposerSeed {
  mode: ComposerMode;
  source: Email | null;
}

interface ComposerProps {
  seed: ComposerSeed;
  onClose: () => void;
}

interface DraftField {
  to: string;
  cc: string;
  bcc: string;
  subject: string;
  body: string;
}

function parseAddressList(value: string): EmailAddress[] {
  return value
    .split(/[,;]/)
    .map((entry) => entry.trim())
    .filter((entry) => entry.length > 0)
    .map((entry) => {
      const angleMatch = entry.match(/^(.*?)\s*<\s*([^>]+)\s*>\s*$/);
      if (angleMatch) {
        const [, namePart, emailPart] = angleMatch;
        return { name: namePart?.trim() || null, email: emailPart?.trim() ?? "" };
      }
      return { name: null, email: entry };
    });
}

function findRoleId(mailboxes: Mailbox[], role: NonNullable<Mailbox["role"]>): string | null {
  return mailboxes.find((mailbox) => mailbox.role === role)?.id ?? null;
}

function subjectPrefix(prefix: string, subject: string | null): string {
  if (!subject) {
    return prefix;
  }
  return subject.toLowerCase().startsWith(prefix.toLowerCase()) ? subject : `${prefix} ${subject}`;
}

function quoteBody(source: Email | null): string {
  if (!source) {
    return "";
  }
  const sender = (source.from ?? []).map((address) => address.email).join(", ");
  const when = source.receivedAt ? new Date(source.receivedAt).toLocaleString() : "";
  const preview = (source.preview ?? "").trim();
  return `\n\n\nOn ${when}, ${sender} wrote:\n${preview
    .split("\n")
    .map((line) => `> ${line}`)
    .join("\n")}\n`;
}

function deriveInitialFields(seed: ComposerSeed, identity: Identity | null): DraftField {
  const source = seed.source;
  if (!source) {
    return {
      to: "",
      cc: "",
      bcc: "",
      subject: "",
      body: identity?.textSignature ? `\n\n${identity.textSignature}` : "",
    };
  }

  const replyAddress = source.replyTo?.[0]?.email ?? source.from?.[0]?.email ?? "";

  if (seed.mode === "reply") {
    return {
      to: replyAddress,
      cc: "",
      bcc: "",
      subject: subjectPrefix("Re:", source.subject),
      body: `${quoteBody(source)}${identity?.textSignature ? `\n\n${identity.textSignature}` : ""}`,
    };
  }

  if (seed.mode === "replyAll") {
    const recipients = [...(source.replyTo ?? source.from ?? []), ...(source.to ?? [])]
      .map((address) => address.email)
      .filter((value, index, array) => array.indexOf(value) === index);
    return {
      to: recipients.join(", "),
      cc: (source.cc ?? []).map((address) => address.email).join(", "),
      bcc: "",
      subject: subjectPrefix("Re:", source.subject),
      body: `${quoteBody(source)}${identity?.textSignature ? `\n\n${identity.textSignature}` : ""}`,
    };
  }

  if (seed.mode === "forward") {
    return {
      to: "",
      cc: "",
      bcc: "",
      subject: subjectPrefix("Fwd:", source.subject),
      body: `\n\n---------- Forwarded message ----------\nFrom: ${(source.from ?? [])
        .map((address) => address.email)
        .join(", ")}\nSubject: ${source.subject ?? "(No subject)"}\n\n${source.preview ?? ""}\n${
        identity?.textSignature ? `\n\n${identity.textSignature}` : ""
      }`,
    };
  }

  return {
    to: "",
    cc: "",
    bcc: "",
    subject: "",
    body: identity?.textSignature ? `\n\n${identity.textSignature}` : "",
  };
}

export function Composer({ seed, onClose }: ComposerProps) {
  const { accountId, mailboxes } = useMailShell();
  const [identity, setIdentity] = useState<Identity | null>(null);
  const [fields, setFields] = useState<DraftField>(() => deriveInitialFields(seed, null));
  const [busy, setBusy] = useState<"idle" | "saving" | "sending">("idle");
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [identityError, setIdentityError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;

    async function loadIdentity() {
      if (!accountId) {
        return;
      }

      try {
        const client = await getBrowserJmapClient();
        const response = await client.identityGet({ accountId });
        const first = response.list[0] ?? null;
        if (active) {
          if (!first) {
            setIdentityError(
              "Your mailbox has no sender address yet. Check that your Bastionary account has an email address and that the mail server's directory maps it.",
            );
          }
          setIdentity(first);
          setFields((current) => {
            if (current.body.length > 0 || !first?.textSignature) {
              return current;
            }
            return { ...current, body: `\n\n${first.textSignature}` };
          });
        }
      } catch (loadError: unknown) {
        if (active) {
          setIdentityError(
            loadError instanceof Error ? loadError.message : "Unable to load mail identity.",
          );
        }
      }
    }

    void loadIdentity();
    return () => {
      active = false;
    };
  }, [accountId]);

  const draftsMailboxId = useMemo(() => findRoleId(mailboxes, "drafts"), [mailboxes]);
  const sentMailboxId = useMemo(() => findRoleId(mailboxes, "sent"), [mailboxes]);

  // Phase 4 polish: undo-send buffer state.
  const [pendingSend, setPendingSend] = useState<null | {
    secondsLeft: number;
    cancel: () => void;
  }>(null);

  // Phase 4 polish: drafts auto-save (debounced 1s after last keystroke).
  const autosaveTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const lastSavedDigest = useRef<string>("");

  function update<K extends keyof DraftField>(key: K, value: DraftField[K]) {
    setFields((current) => ({ ...current, [key]: value }));
  }

  // Auto-save effect: 4s after the user stops typing, persist a draft if dirty.
  useEffect(() => {
    if (!accountId || !identity || !draftsMailboxId) return;
    const digest = `${fields.to}|${fields.cc}|${fields.bcc}|${fields.subject}|${fields.body}`;
    if (digest === lastSavedDigest.current) return;
    if (!fields.subject.trim() && !fields.body.trim() && !fields.to.trim()) return;
    if (autosaveTimer.current) clearTimeout(autosaveTimer.current);
    autosaveTimer.current = setTimeout(() => {
      void (async () => {
        try {
          await persistDraft();
          lastSavedDigest.current = digest;
          setInfo("Draft auto-saved.");
        } catch {
          // Silent: surface only via manual save.
        }
      })();
    }, 1000);
    return () => {
      if (autosaveTimer.current) clearTimeout(autosaveTimer.current);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fields, accountId, identity, draftsMailboxId]);

  async function persistDraft(): Promise<string | null> {
    if (!accountId) {
      throw new Error("No mail account is bound to the session.");
    }

    if (!identity) {
      throw new Error("Mail identity is not available yet.");
    }

    if (!draftsMailboxId) {
      throw new Error("Drafts mailbox is not available for this account.");
    }

    const client = await getBrowserJmapClient();
    const partId = "draft-text";
    const response = await client.emailSet({
      accountId,
      create: {
        composer: {
          mailboxIds: { [draftsMailboxId]: true },
          keywords: { $draft: true, $seen: true },
          from: [{ name: identity.name, email: identity.email }],
          to: parseAddressList(fields.to),
          cc: parseAddressList(fields.cc),
          bcc: parseAddressList(fields.bcc),
          subject: fields.subject,
          textBody: [bodyPartForCreate(partId, "text/plain")],
          bodyValues: {
            [partId]: { value: fields.body, isTruncated: false, isEncodingProblem: false },
          },
        },
      },
    });

    const created = response.created?.composer;
    if (!created) {
      const reason = response.notCreated?.composer?.description ?? response.notCreated?.composer?.detail ?? "Server rejected the draft creation.";
      throw new Error(reason);
    }

    return created.id;
  }

  async function handleSaveDraft() {
    if (busy !== "idle") {
      return;
    }
    setBusy("saving");
    setError(null);
    setInfo(null);
    try {
      await persistDraft();
      setInfo("Draft saved.");
    } catch (saveError: unknown) {
      setError(saveError instanceof Error ? saveError.message : "Unable to save draft.");
    } finally {
      setBusy("idle");
    }
  }

  async function performSend() {
    if (!identity || !accountId) return;
    const recipients = parseAddressList(fields.to);
    setBusy("sending");
    setError(null);
    setInfo(null);
    try {
      const draftId = await persistDraft();
      if (!draftId) {
        throw new Error("Draft creation did not return an id.");
      }
      const client = await getBrowserJmapClient();
      const submissionUpdate: Record<string, Record<string, unknown>> = {};
      const nextMailboxIds: Record<string, true> = {};
      if (sentMailboxId) {
        nextMailboxIds[sentMailboxId] = true;
      } else if (draftsMailboxId) {
        nextMailboxIds[draftsMailboxId] = true;
      }

      submissionUpdate[draftId] = {
        keywords: { $seen: true },
        mailboxIds: nextMailboxIds,
      };

      const submission = await client.emailSubmissionSet({
        accountId,
        create: {
          submission: {
            identityId: identity.id,
            emailId: draftId,
            envelope: {
              mailFrom: { email: identity.email },
              rcptTo: [
                ...recipients,
                ...parseAddressList(fields.cc),
                ...parseAddressList(fields.bcc),
              ].map((address) => ({
                email: address.email,
              })),
            },
          },
        },
        onSuccessUpdateEmail: submissionUpdate,
      });

      const created = submission.created?.submission;
      if (!created) {
        const reason =
          submission.notCreated?.submission?.description ??
          submission.notCreated?.submission?.detail ?? "Server rejected the submission.";
        throw new Error(reason);
      }

      setInfo("Message sent.");
      window.setTimeout(() => onClose(), 600);
    } catch (sendError: unknown) {
      setError(sendError instanceof Error ? sendError.message : "Unable to send message.");
    } finally {
      setBusy("idle");
    }
  }

  // Phase 4 polish: 5s undo-send buffer.
  function queueSend() {
    if (busy !== "idle" || pendingSend) return;
    if (!identity) {
      setError("Mail identity is not available yet.");
      return;
    }
    if (!accountId) {
      setError("No mail account is bound to the session.");
      return;
    }
    const recipients = parseAddressList(fields.to);
    if (recipients.length === 0) {
      setError("Enter at least one recipient in the To field.");
      return;
    }
    if (!fields.subject.trim()) {
      setError("Enter a subject before sending.");
      return;
    }
    setError(null);
    setInfo(null);

    let secondsLeft = 5;
    let cancelled = false;
    const tick = setInterval(() => {
      secondsLeft -= 1;
      if (cancelled) return;
      setPendingSend((current) => (current ? { ...current, secondsLeft } : current));
      if (secondsLeft <= 0) {
        clearInterval(tick);
        setPendingSend(null);
        if (!cancelled) void performSend();
      }
    }, 1000);

    const cancel = () => {
      cancelled = true;
      clearInterval(tick);
      setPendingSend(null);
      setInfo("Send cancelled.");
    };
    setPendingSend({ secondsLeft, cancel });
  }

  return (
    <div className="pointer-events-none fixed inset-0 z-30 flex items-end justify-end p-4 md:p-6">
      <div className="pointer-events-auto flex h-[min(640px,90vh)] w-full max-w-2xl flex-col rounded-[1.75rem] border border-[var(--bm-border)] bg-[rgba(8,17,31,0.96)] shadow-[var(--bm-shadow)] backdrop-blur">
        <header className="flex items-center justify-between border-b border-[var(--bm-border)] px-5 py-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[var(--bm-fg-muted)]">
              Compose
            </p>
            <h2 className="text-lg font-semibold text-[var(--bm-fg)]">
              {fields.subject || "New message"}
            </h2>
          </div>
          <button
            type="button"
            className="rounded-full border border-[var(--bm-border)] px-3 py-1 text-xs text-[var(--bm-fg-muted)] hover:border-[var(--bm-border-strong)] hover:text-[var(--bm-fg)]"
            onClick={onClose}
          >
            Close
          </button>
        </header>
        <div className="grid gap-3 px-5 py-4 text-sm">
          <label className="flex flex-col gap-1">
            <span className="text-xs uppercase tracking-[0.16em] text-[var(--bm-fg-muted)]">
              To
            </span>
            <input
              className="rounded-2xl border border-[var(--bm-border)] bg-[rgba(143,210,255,0.04)] px-3 py-2 text-[var(--bm-fg)] outline-none focus:border-[var(--bm-border-strong)]"
              value={fields.to}
              onChange={(event) => update("to", event.target.value)}
              placeholder="alice@example.com, bob@example.com"
            />
          </label>
          <label className="flex flex-col gap-1">
            <span className="text-xs uppercase tracking-[0.16em] text-[var(--bm-fg-muted)]">
              Cc
            </span>
            <input
              className="rounded-2xl border border-[var(--bm-border)] bg-[rgba(143,210,255,0.04)] px-3 py-2 text-[var(--bm-fg)] outline-none focus:border-[var(--bm-border-strong)]"
              value={fields.cc}
              onChange={(event) => update("cc", event.target.value)}
            />
          </label>
          <label className="flex flex-col gap-1">
            <span className="text-xs uppercase tracking-[0.16em] text-[var(--bm-fg-muted)]">
              Bcc
            </span>
            <input
              className="rounded-2xl border border-[var(--bm-border)] bg-[rgba(143,210,255,0.04)] px-3 py-2 text-[var(--bm-fg)] outline-none focus:border-[var(--bm-border-strong)]"
              value={fields.bcc}
              onChange={(event) => update("bcc", event.target.value)}
            />
          </label>
          <label className="flex flex-col gap-1">
            <span className="text-xs uppercase tracking-[0.16em] text-[var(--bm-fg-muted)]">
              Subject
            </span>
            <input
              className="rounded-2xl border border-[var(--bm-border)] bg-[rgba(143,210,255,0.04)] px-3 py-2 text-[var(--bm-fg)] outline-none focus:border-[var(--bm-border-strong)]"
              value={fields.subject}
              onChange={(event) => update("subject", event.target.value)}
            />
          </label>
        </div>
        <div className="min-h-0 flex-1 px-5 pb-4">
          <LexicalBody
            initialText={fields.body}
            onChange={(plainText) => update("body", plainText)}
          />
        </div>
        <footer className="flex flex-wrap items-center justify-between gap-3 border-t border-[var(--bm-border)] px-5 py-3">
          <div className="flex flex-col text-xs text-[var(--bm-fg-muted)]">
            {identity ? (
              <span>
                From {identity.name ? `${identity.name} <${identity.email}>` : identity.email}
              </span>
            ) : identityError ? (
              <span className="text-[var(--bm-danger)]">{identityError}</span>
            ) : (
              <span>Loading identity…</span>
            )}
            {info ? <span className="text-[var(--bm-accent)]">{info}</span> : null}
            {error ? <span className="text-[var(--bm-danger)]">{error}</span> : null}
          </div>
          <div className="flex gap-2">
            <button
              type="button"
              className="rounded-full border border-[var(--bm-border)] px-4 py-2 text-sm text-[var(--bm-fg-muted)] hover:border-[var(--bm-border-strong)] hover:text-[var(--bm-fg)] disabled:opacity-50"
              disabled={busy !== "idle"}
              onClick={() => void handleSaveDraft()}
            >
              {busy === "saving" ? "Saving…" : "Save draft"}
            </button>
            {pendingSend ? (
              <button
                type="button"
                className="rounded-full border border-[var(--bm-danger)] px-5 py-2 text-sm font-semibold text-[var(--bm-danger)] hover:brightness-110"
                onClick={pendingSend.cancel}
              >
                Undo send ({pendingSend.secondsLeft}s)
              </button>
            ) : (
              <button
                type="button"
                className="rounded-full bg-[linear-gradient(135deg,_var(--bm-brand),_var(--bm-accent))] px-5 py-2 text-sm font-semibold text-slate-950 hover:brightness-110 disabled:opacity-50"
                disabled={busy !== "idle" || !identity}
                onClick={() => queueSend()}
              >
                {busy === "sending" ? "Sending…" : "Send"}
              </button>
            )}
          </div>
        </footer>
      </div>
    </div>
  );
}

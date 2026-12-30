"use client";

import type { Email, Mailbox } from "@bastionary-mail/core";
import { createContext, startTransition, useContext, useMemo, useState } from "react";

export interface MailHydrationPayload {
  accountId?: string;
  mailboxes?: Mailbox[];
  selectedMailboxId?: string | null;
  messages?: Email[];
  nextPosition?: number | null;
  total?: number;
  currentEmail?: Email | null;
}

interface MailShellState {
  accountId: string | null;
  mailboxes: Mailbox[];
  selectedMailboxId: string | null;
  messages: Email[];
  nextPosition: number | null;
  total: number;
  currentEmail: Email | null;
}

interface MailShellContextValue extends MailShellState {
  hydrate: (payload: MailHydrationPayload) => void;
  appendMessages: (messages: Email[], nextPosition: number | null, total: number) => void;
  updateCurrentEmail: (email: Email | null) => void;
  removeMessage: (emailId: string) => void;
  /** Replace a message in the list and the read pane with a newer copy. */
  updateMessage: (email: Email) => void;
}

const MailShellContext = createContext<MailShellContextValue | null>(null);

export function MailShellProvider({ children }: { children: React.ReactNode }) {
  const [state, setState] = useState<MailShellState>({
    accountId: null,
    mailboxes: [],
    selectedMailboxId: null,
    messages: [],
    nextPosition: null,
    total: 0,
    currentEmail: null,
  });

  const value = useMemo<MailShellContextValue>(
    () => ({
      ...state,
      hydrate(payload) {
        startTransition(() => {
          setState((current) => ({
            accountId: payload.accountId ?? current.accountId,
            mailboxes: payload.mailboxes ?? current.mailboxes,
            selectedMailboxId:
              payload.selectedMailboxId === undefined
                ? current.selectedMailboxId
                : payload.selectedMailboxId,
            messages: payload.messages ?? current.messages,
            nextPosition:
              payload.nextPosition === undefined ? current.nextPosition : payload.nextPosition,
            total: payload.total ?? current.total,
            currentEmail:
              payload.currentEmail === undefined ? current.currentEmail : payload.currentEmail,
          }));
        });
      },
      appendMessages(messages, nextPosition, total) {
        startTransition(() => {
          setState((current) => {
            const seen = new Set(current.messages.map((message) => message.id));
            const merged = [...current.messages];
            for (const message of messages) {
              if (!seen.has(message.id)) {
                merged.push(message);
              }
            }

            return {
              ...current,
              messages: merged,
              nextPosition,
              total,
            };
          });
        });
      },
      updateCurrentEmail(email) {
        startTransition(() => {
          setState((current) => ({
            ...current,
            currentEmail: email,
          }));
        });
      },
      removeMessage(emailId) {
        startTransition(() => {
          setState((current) => ({
            ...current,
            messages: current.messages.filter((message) => message.id !== emailId),
            currentEmail: current.currentEmail?.id === emailId ? null : current.currentEmail,
            total: Math.max(0, current.total - 1),
          }));
        });
      },
      updateMessage(email) {
        startTransition(() => {
          setState((current) => ({
            ...current,
            messages: current.messages.map((message) =>
              message.id === email.id ? { ...message, ...email } : message,
            ),
            currentEmail:
              current.currentEmail?.id === email.id
                ? { ...current.currentEmail, ...email }
                : current.currentEmail,
          }));
        });
      },
    }),
    [state],
  );

  return <MailShellContext.Provider value={value}>{children}</MailShellContext.Provider>;
}

export function useMailShell(): MailShellContextValue {
  const context = useContext(MailShellContext);
  if (!context) {
    throw new Error("useMailShell must be used within MailShellProvider.");
  }
  return context;
}

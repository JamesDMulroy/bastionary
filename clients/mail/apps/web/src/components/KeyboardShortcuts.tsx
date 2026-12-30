"use client";

import { archiveEmail } from "@/lib/jmap/actions";
import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import { useComposer } from "./ComposerContext";
import { useMailShell } from "./MailShellContext";

/**
 * Phase 4 polish: industry-standard keyboard shortcuts.
 *
 * - J: next message in current mailbox
 * - K: previous message
 * - R: reply to current message
 * - A: archive current message and move to next
 *
 * Shortcuts are suppressed while the user is typing in an editable element
 * (input/textarea/contenteditable) so the composer keeps native behavior.
 */
export function KeyboardShortcuts() {
  const router = useRouter();
  const pathname = usePathname();
  const { accountId, messages, selectedMailboxId, currentEmail, mailboxes, removeMessage } =
    useMailShell();
  const composer = useComposer();

  useEffect(() => {
    function isEditableTarget(target: EventTarget | null): boolean {
      if (!(target instanceof HTMLElement)) return false;
      if (target.isContentEditable) return true;
      const tag = target.tagName;
      return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT";
    }

    function findCurrentIndex(): number {
      const segments = pathname.split("/").filter(Boolean);
      const messageId = segments[2] ?? null;
      if (!messageId) return -1;
      return messages.findIndex((message) => message.id === messageId);
    }

    function navigateTo(index: number) {
      const target = messages[index];
      if (!target || !selectedMailboxId) return;
      router.push(`/inbox/${selectedMailboxId}/${target.id}`);
    }

    function handleKeyDown(event: KeyboardEvent) {
      if (event.metaKey || event.ctrlKey || event.altKey) return;
      if (isEditableTarget(event.target)) return;

      const key = event.key.toLowerCase();

      if (key === "j") {
        event.preventDefault();
        const idx = findCurrentIndex();
        const nextIdx = idx < 0 ? 0 : Math.min(messages.length - 1, idx + 1);
        navigateTo(nextIdx);
        return;
      }

      if (key === "k") {
        event.preventDefault();
        const idx = findCurrentIndex();
        const prevIdx = idx <= 0 ? 0 : idx - 1;
        navigateTo(prevIdx);
        return;
      }

      if (key === "r") {
        if (!currentEmail) return;
        event.preventDefault();
        composer.open("reply", currentEmail);
        return;
      }

      if (key === "a") {
        if (!currentEmail || !accountId) return;
        event.preventDefault();
        const currentId = currentEmail.id;
        const idx = messages.findIndex((message) => message.id === currentId);
        const nextEmail = idx >= 0 ? (messages[idx + 1] ?? messages[idx - 1] ?? null) : null;
        void (async () => {
          try {
            await archiveEmail(accountId, currentEmail, mailboxes);
            removeMessage(currentId);
            if (nextEmail && selectedMailboxId) {
              router.replace(`/inbox/${selectedMailboxId}/${nextEmail.id}`);
            } else if (selectedMailboxId) {
              router.replace(`/inbox/${selectedMailboxId}`);
            } else {
              router.replace("/inbox");
            }
          } catch {
            // Silent: archive failures stay on the current message.
          }
        })();
      }
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => {
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [
    accountId,
    composer,
    currentEmail,
    mailboxes,
    messages,
    pathname,
    removeMessage,
    router,
    selectedMailboxId,
  ]);

  return null;
}

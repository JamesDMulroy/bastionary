// apps/web/src/lib/mail/keymap.ts
//
// Conventional keyboard shortcut map. Keys, action labels, and category
// groupings follow the de-facto webmail shortcut conventions so users
// migrating from other mail clients need zero retraining.
//
// Created 2026-05-02 to back the [BUILT] claim in FEATURES.md (was [PLANNED]).

export type ShortcutCategory =
  | "nav" // jump-to-folder
  | "triage" // archive/star/spam/snooze
  | "compose" // compose/reply/send
  | "goto" // "g" prefix combos
  | "selection" // mark, select-all, etc.
  | "thread" // open/expand/collapse
  | "search" // /
  | "help"; // ?

export interface Shortcut {
  /** The key spec, normalized form. Spaces separate sequences ("g i" = press g then i). Use + for chord ("Ctrl+Enter"). */
  keys: string;
  /** Stable action id consumed by the dispatcher. */
  action: string;
  /** Human-readable label for the help dialog. */
  label: string;
  category: ShortcutCategory;
  /** Whether this shortcut is allowed inside contenteditable / input fields. Default false. */
  allowInInputs?: boolean;
}

/** Conventional default keymap. */
export const DEFAULT_KEYMAP: Shortcut[] = [
  // — Selection —
  { keys: "x", action: "select.toggle", label: "Select conversation", category: "selection" },
  { keys: "*a", action: "select.all", label: "Select all conversations", category: "selection" },
  { keys: "*n", action: "select.none", label: "Deselect all", category: "selection" },
  { keys: "*s", action: "select.starred", label: "Select starred", category: "selection" },
  { keys: "*u", action: "select.unread", label: "Select unread", category: "selection" },
  { keys: "*r", action: "select.read", label: "Select read", category: "selection" },
  { keys: "*t", action: "select.unstarred", label: "Select unstarred", category: "selection" },

  // — Triage —
  { keys: "e", action: "thread.archive", label: "Archive", category: "triage" },
  { keys: "#", action: "thread.delete", label: "Delete", category: "triage" },
  { keys: "!", action: "thread.spam", label: "Mark as spam", category: "triage" },
  { keys: "+", action: "thread.important", label: "Mark as important", category: "triage" },
  { keys: "-", action: "thread.notImportant", label: "Mark as not important", category: "triage" },
  { keys: "I", action: "thread.markRead", label: "Mark as read (Shift+I)", category: "triage" },
  { keys: "U", action: "thread.markUnread", label: "Mark as unread (Shift+U)", category: "triage" },
  { keys: "s", action: "thread.star", label: "Star / unstar", category: "triage" },
  { keys: "b", action: "thread.snooze", label: "Snooze", category: "triage" },
  { keys: "M", action: "thread.mute", label: "Mute thread (Shift+M)", category: "triage" },

  // — Compose —
  { keys: "c", action: "compose.new", label: "Compose", category: "compose" },
  { keys: "d", action: "compose.newTab", label: "Compose in a new tab", category: "compose" },
  { keys: "r", action: "compose.reply", label: "Reply", category: "compose" },
  { keys: "a", action: "compose.replyAll", label: "Reply all", category: "compose" },
  { keys: "f", action: "compose.forward", label: "Forward", category: "compose" },
  {
    keys: "Ctrl+Enter",
    action: "compose.send",
    label: "Send",
    category: "compose",
    allowInInputs: true,
  },

  // — Navigation between threads / messages —
  { keys: "j", action: "nav.next", label: "Next conversation", category: "nav" },
  { keys: "k", action: "nav.prev", label: "Previous conversation", category: "nav" },
  { keys: "n", action: "nav.nextMessage", label: "Next message in thread", category: "nav" },
  { keys: "p", action: "nav.prevMessage", label: "Previous message in thread", category: "nav" },
  { keys: "o", action: "thread.open", label: "Open conversation", category: "thread" },
  { keys: "Enter", action: "thread.open", label: "Open conversation (Enter)", category: "thread" },
  { keys: "u", action: "nav.toThreadList", label: "Back to thread list", category: "nav" },

  // — Go-to ("g" prefix combos) —
  { keys: "g i", action: "goto.inbox", label: "Go to Inbox", category: "goto" },
  { keys: "g s", action: "goto.starred", label: "Go to Starred", category: "goto" },
  { keys: "g b", action: "goto.snoozed", label: "Go to Snoozed", category: "goto" },
  { keys: "g t", action: "goto.sent", label: "Go to Sent", category: "goto" },
  { keys: "g d", action: "goto.drafts", label: "Go to Drafts", category: "goto" },
  { keys: "g a", action: "goto.allMail", label: "Go to All Mail", category: "goto" },
  { keys: "g k", action: "goto.tasks", label: "Go to Tasks", category: "goto" },
  { keys: "g l", action: "goto.label", label: "Go to label (open picker)", category: "goto" },
  { keys: "g f", action: "goto.spam", label: "Go to Spam", category: "goto" },

  // — Misc —
  { keys: "/", action: "search.focus", label: "Search mail", category: "search" },
  { keys: "?", action: "help.open", label: "Show keyboard shortcuts help", category: "help" },
];

export type ActionHandler = (action: string, ev: KeyboardEvent) => void;

/** Normalize a KeyboardEvent into the keys-string form used in DEFAULT_KEYMAP. */
export function eventToKeys(ev: KeyboardEvent): string {
  const parts: string[] = [];
  if (ev.ctrlKey || ev.metaKey) parts.push("Ctrl");
  if (ev.altKey) parts.push("Alt");
  if (ev.shiftKey && ev.key.length > 1) parts.push("Shift"); // for Enter, Tab, etc.
  let key = ev.key;
  // For single chars + Shift, key is already uppercase ("U" not Shift+u) — preserve.
  if (key === " ") key = "Space";
  parts.push(key);
  return parts.join("+");
}

/** Whether the focused element is a text input where shortcuts should NOT fire (unless allowInInputs). */
export function isInputFocused(): boolean {
  if (typeof document === "undefined") return false;
  const el = document.activeElement as HTMLElement | null;
  if (!el) return false;
  const tag = el.tagName;
  if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return true;
  if (el.isContentEditable) return true;
  return false;
}

/** Attach a global keymap dispatcher. Returns a teardown fn. Handles single keys, chords (Ctrl+Enter), and 2-key sequences ("g i"). */
export function attachKeymap(
  keymap: Shortcut[],
  handler: ActionHandler,
  options: { sequenceTimeoutMs?: number } = {},
): () => void {
  if (typeof window === "undefined") return () => {};
  const seqTimeout = options.sequenceTimeoutMs ?? 1500;
  let pendingPrefix: string | null = null;
  let prefixTimer: ReturnType<typeof setTimeout> | null = null;

  // Index for fast lookup.
  const byExact = new Map<string, Shortcut>();
  const byPrefix = new Map<string, Map<string, Shortcut>>();
  const bySelectStar = new Map<string, Shortcut>(); // "* a" select patterns
  for (const s of keymap) {
    if (s.keys.startsWith("*") && s.keys.length === 2) {
      bySelectStar.set(s.keys[1]!, s);
      continue;
    }
    if (s.keys.includes(" ")) {
      const [a, b] = s.keys.split(" ");
      if (!byPrefix.has(a!)) byPrefix.set(a!, new Map());
      byPrefix.get(a!)!.set(b!, s);
    } else {
      byExact.set(s.keys, s);
    }
  }

  function clearPrefix() {
    pendingPrefix = null;
    if (prefixTimer) {
      clearTimeout(prefixTimer);
      prefixTimer = null;
    }
  }

  function onKeyDown(ev: KeyboardEvent) {
    const inInput = isInputFocused();
    const k = eventToKeys(ev);

    // Resolve a 2-key sequence first.
    if (pendingPrefix) {
      const map = byPrefix.get(pendingPrefix);
      const sc = map?.get(ev.key);
      clearPrefix();
      if (sc && (!inInput || sc.allowInInputs)) {
        ev.preventDefault();
        handler(sc.action, ev);
        return;
      }
    }

    // Single-char chord match (or Ctrl+ chord).
    const exact = byExact.get(k) ?? byExact.get(ev.key);
    if (exact && (!inInput || exact.allowInInputs)) {
      ev.preventDefault();
      handler(exact.action, ev);
      return;
    }

    // "*" prefix patterns: asterisk + letter as a 2-keypress
    // captured here as Shift+8 followed by letter. Detect the literal "*".
    if (ev.key === "*") {
      pendingPrefix = "*-select";
      prefixTimer = setTimeout(clearPrefix, seqTimeout);
      // Next keydown will resolve via bySelectStar
      const next = (next_ev: KeyboardEvent) => {
        window.removeEventListener("keydown", next, true);
        clearPrefix();
        const sc = bySelectStar.get(next_ev.key);
        if (sc && (!inInput || sc.allowInInputs)) {
          next_ev.preventDefault();
          handler(sc.action, next_ev);
        }
      };
      window.addEventListener("keydown", next, true);
      return;
    }

    // 2-key sequence prefix candidate (e.g. "g").
    if (byPrefix.has(ev.key) && !inInput) {
      pendingPrefix = ev.key;
      prefixTimer = setTimeout(clearPrefix, seqTimeout);
    }
  }

  window.addEventListener("keydown", onKeyDown);
  return () => {
    window.removeEventListener("keydown", onKeyDown);
    clearPrefix();
  };
}

/** Group keymap by category for the help dialog. */
export function groupByCategory(
  keymap: Shortcut[] = DEFAULT_KEYMAP,
): Record<ShortcutCategory, Shortcut[]> {
  const out: Record<ShortcutCategory, Shortcut[]> = {
    nav: [],
    triage: [],
    compose: [],
    goto: [],
    selection: [],
    thread: [],
    search: [],
    help: [],
  };
  for (const s of keymap) out[s.category].push(s);
  return out;
}

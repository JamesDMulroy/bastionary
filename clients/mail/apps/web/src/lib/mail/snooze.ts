// Snooze choices shown in the read pane and the bulk bar, and the reader for
// the wake time stored on a snoozed message ($snooze-until-<iso, : and . as ->).

export interface SnoozeChoice {
  id: "later" | "tomorrow" | "weekend" | "nextweek";
  label: string;
  at: Date;
}

const MORNING_HOUR = 8;

function atHour(base: Date, dayOffset: number, hour: number): Date {
  const d = new Date(base);
  d.setDate(d.getDate() + dayOffset);
  d.setHours(hour, 0, 0, 0);
  return d;
}

/** Gmail-style presets, in local time. "Later today" only before 6 pm. */
export function snoozeChoices(now: Date): SnoozeChoice[] {
  const choices: SnoozeChoice[] = [];
  if (now.getHours() < 18) {
    const later = new Date(now);
    later.setHours(now.getHours() + 3, 0, 0, 0);
    choices.push({ id: "later", label: "Later today", at: later });
  }
  choices.push({ id: "tomorrow", label: "Tomorrow", at: atHour(now, 1, MORNING_HOUR) });
  const day = now.getDay(); // 0 Sunday … 6 Saturday
  if (day >= 1 && day <= 4) {
    choices.push({ id: "weekend", label: "This weekend", at: atHour(now, 6 - day, MORNING_HOUR) });
  }
  const toMonday = ((8 - day) % 7) || 7;
  choices.push({ id: "nextweek", label: "Next week", at: atHour(now, toMonday, MORNING_HOUR) });
  return choices;
}

const UNTIL_RE = /^\$snooze-until-(\d{4}-\d{2}-\d{2})t(\d{2})-(\d{2})-(\d{2})(?:-(\d{1,3}))?z$/i;

/** The earliest wake time stored on a message, or null when none is readable. */
export function snoozedUntil(keywords: Record<string, boolean> | undefined): Date | null {
  let best: number | null = null;
  for (const [key, on] of Object.entries(keywords ?? {})) {
    if (!on) continue;
    const m = UNTIL_RE.exec(key);
    if (!m) continue;
    const ms = Date.parse(`${m[1]}T${m[2]}:${m[3]}:${m[4]}.${(m[5] ?? "0").padEnd(3, "0")}Z`);
    if (!Number.isNaN(ms) && (best === null || ms < best)) best = ms;
  }
  return best === null ? null : new Date(best);
}

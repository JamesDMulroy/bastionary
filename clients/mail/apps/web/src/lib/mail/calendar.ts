// apps/web/src/lib/mail/calendar.ts
//
// Calendar: JMAP Calendars (Calendar/get, CalendarEvent/query/get/set). Events
// are JSCalendar objects (RFC 8984). Saving with guests passes
// sendSchedulingMessages, so the mail server emails standard iMIP invitations,
// updates and cancellations that Gmail, Outlook and Apple Calendar show; an
// RSVP here mails the organizer a REPLY the same way.

import type { JMAPInvocation, JMAPResponse } from "@bastionary-mail/core";

export const JMAP_CALENDARS_CAPABILITY = "urn:ietf:params:jmap:calendars";

export type ParticipationStatus = "needs-action" | "accepted" | "declined" | "tentative";

export interface Participant {
  "@type"?: "Participant";
  name?: string;
  email?: string;
  sendTo?: { imip?: string };
  roles?: Record<string, boolean>;
  participationStatus?: ParticipationStatus;
}

export interface RecurrenceRule {
  "@type"?: "RecurrenceRule";
  frequency: "yearly" | "monthly" | "weekly" | "daily" | "hourly" | "minutely" | "secondly";
  interval?: number;
  count?: number;
  until?: string;
  byDay?: { "@type"?: "NDay"; day: string; nthOfPeriod?: number }[];
  byMonthDay?: number[];
}

export interface CalendarInfo {
  id: string;
  name: string;
  color?: string;
  isDefault: boolean;
}

export interface CalendarEvent {
  id: string;
  calendarId: string;
  uid?: string;
  title: string;
  description?: string;
  location?: string;
  /** Wall-clock `YYYY-MM-DDTHH:MM:SS` in timeZone, or a UTC time ending in Z. */
  start: string;
  timeZone?: string | null;
  duration?: string;
  isAllDay?: boolean;
  status?: string;
  sequence?: number;
  participants?: Record<string, Participant> | null;
  recurrenceRules?: RecurrenceRule[] | null;
  recurrenceOverrides?: Record<
    string,
    { excluded?: boolean; start?: string; title?: string }
  > | null;
}

export interface Occurrence {
  event: CalendarEvent;
  start: Date;
  end: Date;
}

/** What the event form edits. Guests are email addresses. */
export interface EventDraft {
  calendarId: string;
  title: string;
  description: string;
  location: string;
  /** `YYYY-MM-DDTHH:MM` (datetime-local) or `YYYY-MM-DD` when all day. */
  start: string;
  end: string;
  isAllDay: boolean;
  guests: string[];
  repeat: "none" | "daily" | "weekly" | "monthly" | "yearly";
}

export interface CalendarInvoker {
  invoke(methodCalls: JMAPInvocation[]): Promise<JMAPResponse>;
}

export class CalendarError extends Error {
  readonly type: string;
  constructor(type: string, description?: string) {
    super(description ? `${type}: ${description}` : type);
    this.name = "CalendarError";
    this.type = type;
  }
}

function responseFor(res: JMAPResponse, callId: string): Record<string, unknown> {
  const hit = res.methodResponses.find((r) => r[2] === callId);
  if (!hit) throw new CalendarError("serverFail", "no response from the mail server");
  const [name, args] = hit;
  if (name === "error") {
    throw new CalendarError(
      String(args.type ?? "serverFail"),
      args.description as string | undefined,
    );
  }
  return args;
}

const listOf = <T>(args: Record<string, unknown>): T[] =>
  Array.isArray(args.list) ? (args.list as T[]) : [];

const EMAIL = /^[^\s@<>(),;:"[\]]+@[^\s@<>(),;:"[\]]+\.[^\s@<>(),;:"[\]]+$/;

/** The address a participant is reached at, lowercased, or null. */
export function addressOf(p: Participant | undefined): string | null {
  const raw = p?.email ?? p?.sendTo?.imip?.replace(/^mailto:/i, "");
  const a = raw?.trim().toLowerCase();
  return a && EMAIL.test(a) ? a : null;
}

/** Splits "a@x.com, b@y.com; c@z.com" into valid addresses and rejects. */
export function parseGuests(text: string): { valid: string[]; invalid: string[] } {
  const valid: string[] = [];
  const invalid: string[] = [];
  for (const part of text.split(/[\s,;]+/)) {
    const a = part.replace(/^<|>$/g, "").trim().toLowerCase();
    if (!a) continue;
    if (!EMAIL.test(a)) invalid.push(part);
    else if (!valid.includes(a)) valid.push(a);
  }
  return { valid, invalid };
}

export interface CalendarData {
  calendars: CalendarInfo[];
  events: CalendarEvent[];
  /** The account's own addresses: its sending identities. */
  me: string[];
}

/**
 * Loads calendars, identities and every event that starts before `before`.
 * There is no lower bound: a repeating event that began years ago still has
 * occurrences in view, so the caller expands and filters by date.
 */
export async function loadCalendar(client: CalendarInvoker, before: Date): Promise<CalendarData> {
  const res = await client.invoke([
    ["Calendar/get", { ids: null }, "c0"],
    ["CalendarEvent/query", { filter: { before: before.toISOString() } }, "q0"],
    [
      "CalendarEvent/get",
      { "#ids": { resultOf: "q0", name: "CalendarEvent/query", path: "/ids" } },
      "e0",
    ],
    ["Identity/get", { ids: null }, "i0"],
  ]);
  const calendars = listOf<Record<string, unknown>>(responseFor(res, "c0")).map((c) => ({
    id: String(c.id),
    name: String(c.name ?? "Calendar"),
    color: typeof c.color === "string" ? c.color : undefined,
    isDefault: c.isDefault === true,
  }));
  const events = listOf<CalendarEvent>(responseFor(res, "e0"));
  let me: string[] = [];
  try {
    me = listOf<{ email?: string }>(responseFor(res, "i0"))
      .map((i) => i.email?.trim().toLowerCase() ?? "")
      .filter(Boolean);
  } catch {
    me = [];
  }
  return { calendars, events, me };
}

// ---- time ---------------------------------------------------------------

const pad = (n: number) => String(n).padStart(2, "0");

/** ISO 8601 duration (PnW, PnDTnHnMnS) to milliseconds. */
export function durationMs(d: string | undefined): number {
  const m = /^P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?$/.exec(d ?? "");
  if (!m) return 0;
  const [, w, day, h, min, s] = m.map((x) => Number(x ?? 0));
  return (
    ((((w ?? 0) * 7 + (day ?? 0)) * 24 + (h ?? 0)) * 60 + (min ?? 0)) * 60_000 + (s ?? 0) * 1000
  );
}

/** Milliseconds to an ISO 8601 duration, whole minutes. */
export function toDuration(ms: number): string {
  const total = Math.max(0, Math.round(ms / 60_000));
  const days = Math.floor(total / 1440);
  const h = Math.floor((total % 1440) / 60);
  const min = total % 60;
  if (!h && !min) return days ? `P${days}D` : "PT0S";
  return `P${days ? `${days}D` : ""}T${h ? `${h}H` : ""}${min ? `${min}M` : ""}`;
}

type Wall = [number, number, number, number, number, number]; // y, m(1-12), d, h, mi, s

function wallOf(s: string): Wall | null {
  const m = /^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2})(?::(\d{2}))?)?/.exec(s);
  if (!m) return null;
  return [+m[1]!, +m[2]!, +m[3]!, +(m[4] ?? 0), +(m[5] ?? 0), +(m[6] ?? 0)];
}

const wallUtc = (w: Wall) => Date.UTC(w[0], w[1] - 1, w[2], w[3], w[4], w[5]);

function zoneOffset(ms: number, timeZone: string): number {
  try {
    const parts = new Intl.DateTimeFormat("en-US", {
      timeZone,
      hourCycle: "h23",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    }).formatToParts(new Date(ms));
    const get = (t: string) => Number(parts.find((p) => p.type === t)?.value ?? 0);
    return (
      Date.UTC(
        get("year"),
        get("month") - 1,
        get("day"),
        get("hour"),
        get("minute"),
        get("second"),
      ) - ms
    );
  } catch {
    return -new Date(ms).getTimezoneOffset() * 60_000;
  }
}

/** The instant a wall-clock time names in a time zone (browser zone when none). */
export function toInstant(start: string, timeZone?: string | null): Date {
  if (/(Z|[+-]\d{2}:\d{2})$/.test(start)) return new Date(start);
  const w = wallOf(start);
  if (!w) return new Date(Number.NaN);
  if (!timeZone) return new Date(w[0], w[1] - 1, w[2], w[3], w[4], w[5]);
  const guess = wallUtc(w);
  const first = guess - zoneOffset(guess, timeZone);
  return new Date(guess - zoneOffset(first, timeZone));
}

/** A Date as the browser's local `YYYY-MM-DDTHH:MM` (datetime-local value). */
export function localInput(d: Date): string {
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export const localDay = (d: Date) => localInput(d).slice(0, 10);

export function browserTimeZone(): string {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
  } catch {
    return "UTC";
  }
}

// ---- recurrence -----------------------------------------------------------

const DAYS = ["su", "mo", "tu", "we", "th", "fr", "sa"];
const MAX_STEPS = 5000;

function wallKey(ms: number): string {
  const d = new Date(ms);
  return `${d.getUTCFullYear()}-${pad(d.getUTCMonth() + 1)}-${pad(d.getUTCDate())}T${pad(d.getUTCHours())}:${pad(
    d.getUTCMinutes(),
  )}:${pad(d.getUTCSeconds())}`;
}

/** Candidate wall times (as UTC-field ms) for one period of a rule. */
function periodCandidates(rule: RecurrenceRule, base: number, step: number): number[] {
  const b = new Date(base);
  const [y, mo, d] = [b.getUTCFullYear(), b.getUTCMonth(), b.getUTCDate()];
  const time = base - Date.UTC(y, mo, d);
  const n = step * (rule.interval ?? 1);
  switch (rule.frequency) {
    case "daily":
      return [base + n * 86_400_000];
    case "weekly": {
      const weekStart = Date.UTC(y, mo, d - b.getUTCDay()) + n * 7 * 86_400_000;
      const days = rule.byDay?.length
        ? rule.byDay.map((x) => DAYS.indexOf(x.day)).filter((i) => i >= 0)
        : [b.getUTCDay()];
      return [...new Set(days)].sort().map((i) => weekStart + i * 86_400_000 + time);
    }
    case "monthly": {
      const days = rule.byMonthDay?.length ? rule.byMonthDay : [d];
      const out: number[] = [];
      for (const day of days) {
        const first = Date.UTC(y, mo + n, 1);
        const len = new Date(Date.UTC(y, mo + n + 1, 0)).getUTCDate();
        const dd = day < 0 ? len + day + 1 : day;
        if (dd >= 1 && dd <= len) out.push(first + (dd - 1) * 86_400_000 + time);
      }
      return out.sort((a, c) => a - c);
    }
    case "yearly": {
      const t = Date.UTC(y + n, mo, d) + time;
      return new Date(t).getUTCDate() === d ? [t] : []; // Feb 29 only in leap years
    }
    default:
      return step === 0 ? [base] : [];
  }
}

/** Every occurrence of an event that overlaps [from, to). */
export function expandOccurrences(event: CalendarEvent, from: Date, to: Date): Occurrence[] {
  const w = wallOf(event.start);
  if (!w) return [];
  const zone = event.isAllDay ? null : event.timeZone;
  const len = durationMs(event.duration) || (event.isAllDay ? 86_400_000 : 0);
  const out: Occurrence[] = [];
  const push = (wallMs: number, key: string) => {
    const o = event.recurrenceOverrides?.[key];
    if (o?.excluded) return;
    const start = o?.start ? toInstant(o.start, zone) : toInstant(wallKey(wallMs), zone);
    const end = new Date(start.getTime() + len);
    const hit = len ? end > from && start < to : start >= from && start < to;
    if (hit) out.push({ event: o?.title ? { ...event, title: o.title } : event, start, end });
  };
  const base = wallUtc(w);
  const rule = event.recurrenceRules?.[0];
  if (!rule) {
    push(base, wallKey(base));
    return out;
  }
  const until = rule.until ? wallUtc(wallOf(rule.until) ?? w) : Number.POSITIVE_INFINITY;
  const toWall = to.getTime() + 14 * 86_400_000; // zone slack
  let seen = 0;
  for (let step = 0; step < MAX_STEPS; step++) {
    const cands = periodCandidates(rule, base, step);
    if (!cands.length && rule.frequency !== "yearly" && rule.frequency !== "monthly") break;
    let past = false;
    for (const c of cands) {
      if (c < base) continue;
      if (c > until || c > toWall) {
        past = true;
        break;
      }
      seen++;
      if (rule.count && seen > rule.count) return out;
      push(c, wallKey(c));
    }
    if (past) break;
  }
  return out;
}

// ---- saving -------------------------------------------------------------

/**
 * Participants for a draft: me as organizer (p0) and each guest as attendee.
 * A guest already on the event keeps their reply.
 */
export function buildParticipants(
  organizer: { email: string; name?: string },
  guests: string[],
  previous?: Record<string, Participant> | null,
): Record<string, Participant> | null {
  if (!guests.length) return null;
  const old = new Map<string, Participant>();
  for (const p of Object.values(previous ?? {})) {
    const a = addressOf(p);
    if (a) old.set(a, p);
  }
  const me = organizer.email.trim().toLowerCase();
  const out: Record<string, Participant> = {
    p0: {
      "@type": "Participant",
      email: me,
      sendTo: { imip: `mailto:${me}` },
      ...(organizer.name ? { name: organizer.name } : {}),
      roles: { owner: true, attendee: true },
      participationStatus: "accepted",
    },
  };
  guests
    .filter((g) => g !== me)
    .forEach((g, i) => {
      const prior = old.get(g);
      out[`p${i + 1}`] = {
        "@type": "Participant",
        email: g,
        sendTo: { imip: `mailto:${g}` },
        ...(prior?.name ? { name: prior.name } : {}),
        roles: { attendee: true },
        participationStatus: prior?.participationStatus ?? "needs-action",
      };
    });
  return out;
}

/** Checks a draft; returns a message for the person, or null when it can be saved. */
export function validateDraft(d: EventDraft): string | null {
  if (!d.title.trim()) return "Give the event a title.";
  if (!d.calendarId) return "Pick a calendar.";
  const s = Date.parse(d.isAllDay ? `${d.start}T00:00` : d.start);
  const e = Date.parse(d.isAllDay ? `${d.end}T00:00` : d.end);
  if (Number.isNaN(s)) return "Enter a start time.";
  if (Number.isNaN(e) || e < s) return "The end must be after the start.";
  return null;
}

/** The JSCalendar fields a draft sets. */
export function eventFields(
  d: EventDraft,
  organizer: { email: string; name?: string },
  previous?: CalendarEvent,
  timeZone = browserTimeZone(),
): Omit<CalendarEvent, "id"> {
  const start = d.isAllDay ? `${d.start}T00:00:00` : `${d.start.slice(0, 16)}:00`;
  const s = toInstant(start, d.isAllDay ? null : timeZone).getTime();
  const endWall = d.isAllDay ? `${d.end}T00:00:00` : `${d.end.slice(0, 16)}:00`;
  // All-day end is inclusive in the form, exclusive in JSCalendar.
  const e =
    toInstant(endWall, d.isAllDay ? null : timeZone).getTime() + (d.isAllDay ? 86_400_000 : 0);
  const keepRule =
    previous?.recurrenceRules?.[0] && previous.recurrenceRules[0].frequency === d.repeat
      ? previous.recurrenceRules
      : null;
  return {
    calendarId: d.calendarId,
    title: d.title.trim(),
    description: d.description,
    location: d.location.trim(),
    start,
    timeZone: d.isAllDay ? null : timeZone,
    isAllDay: d.isAllDay,
    duration: toDuration(e - s),
    participants: buildParticipants(organizer, d.guests, previous?.participants),
    recurrenceRules:
      d.repeat === "none"
        ? null
        : (keepRule ?? [{ "@type": "RecurrenceRule", frequency: d.repeat }]),
  };
}

function setResult(
  args: Record<string, unknown>,
  key: string,
  bucket: "notCreated" | "notUpdated" | "notDestroyed",
) {
  const failed = (
    args[bucket] as Record<string, { type?: string; description?: string }> | null | undefined
  )?.[key];
  if (failed) throw new CalendarError(failed.type ?? "serverFail", failed.description);
}

/** Called when the change was saved but the guests' email was not sent. */
export type NotSentHandler = (message: string) => void;

/** The plain warning for a saved change whose scheduling email did not go out, or null. */
export function notScheduledMessage(args: Record<string, unknown>, key: string): string | null {
  const miss = (
    args.notScheduled as Record<string, { type?: string; description?: string }> | null | undefined
  )?.[key];
  if (!miss) return null;
  const why =
    miss.type === "rateLimit"
      ? "Too many invitations were sent recently; try again later."
      : (miss.description ?? "The mail server could not send it.");
  return `Saved, but the guests were not emailed. ${why}`;
}

function reportNotSent(args: Record<string, unknown>, key: string, onNotSent?: NotSentHandler) {
  const message = notScheduledMessage(args, key);
  if (message && onNotSent) onNotSent(message);
}

/** Creates or updates an event; guests get an invitation or update by email. */
export async function saveEvent(
  client: CalendarInvoker,
  fields: Omit<CalendarEvent, "id">,
  id?: string,
  onNotSent?: NotSentHandler,
): Promise<string> {
  const set = id ? { update: { [id]: fields } } : { create: { new: fields } };
  const res = await client.invoke([
    ["CalendarEvent/set", { ...set, sendSchedulingMessages: true }, "s0"],
  ]);
  const args = responseFor(res, "s0");
  if (id) {
    setResult(args, id, "notUpdated");
    reportNotSent(args, id, onNotSent);
    return id;
  }
  setResult(args, "new", "notCreated");
  const created = (args.created as Record<string, { id?: string }> | null)?.new?.id;
  if (!created) throw new CalendarError("serverFail", "the event was not created");
  reportNotSent(args, created, onNotSent);
  return created;
}

/** Deletes an event; if I organized it, guests get a cancellation. */
export async function deleteEvent(
  client: CalendarInvoker,
  id: string,
  onNotSent?: NotSentHandler,
): Promise<void> {
  const res = await client.invoke([
    ["CalendarEvent/set", { destroy: [id], sendSchedulingMessages: true }, "d0"],
  ]);
  const args = responseFor(res, "d0");
  setResult(args, id, "notDestroyed");
  reportNotSent(args, id, onNotSent);
}

/** The participant key that is me on this event, or null. */
export function myParticipant(event: CalendarEvent, me: string[]): string | null {
  for (const [key, p] of Object.entries(event.participants ?? {})) {
    const a = addressOf(p);
    if (a && me.includes(a)) return key;
  }
  return null;
}

export function isOrganizer(event: CalendarEvent, me: string[]): boolean {
  if (!event.participants || !Object.keys(event.participants).length) return true;
  const key = myParticipant(event, me);
  return !!key && event.participants[key]?.roles?.owner === true;
}

/** Answers an invitation; the organizer gets a standard REPLY by email. */
export async function respond(
  client: CalendarInvoker,
  event: CalendarEvent,
  me: string[],
  status: Exclude<ParticipationStatus, "needs-action">,
  onNotSent?: NotSentHandler,
): Promise<void> {
  const key = myParticipant(event, me);
  if (!key || !event.participants)
    throw new CalendarError("forbidden", "you are not a guest on this event");
  const participants = {
    ...event.participants,
    [key]: { ...event.participants[key], participationStatus: status },
  };
  await saveEvent(client, { ...stripId(event), participants }, event.id, onNotSent);
}

function stripId(e: CalendarEvent): Omit<CalendarEvent, "id"> {
  const { id: _id, ...rest } = e;
  return rest;
}

/** The draft the form shows for an existing event, or a new one at `at`. */
export function draftOf(event: CalendarEvent | null, calendarId: string, at: Date): EventDraft {
  if (!event) {
    const s = new Date(at);
    const e = new Date(s.getTime() + 3_600_000);
    return {
      calendarId,
      title: "",
      description: "",
      location: "",
      start: localInput(s),
      end: localInput(e),
      isAllDay: false,
      guests: [],
      repeat: "none",
    };
  }
  const s = toInstant(event.start, event.isAllDay ? null : event.timeZone);
  const len = durationMs(event.duration) || (event.isAllDay ? 86_400_000 : 3_600_000);
  const e = new Date(s.getTime() + len - (event.isAllDay ? 86_400_000 : 0));
  const owner = Object.values(event.participants ?? {}).find((p) => p.roles?.owner);
  const guests = Object.values(event.participants ?? {})
    .filter((p) => p !== owner)
    .map(addressOf)
    .filter((a): a is string => !!a);
  const freq = event.recurrenceRules?.[0]?.frequency;
  return {
    calendarId: event.calendarId,
    title: event.title,
    description: event.description ?? "",
    location: event.location ?? "",
    start: event.isAllDay ? localDay(s) : localInput(s),
    end: event.isAllDay ? localDay(e) : localInput(e),
    isAllDay: !!event.isAllDay,
    guests,
    repeat:
      freq === "daily" || freq === "weekly" || freq === "monthly" || freq === "yearly"
        ? freq
        : "none",
  };
}

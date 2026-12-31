"use client";

import { getBrowserJmapClient } from "@/lib/jmap/client";
import {
  type CalendarData,
  type CalendarEvent,
  type CalendarInvoker,
  type EventDraft,
  type Occurrence,
  type ParticipationStatus,
  addressOf,
  deleteEvent,
  draftOf,
  eventFields,
  expandOccurrences,
  isOrganizer,
  loadCalendar,
  localDay,
  myParticipant,
  parseGuests,
  respond,
  saveEvent,
  validateDraft,
} from "@/lib/mail/calendar";
import Link from "next/link";
import { type FormEvent, useCallback, useEffect, useMemo, useState } from "react";

const WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const field =
  "w-full rounded-xl border border-[var(--bm-border)] bg-[rgba(140,175,228,0.08)] px-3 py-2 text-sm text-[var(--bm-fg)] outline-none transition focus:border-[rgba(91,180,255,0.42)] focus:ring-2 focus:ring-[rgba(91,180,255,0.18)]";
const label =
  "mb-1 block text-xs font-medium uppercase tracking-[0.14em] text-[var(--bm-fg-muted)]";
const button =
  "rounded-full border border-[var(--bm-border)] px-3 py-1.5 text-sm text-[var(--bm-fg-muted)] transition hover:border-[var(--bm-border-strong)] hover:text-[var(--bm-fg)] disabled:opacity-50";
const primary =
  "rounded-full bg-[linear-gradient(135deg,_var(--bm-brand),_var(--bm-accent))] px-4 py-1.5 text-sm font-semibold text-slate-950 hover:brightness-110 disabled:opacity-50";

const STATUS_LABEL: Record<ParticipationStatus, string> = {
  "needs-action": "No reply yet",
  accepted: "Going",
  tentative: "Maybe",
  declined: "Not going",
};

/** The 6-week grid that shows a month, starting on Sunday. */
function monthGrid(month: Date): Date[] {
  const first = new Date(month.getFullYear(), month.getMonth(), 1);
  const start = new Date(first);
  start.setDate(1 - first.getDay());
  return Array.from(
    { length: 42 },
    (_, i) => new Date(start.getFullYear(), start.getMonth(), start.getDate() + i),
  );
}

const timeOf = (d: Date) => d.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" });

type Editing = { event: CalendarEvent | null; draft: EventDraft; guestText: string };

export function CalendarView() {
  const [month, setMonth] = useState(() => {
    const now = new Date();
    return new Date(now.getFullYear(), now.getMonth(), 1);
  });
  const [client, setClient] = useState<CalendarInvoker | null>(null);
  const [me, setMe] = useState<string[]>([]);
  const [data, setData] = useState<CalendarData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [selectedDay, setSelectedDay] = useState(() => localDay(new Date()));
  const [editing, setEditing] = useState<Editing | null>(null);
  const [viewing, setViewing] = useState<Occurrence | null>(null);

  const grid = useMemo(() => monthGrid(month), [month]);
  const rangeEnd = grid[grid.length - 1]!;
  const windowEnd = useMemo(
    () => new Date(rangeEnd.getFullYear(), rangeEnd.getMonth(), rangeEnd.getDate() + 1),
    [rangeEnd],
  );

  const reload = useCallback(
    async (c: CalendarInvoker, username: string[]) => {
      const next = await loadCalendar(c, windowEnd);
      setData(next);
      setMe([...new Set([...next.me, ...username])]);
    },
    [windowEnd],
  );

  useEffect(() => {
    let live = true;
    getBrowserJmapClient()
      .then(async (c) => {
        if (!live) return;
        setClient(c);
        const username = c.session.username?.includes("@")
          ? [c.session.username.toLowerCase()]
          : [];
        await reload(c, username);
        if (live) setError(null);
      })
      .catch(() => live && setError("Could not load your calendar."));
    return () => {
      live = false;
    };
  }, [reload]);

  const byDay = useMemo(() => {
    const map = new Map<string, Occurrence[]>();
    if (!data) return map;
    const from = grid[0]!;
    for (const ev of data.events) {
      for (const occ of expandOccurrences(ev, from, windowEnd)) {
        // A multi-day event shows on each day it covers.
        const last = new Date(Math.max(occ.start.getTime(), occ.end.getTime() - 1));
        for (
          let d = new Date(occ.start.getFullYear(), occ.start.getMonth(), occ.start.getDate());
          d <= last;
          d.setDate(d.getDate() + 1)
        ) {
          const key = localDay(d);
          map.set(key, [...(map.get(key) ?? []), occ]);
        }
      }
    }
    for (const list of map.values()) list.sort((a, b) => a.start.getTime() - b.start.getTime());
    return map;
  }, [data, grid, windowEnd]);

  const defaultCalendar = data?.calendars.find((c) => c.isDefault) ?? data?.calendars[0];
  const calendarColor = (id: string) =>
    data?.calendars.find((c) => c.id === id)?.color ?? "var(--bm-brand)";

  function openNew(day: string) {
    if (!defaultCalendar) return;
    const at = new Date(`${day}T09:00`);
    setViewing(null);
    setEditing({ event: null, draft: draftOf(null, defaultCalendar.id, at), guestText: "" });
  }

  function openEdit(event: CalendarEvent) {
    const draft = draftOf(event, event.calendarId, new Date());
    setViewing(null);
    setEditing({ event, draft, guestText: draft.guests.join(", ") });
  }

  /** Runs a change; a saved change whose guest email failed still shows a warning. */
  async function run(
    task: (onNotSent: (message: string) => void) => Promise<void>,
    failure: string,
  ) {
    if (!client) return;
    setBusy(true);
    let notSent: string | null = null;
    try {
      await task((message) => {
        notSent = message;
      });
      await reload(client, me);
      setError(notSent);
    } catch (err) {
      setError(`${failure} ${err instanceof Error ? err.message : ""}`.trim());
    } finally {
      setBusy(false);
    }
  }

  async function save(e: FormEvent) {
    e.preventDefault();
    if (!editing || !client) return;
    const guests = parseGuests(editing.guestText);
    if (guests.invalid.length) {
      setError(`Not an email address: ${guests.invalid.join(", ")}`);
      return;
    }
    const draft = { ...editing.draft, guests: guests.valid };
    const problem = validateDraft(draft);
    if (problem) {
      setError(problem);
      return;
    }
    const organizer = { email: me[0] ?? "" };
    await run(async (onNotSent) => {
      await saveEvent(
        client,
        eventFields(draft, organizer, editing.event ?? undefined),
        editing.event?.id,
        onNotSent,
      );
      setEditing(null);
    }, "Could not save the event.");
  }

  const set = (patch: Partial<EventDraft>) =>
    editing && setEditing({ ...editing, draft: { ...editing.draft, ...patch } });
  const today = localDay(new Date());
  const dayList = byDay.get(selectedDay) ?? [];

  return (
    <div className="mx-auto flex min-h-screen w-full max-w-7xl flex-col gap-4 px-4 py-4 md:px-6">
      <header className="flex flex-wrap items-center gap-3">
        <Link href="/inbox" className={button}>
          Mail
        </Link>
        <h1 className="mr-auto text-2xl font-semibold tracking-[-0.02em]">
          {month.toLocaleDateString(undefined, { month: "long", year: "numeric" })}
        </h1>
        <button
          type="button"
          className={button}
          onClick={() => setMonth(new Date(month.getFullYear(), month.getMonth() - 1, 1))}
          aria-label="Previous month"
        >
          ‹
        </button>
        <button
          type="button"
          className={button}
          onClick={() => {
            const now = new Date();
            setMonth(new Date(now.getFullYear(), now.getMonth(), 1));
            setSelectedDay(today);
          }}
        >
          Today
        </button>
        <button
          type="button"
          className={button}
          onClick={() => setMonth(new Date(month.getFullYear(), month.getMonth() + 1, 1))}
          aria-label="Next month"
        >
          ›
        </button>
        <button
          type="button"
          className={primary}
          disabled={!defaultCalendar}
          onClick={() => openNew(selectedDay)}
        >
          New event
        </button>
        <Link href="/settings/calendar-sync" className={button}>
          Sync
        </Link>
      </header>

      {error ? (
        <p
          role="alert"
          className="rounded-xl border border-[rgba(255,120,120,0.4)] bg-[rgba(255,120,120,0.08)] px-4 py-2 text-sm"
        >
          {error}
        </p>
      ) : null}
      {!data && !error ? (
        <p className="text-sm text-[var(--bm-fg-muted)]">Loading your calendar…</p>
      ) : null}
      {data && !data.calendars.length ? (
        <p className="text-sm text-[var(--bm-fg-muted)]">This account has no calendar yet.</p>
      ) : null}

      <div className="grid min-h-0 flex-1 gap-4 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <section aria-label="Month" className="overflow-x-auto">
          <div className="grid min-w-[36rem] grid-cols-7 overflow-hidden rounded-2xl border border-[var(--bm-border)]">
            {WEEKDAYS.map((d) => (
              <div
                key={d}
                className="border-b border-[var(--bm-border)] bg-[var(--bm-surface)] px-2 py-1.5 text-xs font-semibold uppercase tracking-[0.14em] text-[var(--bm-fg-muted)]"
              >
                {d}
              </div>
            ))}
            {grid.map((d) => {
              const key = localDay(d);
              const list = byDay.get(key) ?? [];
              const inMonth = d.getMonth() === month.getMonth();
              return (
                <div
                  key={key}
                  className={`min-h-24 border-b border-r border-[var(--bm-border)] p-1.5 ${inMonth ? "" : "opacity-50"} ${
                    key === selectedDay ? "bg-[rgba(91,180,255,0.08)]" : ""
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => setSelectedDay(key)}
                    onDoubleClick={() => openNew(key)}
                    aria-label={`${d.toDateString()}, ${list.length} events`}
                    className={`mb-1 flex size-7 items-center justify-center rounded-full text-xs ${
                      key === today
                        ? "bg-[var(--bm-brand)] font-semibold text-slate-950"
                        : "text-[var(--bm-fg-muted)] hover:bg-[rgba(143,210,255,0.08)]"
                    }`}
                  >
                    {d.getDate()}
                  </button>
                  <ul className="space-y-0.5">
                    {list.slice(0, 3).map((o) => (
                      <li key={`${o.event.id}-${o.start.getTime()}`}>
                        <button
                          type="button"
                          onClick={() => {
                            setSelectedDay(key);
                            setEditing(null);
                            setViewing(o);
                          }}
                          className="w-full truncate rounded-md px-1.5 py-0.5 text-left text-xs hover:brightness-110"
                          style={{
                            background: `color-mix(in srgb, ${calendarColor(o.event.calendarId)} 22%, transparent)`,
                          }}
                        >
                          {o.event.isAllDay ? "" : `${timeOf(o.start)} `}
                          {o.event.title || "(no title)"}
                        </button>
                      </li>
                    ))}
                    {list.length > 3 ? (
                      <li>
                        <button
                          type="button"
                          onClick={() => setSelectedDay(key)}
                          className="px-1.5 text-xs text-[var(--bm-fg-muted)]"
                        >
                          {list.length - 3} more
                        </button>
                      </li>
                    ) : null}
                  </ul>
                </div>
              );
            })}
          </div>
        </section>

        <aside className="space-y-4">
          {editing ? (
            <form
              onSubmit={save}
              className="space-y-3 rounded-2xl border border-[var(--bm-border)] bg-[var(--bm-surface)] p-4"
              aria-label="Event"
            >
              <h2 className="text-lg font-semibold">
                {editing.event ? "Edit event" : "New event"}
              </h2>
              <div>
                <label className={label} htmlFor="ev-title">
                  Title
                </label>
                <input
                  id="ev-title"
                  className={field}
                  value={editing.draft.title}
                  onChange={(e) => set({ title: e.target.value })}
                  required
                />
              </div>
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={editing.draft.isAllDay}
                  onChange={(e) =>
                    set({
                      isAllDay: e.target.checked,
                      start: e.target.checked
                        ? editing.draft.start.slice(0, 10)
                        : `${editing.draft.start.slice(0, 10)}T09:00`,
                      end: e.target.checked
                        ? editing.draft.end.slice(0, 10)
                        : `${editing.draft.end.slice(0, 10)}T10:00`,
                    })
                  }
                />
                All day
              </label>
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-1">
                <div>
                  <label className={label} htmlFor="ev-start">
                    Starts
                  </label>
                  <input
                    id="ev-start"
                    type={editing.draft.isAllDay ? "date" : "datetime-local"}
                    className={field}
                    value={editing.draft.start}
                    onChange={(e) => set({ start: e.target.value })}
                  />
                </div>
                <div>
                  <label className={label} htmlFor="ev-end">
                    Ends
                  </label>
                  <input
                    id="ev-end"
                    type={editing.draft.isAllDay ? "date" : "datetime-local"}
                    className={field}
                    value={editing.draft.end}
                    onChange={(e) => set({ end: e.target.value })}
                  />
                </div>
              </div>
              <div>
                <label className={label} htmlFor="ev-repeat">
                  Repeats
                </label>
                <select
                  id="ev-repeat"
                  className={field}
                  value={editing.draft.repeat}
                  onChange={(e) => set({ repeat: e.target.value as EventDraft["repeat"] })}
                >
                  <option value="none">Does not repeat</option>
                  <option value="daily">Every day</option>
                  <option value="weekly">Every week</option>
                  <option value="monthly">Every month</option>
                  <option value="yearly">Every year</option>
                </select>
              </div>
              {data && data.calendars.length > 1 ? (
                <div>
                  <label className={label} htmlFor="ev-cal">
                    Calendar
                  </label>
                  <select
                    id="ev-cal"
                    className={field}
                    value={editing.draft.calendarId}
                    onChange={(e) => set({ calendarId: e.target.value })}
                  >
                    {data.calendars.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                </div>
              ) : null}
              <div>
                <label className={label} htmlFor="ev-loc">
                  Where
                </label>
                <input
                  id="ev-loc"
                  className={field}
                  value={editing.draft.location}
                  onChange={(e) => set({ location: e.target.value })}
                />
              </div>
              <div>
                <label className={label} htmlFor="ev-guests">
                  Guests
                </label>
                <input
                  id="ev-guests"
                  className={field}
                  placeholder="name@example.com, …"
                  value={editing.guestText}
                  onChange={(e) => setEditing({ ...editing, guestText: e.target.value })}
                />
                <p className="mt-1 text-xs text-[var(--bm-fg-muted)]">
                  Guests get an email invitation they can answer from Gmail, Outlook or Apple
                  Calendar.
                </p>
              </div>
              <div>
                <label className={label} htmlFor="ev-desc">
                  Notes
                </label>
                <textarea
                  id="ev-desc"
                  rows={3}
                  className={field}
                  value={editing.draft.description}
                  onChange={(e) => set({ description: e.target.value })}
                />
              </div>
              <div className="flex flex-wrap gap-2">
                <button type="submit" className={primary} disabled={busy}>
                  {busy
                    ? "Saving…"
                    : parseGuests(editing.guestText).valid.length
                      ? "Save and send"
                      : "Save"}
                </button>
                <button type="button" className={button} onClick={() => setEditing(null)}>
                  Cancel
                </button>
                {editing.event ? (
                  <button
                    type="button"
                    className={`${button} ml-auto`}
                    disabled={busy}
                    onClick={() => {
                      const id = editing.event!.id;
                      void run(async (onNotSent) => {
                        await deleteEvent(client!, id, onNotSent);
                        setEditing(null);
                      }, "Could not delete the event.");
                    }}
                  >
                    Delete
                  </button>
                ) : null}
              </div>
            </form>
          ) : viewing ? (
            <EventCard
              occ={viewing}
              me={me}
              busy={busy}
              onClose={() => setViewing(null)}
              onEdit={() => openEdit(viewing.event)}
              onRespond={(status) =>
                void run(async (onNotSent) => {
                  await respond(client!, viewing.event, me, status, onNotSent);
                  setViewing(null);
                }, "Could not send your reply.")
              }
            />
          ) : (
            <section
              className="rounded-2xl border border-[var(--bm-border)] bg-[var(--bm-surface)] p-4"
              aria-label="Day"
            >
              <h2 className="mb-2 text-lg font-semibold">
                {new Date(`${selectedDay}T12:00`).toLocaleDateString(undefined, {
                  weekday: "long",
                  month: "long",
                  day: "numeric",
                })}
              </h2>
              {dayList.length ? (
                <ul className="space-y-2">
                  {dayList.map((o) => (
                    <li key={`${o.event.id}-${o.start.getTime()}`}>
                      <button
                        type="button"
                        onClick={() => setViewing(o)}
                        className="w-full rounded-xl px-2 py-1.5 text-left hover:bg-[rgba(143,210,255,0.08)]"
                      >
                        <span className="block text-sm font-medium">
                          {o.event.title || "(no title)"}
                        </span>
                        <span className="block text-xs text-[var(--bm-fg-muted)]">
                          {o.event.isAllDay ? "All day" : `${timeOf(o.start)} – ${timeOf(o.end)}`}
                        </span>
                      </button>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-sm text-[var(--bm-fg-muted)]">Nothing planned.</p>
              )}
              <button
                type="button"
                className={`${button} mt-3`}
                disabled={!defaultCalendar}
                onClick={() => openNew(selectedDay)}
              >
                Add an event this day
              </button>
            </section>
          )}
        </aside>
      </div>
    </div>
  );
}

function EventCard({
  occ,
  me,
  busy,
  onClose,
  onEdit,
  onRespond,
}: {
  occ: Occurrence;
  me: string[];
  busy: boolean;
  onClose: () => void;
  onEdit: () => void;
  onRespond: (s: Exclude<ParticipationStatus, "needs-action">) => void;
}) {
  const ev = occ.event;
  const mine = isOrganizer(ev, me);
  const myKey = myParticipant(ev, me);
  const myStatus = myKey ? ev.participants?.[myKey]?.participationStatus : undefined;
  const people = Object.values(ev.participants ?? {});
  const when = ev.isAllDay
    ? occ.start.toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" })
    : `${occ.start.toLocaleString(undefined, { weekday: "short", month: "short", day: "numeric", hour: "numeric", minute: "2-digit" })} – ${timeOf(occ.end)}`;
  return (
    <section
      className="space-y-3 rounded-2xl border border-[var(--bm-border)] bg-[var(--bm-surface)] p-4"
      aria-label="Event details"
    >
      <div className="flex items-start gap-2">
        <h2 className="mr-auto text-lg font-semibold">{ev.title || "(no title)"}</h2>
        <button type="button" className={button} onClick={onClose} aria-label="Close">
          ×
        </button>
      </div>
      <p className="text-sm">{when}</p>
      {ev.recurrenceRules?.length ? (
        <p className="text-xs text-[var(--bm-fg-muted)]">
          Repeats {ev.recurrenceRules[0]!.frequency}
        </p>
      ) : null}
      {ev.location ? <p className="text-sm">{ev.location}</p> : null}
      {ev.description ? (
        <p className="whitespace-pre-wrap text-sm text-[var(--bm-fg-muted)]">{ev.description}</p>
      ) : null}
      {people.length ? (
        <ul className="space-y-1 text-sm">
          {people.map((p) => {
            const a = addressOf(p) ?? "unknown";
            return (
              <li key={a} className="flex justify-between gap-2">
                <span className="truncate">
                  {p.name || a}
                  {p.roles?.owner ? " (organizer)" : ""}
                </span>
                <span className="shrink-0 text-xs text-[var(--bm-fg-muted)]">
                  {STATUS_LABEL[p.participationStatus ?? "needs-action"]}
                </span>
              </li>
            );
          })}
        </ul>
      ) : null}
      {!mine && myKey ? (
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs uppercase tracking-[0.14em] text-[var(--bm-fg-muted)]">
            Going?
          </span>
          {(["accepted", "tentative", "declined"] as const).map((s) => (
            <button
              key={s}
              type="button"
              disabled={busy}
              className={myStatus === s ? primary : button}
              onClick={() => onRespond(s)}
            >
              {s === "accepted" ? "Yes" : s === "tentative" ? "Maybe" : "No"}
            </button>
          ))}
        </div>
      ) : null}
      {mine ? (
        <button type="button" className={button} onClick={onEdit}>
          Edit
        </button>
      ) : null}
    </section>
  );
}

import { describe, expect, it } from "vitest";
// The real JMAP handlers and store from servers/mail, so the client is checked
// against what the mail server actually answers and mails.
import { dispatch } from "../../../../../servers/mail/src/jmap/dispatch.mjs";
import { createHandlers } from "../../../../../servers/mail/src/jmap/handlers.mjs";
import { createMemoryStore } from "../../../../../servers/mail/src/store/memoryStore.mjs";
import {
  type CalendarEvent,
  type CalendarInvoker,
  type EventDraft,
  deleteEvent,
  draftOf,
  durationMs,
  eventFields,
  expandOccurrences,
  isOrganizer,
  loadCalendar,
  notScheduledMessage,
  parseGuests,
  respond,
  saveEvent,
  toDuration,
  toInstant,
  validateDraft,
} from "../src/lib/mail/calendar";

interface Sent {
  mailFrom: string;
  rcptTo: string[];
  raw: string | Uint8Array;
}

function server(email = "alice@mail.example.net", mailDown = false) {
  const store = createMemoryStore();
  const account = store.createAccount({ id: `acct-${email}`, email });
  store.addIdentity(account.id, { email });
  const calendar = store.createCalendar(account.id, { name: "Personal" });
  const sent: Sent[] = [];
  const handlers = createHandlers(store, {
    transport: {
      send: async (m: Sent) => {
        if (mailDown) throw new Error("connection refused");
        sent.push(m);
        return { code: 250, text: "ok" };
      },
    },
  });
  const client: CalendarInvoker = {
    invoke: (methodCalls) =>
      dispatch({ methodCalls }, handlers, { accountId: account.id }) as ReturnType<
        CalendarInvoker["invoke"]
      >,
  };
  return { store, account, calendarId: calendar.id as string, client, sent };
}

const raw = (m: Sent) => (typeof m.raw === "string" ? m.raw : Buffer.from(m.raw).toString("utf8"));
const me = { email: "alice@mail.example.net", name: "Alice" };

function draft(calendarId: string, over: Partial<EventDraft> = {}): EventDraft {
  return {
    calendarId,
    title: "Planning",
    description: "Agenda",
    location: "Room 4",
    start: "2027-01-12T10:00",
    end: "2027-01-12T11:30",
    isAllDay: false,
    guests: [],
    repeat: "none",
    ...over,
  };
}

describe("calendar client", () => {
  it("parses guests and durations", () => {
    expect(parseGuests("Bob@Example.com, <carol@x.org>; nope bob@example.com")).toEqual({
      valid: ["bob@example.com", "carol@x.org"],
      invalid: ["nope"],
    });
    expect(durationMs("PT1H30M")).toBe(5_400_000);
    expect(durationMs("P1DT2H")).toBe(26 * 3_600_000);
    expect(toDuration(5_400_000)).toBe("PT1H30M");
    expect(toDuration(86_400_000)).toBe("P1D");
  });

  it("reads wall times in a zone", () => {
    expect(toInstant("2027-07-01T09:00:00", "America/New_York").toISOString()).toBe(
      "2027-07-01T13:00:00.000Z",
    );
    expect(toInstant("2027-01-01T09:00:00", "Europe/Paris").toISOString()).toBe(
      "2027-01-01T08:00:00.000Z",
    );
    expect(toInstant("2027-01-01T09:00:00Z").toISOString()).toBe("2027-01-01T09:00:00.000Z");
  });

  it("validates a draft", () => {
    expect(validateDraft(draft("c", { title: " " }))).toMatch(/title/);
    expect(validateDraft(draft("c", { end: "2027-01-12T09:00" }))).toMatch(/after/);
    expect(validateDraft(draft("c"))).toBeNull();
  });

  it("saves, loads and deletes an event without guests, sending no mail", async () => {
    const s = server();
    const id = await saveEvent(s.client, eventFields(draft(s.calendarId), me, undefined, "UTC"));
    const data = await loadCalendar(s.client, new Date("2027-02-01T00:00:00Z"));
    expect(data.calendars.map((c) => c.name)).toContain("Personal");
    expect(data.me).toEqual(["alice@mail.example.net"]);
    const ev = data.events.find((e) => e.id === id)!;
    expect(ev).toMatchObject({
      title: "Planning",
      start: "2027-01-12T10:00:00",
      duration: "PT1H30M",
      timeZone: "UTC",
    });
    expect(draftOf(ev, s.calendarId, new Date()).end.slice(11)).toBe(localHm(ev, 90));
    await deleteEvent(s.client, id);
    expect((await loadCalendar(s.client, new Date("2027-02-01T00:00:00Z"))).events).toHaveLength(0);
    expect(s.sent).toHaveLength(0);
  });

  it("mails an iMIP invitation, an update and a cancellation to guests", async () => {
    const s = server();
    const fields = eventFields(
      draft(s.calendarId, { guests: ["bob@example.com"] }),
      me,
      undefined,
      "UTC",
    );
    const id = await saveEvent(s.client, fields);
    expect(s.sent).toHaveLength(1);
    expect(s.sent[0]!.rcptTo).toEqual(["bob@example.com"]);
    expect(raw(s.sent[0]!)).toMatch(/method=REQUEST/i);

    const [ev] = (await loadCalendar(s.client, new Date("2027-02-01T00:00:00Z"))).events as [
      CalendarEvent,
    ];
    expect(isOrganizer(ev, ["alice@mail.example.net"])).toBe(true);
    const moved = eventFields(
      draft(s.calendarId, {
        guests: ["bob@example.com"],
        start: "2027-01-13T10:00",
        end: "2027-01-13T11:00",
      }),
      me,
      ev,
      "UTC",
    );
    await saveEvent(s.client, moved, id);
    expect(s.sent).toHaveLength(2);
    expect(raw(s.sent[1]!)).toMatch(/Updated invitation/);

    await deleteEvent(s.client, id);
    expect(s.sent).toHaveLength(3);
    expect(raw(s.sent[2]!)).toMatch(/method=CANCEL/i);
  });

  it("saves the event but warns when the invitation email could not be sent", async () => {
    const s = server("alice@mail.example.net", true);
    const warnings: string[] = [];
    const fields = eventFields(
      draft(s.calendarId, { guests: ["bob@example.com"] }),
      me,
      undefined,
      "UTC",
    );
    const id = await saveEvent(s.client, fields, undefined, (m) => warnings.push(m));
    expect(id).toBeTruthy();
    expect(warnings).toHaveLength(1);
    expect(warnings[0]).toMatch(/^Saved, but the guests were not emailed\./);
    expect(warnings[0]).not.toMatch(/connection refused/);
    const data = await loadCalendar(s.client, new Date("2027-02-01T00:00:00Z"));
    expect(data.events.map((e) => e.id)).toContain(id);

    await deleteEvent(s.client, id, (m) => warnings.push(m));
    expect(warnings).toHaveLength(2);
    expect((await loadCalendar(s.client, new Date("2027-02-01T00:00:00Z"))).events).toHaveLength(0);
  });

  it("gives no warning when the guests were emailed", async () => {
    const s = server();
    const warnings: string[] = [];
    const fields = eventFields(
      draft(s.calendarId, { guests: ["bob@example.com"] }),
      me,
      undefined,
      "UTC",
    );
    await saveEvent(s.client, fields, undefined, (m) => warnings.push(m));
    expect(s.sent).toHaveLength(1);
    expect(warnings).toEqual([]);
  });

  it("explains a rate-limited invitation in plain words", () => {
    expect(notScheduledMessage({ notScheduled: { e1: { type: "rateLimit" } } }, "e1")).toMatch(
      /Too many invitations/,
    );
    expect(notScheduledMessage({ notScheduled: { e1: { type: "rateLimit" } } }, "e2")).toBeNull();
    expect(notScheduledMessage({}, "e1")).toBeNull();
  });

  it("mails the organizer a REPLY when I accept an invitation", async () => {
    const s = server("bob@example.com");
    const id = await saveEvent(s.client, {
      calendarId: s.calendarId,
      title: "Lunch",
      start: "2027-01-20T12:00:00",
      timeZone: "UTC",
      duration: "PT1H",
      participants: {
        p0: { email: "carol@x.org", roles: { owner: true }, participationStatus: "accepted" },
        p1: {
          email: "bob@example.com",
          roles: { attendee: true },
          participationStatus: "needs-action",
        },
      },
    });
    const [ev] = (await loadCalendar(s.client, new Date("2027-02-01T00:00:00Z"))).events as [
      CalendarEvent,
    ];
    expect(isOrganizer(ev, ["bob@example.com"])).toBe(false);
    s.sent.length = 0;
    await respond(s.client, ev, ["bob@example.com"], "accepted");
    expect(s.sent).toHaveLength(1);
    expect(s.sent[0]!.rcptTo).toEqual(["carol@x.org"]);
    expect(raw(s.sent[0]!)).toMatch(/method=REPLY/i);
    const [after] = (await loadCalendar(s.client, new Date("2027-02-01T00:00:00Z"))).events as [
      CalendarEvent,
    ];
    expect(after.participants?.p1?.participationStatus).toBe("accepted");
    expect(after.id).toBe(id);
  });

  it("expands repeating events into the visible range", () => {
    const base: CalendarEvent = {
      id: "e1",
      calendarId: "c",
      title: "Standup",
      start: "2026-01-05T09:00:00",
      timeZone: "UTC",
      duration: "PT15M",
    };
    const jan = [new Date("2027-01-01T00:00:00Z"), new Date("2027-02-01T00:00:00Z")] as const;
    const weekly = expandOccurrences(
      {
        ...base,
        recurrenceRules: [{ frequency: "weekly", byDay: [{ day: "mo" }, { day: "we" }] }],
      },
      ...jan,
    );
    expect(weekly).toHaveLength(8); // Jan 2027: 4 Mondays, 4 Wednesdays
    expect(weekly[0]!.start.toISOString()).toBe("2027-01-04T09:00:00.000Z");

    const counted = expandOccurrences(
      {
        ...base,
        start: "2027-01-10T09:00:00",
        recurrenceRules: [{ frequency: "daily", count: 3 }],
      },
      ...jan,
    );
    expect(counted.map((o) => o.start.getUTCDate())).toEqual([10, 11, 12]);

    const skipped = expandOccurrences(
      {
        ...base,
        start: "2027-01-10T09:00:00",
        recurrenceRules: [{ frequency: "daily", until: "2027-01-13T09:00:00" }],
        recurrenceOverrides: { "2027-01-11T09:00:00": { excluded: true } },
      },
      ...jan,
    );
    expect(skipped.map((o) => o.start.getUTCDate())).toEqual([10, 12, 13]);

    const monthly = expandOccurrences(
      { ...base, start: "2026-10-31T09:00:00", recurrenceRules: [{ frequency: "monthly" }] },
      ...jan,
    );
    expect(monthly.map((o) => o.start.getUTCDate())).toEqual([31]);
    expect(expandOccurrences(base, ...jan)).toHaveLength(0);
  });
});

// The draft shows times in the browser's zone: the event's end, as local HH:MM.
function localHm(ev: CalendarEvent, minutes: number): string {
  const end = new Date(toInstant(ev.start, ev.timeZone).getTime() + minutes * 60_000);
  return `${String(end.getHours()).padStart(2, "0")}:${String(end.getMinutes()).padStart(2, "0")}`;
}

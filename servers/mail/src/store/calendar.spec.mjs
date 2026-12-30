// Shared store-contract tests for calendars and calendar events. The same cases
// must hold in every store implementation (memoryStore and sqliteStore).

export function runCalendarContract(makeStore, { test, assert }) {
  const seed = () => {
    const s = makeStore();
    const a = s.createAccount({ email: "me@mail.example.net", oidcSubject: "sub-1" });
    return { s, accountId: a.id };
  };

  const eventFields = (calendarId, uid, start) => ({
    calendarId,
    uid,
    title: `Event ${uid}`,
    start,
    duration: "PT1H",
    timeZone: "UTC",
    participants: {},
    status: "confirmed",
    location: "Room 1",
    description: "desc",
  });

  test("createCalendar applies defaults and getCalendar returns it", () => {
    const { s, accountId } = seed();
    const cal = s.createCalendar(accountId, { name: "Work" });
    assert.ok(cal.id);
    assert.equal(cal.name, "Work");
    assert.equal(cal.color, null);
    assert.equal(cal.isDefault, false);
    assert.equal(cal.timeZone, null);
    assert.deepEqual(s.getCalendar(accountId, cal.id), cal);
  });

  test("createCalendar keeps explicit color, isDefault and timeZone", () => {
    const { s, accountId } = seed();
    const cal = s.createCalendar(accountId, {
      name: "Home",
      color: "#ff0000",
      isDefault: true,
      timeZone: "Europe/Paris",
    });
    assert.deepEqual(s.getCalendar(accountId, cal.id), {
      id: cal.id,
      name: "Home",
      color: "#ff0000",
      isDefault: true,
      timeZone: "Europe/Paris",
    });
  });

  test("getCalendar returns undefined for a missing id", () => {
    const { s, accountId } = seed();
    assert.equal(s.getCalendar(accountId, "nope"), undefined);
  });

  test("listCalendars returns every calendar of the account", () => {
    const { s, accountId } = seed();
    assert.deepEqual(s.listCalendars(accountId), []);
    const a = s.createCalendar(accountId, { name: "A" });
    const b = s.createCalendar(accountId, { name: "B" });
    const ids = s.listCalendars(accountId).map((c) => c.id).sort();
    assert.deepEqual(ids, [a.id, b.id].sort());
  });

  test("updateCalendar changes the name and persists it", () => {
    const { s, accountId } = seed();
    const cal = s.createCalendar(accountId, { name: "Old", color: "#00ff00" });
    s.updateCalendar(accountId, cal.id, { name: "New" });
    const got = s.getCalendar(accountId, cal.id);
    assert.equal(got.name, "New");
    assert.equal(got.color, "#00ff00");
  });

  test("destroyCalendar removes the calendar and its events", () => {
    const { s, accountId } = seed();
    const keep = s.createCalendar(accountId, { name: "Keep" });
    const drop = s.createCalendar(accountId, { name: "Drop" });
    const keptEvent = s.createEvent(accountId, eventFields(keep.id, "keep-1", "2026-03-01T10:00:00Z"));
    const droppedEvent = s.createEvent(accountId, eventFields(drop.id, "drop-1", "2026-03-02T10:00:00Z"));
    s.destroyCalendar(accountId, drop.id);
    assert.equal(s.getCalendar(accountId, drop.id), undefined);
    assert.deepEqual(s.listCalendars(accountId).map((c) => c.id), [keep.id]);
    const found = s.getEvents(accountId, [keptEvent.id, droppedEvent.id]).filter(Boolean);
    assert.deepEqual(found.map((e) => e.id), [keptEvent.id]);
  });

  test("createEvent returns an id and getEvents returns the stored fields", () => {
    const { s, accountId } = seed();
    const cal = s.createCalendar(accountId, { name: "Work" });
    const ev = s.createEvent(accountId, eventFields(cal.id, "uid-1", "2026-03-01T10:00:00Z"));
    assert.ok(ev.id);
    const [got] = s.getEvents(accountId, [ev.id]);
    assert.equal(got.id, ev.id);
    assert.equal(got.calendarId, cal.id);
    assert.equal(got.uid, "uid-1");
    assert.equal(got.title, "Event uid-1");
    assert.equal(got.start, "2026-03-01T10:00:00Z");
    assert.equal(got.duration, "PT1H");
    assert.equal(got.timeZone, "UTC");
    assert.equal(got.status, "confirmed");
    assert.equal(got.location, "Room 1");
    assert.equal(got.description, "desc");
  });

  test("updateEvent changes fields and destroyEvent removes the event", () => {
    const { s, accountId } = seed();
    const cal = s.createCalendar(accountId, { name: "Work" });
    const ev = s.createEvent(accountId, eventFields(cal.id, "uid-1", "2026-03-01T10:00:00Z"));
    s.updateEvent(accountId, ev.id, { title: "Renamed", duration: "PT2H" });
    const [got] = s.getEvents(accountId, [ev.id]);
    assert.equal(got.title, "Renamed");
    assert.equal(got.duration, "PT2H");
    assert.equal(got.uid, "uid-1");
    s.destroyEvent(accountId, ev.id);
    assert.deepEqual(s.getEvents(accountId, [ev.id]).filter(Boolean), []);
  });

  test("queryEventIds filters by after/before and sorts by start", () => {
    const { s, accountId } = seed();
    const cal = s.createCalendar(accountId, { name: "Work" });
    // Created out of order so the sort is observable.
    const late = s.createEvent(accountId, eventFields(cal.id, "late", "2026-03-05T10:00:00Z"));
    const early = s.createEvent(accountId, eventFields(cal.id, "early", "2026-03-01T10:00:00Z"));
    const both = s.queryEventIds(accountId, {
      calendarIds: [cal.id],
      after: "2026-02-01T00:00:00Z",
      before: "2026-04-01T00:00:00Z",
    });
    assert.deepEqual(both.ids, [early.id, late.id]);
    const onlyLate = s.queryEventIds(accountId, {
      calendarIds: [cal.id],
      after: "2026-03-03T00:00:00Z",
      before: "2026-03-10T00:00:00Z",
    });
    assert.deepEqual(onlyLate.ids, [late.id]);
    const onlyEarly = s.queryEventIds(accountId, {
      calendarIds: [cal.id],
      after: "2026-02-01T00:00:00Z",
      before: "2026-03-03T00:00:00Z",
    });
    assert.deepEqual(onlyEarly.ids, [early.id]);
  });

  test("Calendar state changes after create, update and destroy", () => {
    const { s, accountId } = seed();
    const s0 = s.stateOf(accountId, "Calendar");
    const cal = s.createCalendar(accountId, { name: "Work" });
    const s1 = s.stateOf(accountId, "Calendar");
    assert.notEqual(s1, s0);
    s.updateCalendar(accountId, cal.id, { name: "Renamed" });
    const s2 = s.stateOf(accountId, "Calendar");
    assert.notEqual(s2, s1);
    s.destroyCalendar(accountId, cal.id);
    const s3 = s.stateOf(accountId, "Calendar");
    assert.notEqual(s3, s2);
  });

  test("CalendarEvent state changes after create, update and destroy", () => {
    const { s, accountId } = seed();
    const cal = s.createCalendar(accountId, { name: "Work" });
    const s0 = s.stateOf(accountId, "CalendarEvent");
    const ev = s.createEvent(accountId, eventFields(cal.id, "uid-1", "2026-03-01T10:00:00Z"));
    const s1 = s.stateOf(accountId, "CalendarEvent");
    assert.notEqual(s1, s0);
    s.updateEvent(accountId, ev.id, { title: "Renamed" });
    const s2 = s.stateOf(accountId, "CalendarEvent");
    assert.notEqual(s2, s1);
    s.destroyEvent(accountId, ev.id);
    const s3 = s.stateOf(accountId, "CalendarEvent");
    assert.notEqual(s3, s2);
  });

  test("changesSince lists a created event id", () => {
    const { s, accountId } = seed();
    const cal = s.createCalendar(accountId, { name: "Work" });
    const old = s.stateOf(accountId, "CalendarEvent");
    const ev = s.createEvent(accountId, eventFields(cal.id, "uid-1", "2026-03-01T10:00:00Z"));
    const changes = s.changesSince(accountId, "CalendarEvent", old, 50);
    assert.deepEqual(changes.created, [ev.id]);
    assert.deepEqual(changes.updated, []);
    assert.deepEqual(changes.destroyed, []);
  });

  test("accounts are isolated: B cannot see A's calendar or events", () => {
    const s = makeStore();
    const a = s.createAccount({ email: "a@mail.example.net", oidcSubject: "sub-a" });
    const b = s.createAccount({ email: "b@mail.example.net", oidcSubject: "sub-b" });
    const cal = s.createCalendar(a.id, { name: "Private" });
    const ev = s.createEvent(a.id, eventFields(cal.id, "uid-1", "2026-03-01T10:00:00Z"));
    assert.equal(s.getCalendar(b.id, cal.id), undefined);
    assert.deepEqual(s.listCalendars(b.id), []);
    assert.deepEqual(s.getEvents(b.id, [ev.id]).filter(Boolean), []);
    assert.deepEqual(
      s.queryEventIds(b.id, {
        calendarIds: [cal.id],
        after: "2026-01-01T00:00:00Z",
        before: "2027-01-01T00:00:00Z",
      }).ids,
      [],
    );
    assert.equal(s.getCalendar(a.id, cal.id).name, "Private");
  });
}

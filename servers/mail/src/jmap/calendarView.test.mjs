import test from "node:test";
import assert from "node:assert/strict";
import {
  toJmapCalendar,
  toJmapEvent,
  eventFromCreate,
} from "./calendarView.mjs";

const newUid = () => "generated-uid";

const storedEvent = {
  id: "e1",
  calendarId: "c1",
  uid: "u1",
  title: "Standup",
  description: "Daily sync",
  start: "2026-03-02T09:00:00Z",
  duration: "PT15M",
  timeZone: "Europe/Berlin",
  isAllDay: false,
  status: "confirmed",
  location: "Room 4",
  participants: {
    p1: {
      name: "Ada",
      email: "ada@example.com",
      roles: { attendee: true },
      participationStatus: "accepted",
    },
  },
  keywords: { work: true, daily: true },
};

test("toJmapCalendar maps stored fields and adds JMAP defaults", () => {
  const result = toJmapCalendar({
    id: "c1",
    name: "Personal",
    color: "#ff0000",
    isDefault: true,
    timeZone: "UTC",
  });
  assert.deepEqual(result, {
    id: "c1",
    name: "Personal",
    color: "#ff0000",
    isDefault: true,
    timeZone: "UTC",
    isVisible: true,
    isSubscribed: true,
    sortOrder: 0,
    myRights: {
      mayReadItems: true,
      mayWriteAll: true,
      mayRSVP: true,
      mayDelete: true,
      mayAdmin: true,
    },
  });
});

test("toJmapCalendar keeps isDefault false", () => {
  const result = toJmapCalendar({
    id: "c2",
    name: "Work",
    color: "#00ff00",
    isDefault: false,
    timeZone: "Europe/Berlin",
  });
  assert.equal(result.isDefault, false);
  assert.equal(result.isVisible, true);
});

test("toJmapEvent returns all stored fields plus @type Event", () => {
  const result = toJmapEvent(storedEvent);
  assert.deepEqual(result, { ...storedEvent, "@type": "Event" });
});

test("toJmapEvent does not mutate the stored event", () => {
  const input = structuredClone(storedEvent);
  toJmapEvent(input);
  assert.deepEqual(input, storedEvent);
  assert.equal("@type" in input, false);
});

test("toJmapEvent with a properties array returns id plus those properties", () => {
  const result = toJmapEvent(storedEvent, ["title", "start"]);
  assert.deepEqual(result, {
    id: "e1",
    title: "Standup",
    start: "2026-03-02T09:00:00Z",
  });
});

test("toJmapEvent includes id even when it is not requested", () => {
  const result = toJmapEvent(storedEvent, ["location"]);
  assert.deepEqual(Object.keys(result).sort(), ["id", "location"]);
});

test("toJmapEvent with an empty properties array returns only id", () => {
  assert.deepEqual(toJmapEvent(storedEvent, []), { id: "e1" });
});

test("toJmapEvent with properties omits requested fields the event lacks", () => {
  const result = toJmapEvent({ id: "e2", title: "Bare" }, ["title", "location"]);
  assert.deepEqual(result, { id: "e2", title: "Bare" });
  assert.equal("location" in result, false);
});

test("toJmapEvent without a properties array returns everything", () => {
  assert.deepEqual(toJmapEvent(storedEvent, undefined), {
    ...storedEvent,
    "@type": "Event",
  });
  assert.deepEqual(toJmapEvent(storedEvent, null), {
    ...storedEvent,
    "@type": "Event",
  });
});

test("toJmapEvent passes participants and keywords through unchanged", () => {
  const result = toJmapEvent(storedEvent);
  assert.deepEqual(result.participants, storedEvent.participants);
  assert.deepEqual(result.keywords, storedEvent.keywords);

  const picked = toJmapEvent(storedEvent, ["participants", "keywords"]);
  assert.deepEqual(picked, {
    id: "e1",
    participants: storedEvent.participants,
    keywords: storedEvent.keywords,
  });
});

test("toJmapEvent leaves missing optional fields absent, not null", () => {
  const minimal = {
    id: "e3",
    calendarId: "c1",
    uid: "u3",
    title: "Minimal",
    start: "2026-03-03T10:00:00Z",
  };
  const result = toJmapEvent(minimal);
  assert.deepEqual(result, { ...minimal, "@type": "Event" });
  for (const key of [
    "description",
    "duration",
    "timeZone",
    "isAllDay",
    "status",
    "location",
    "participants",
    "keywords",
  ]) {
    assert.equal(key in result, false, `${key} should be absent`);
  }
});

test("eventFromCreate returns store fields for a minimal create object", () => {
  const result = eventFromCreate(
    { calendarId: "c1", title: "Lunch", start: "2026-03-04T12:00:00Z" },
    { newUid },
  );
  assert.equal(result.calendarId, "c1");
  assert.equal(result.title, "Lunch");
  assert.equal(result.start, "2026-03-04T12:00:00Z");
  assert.equal(result.uid, "generated-uid");
});

test("eventFromCreate keeps an explicit uid over newUid()", () => {
  let calls = 0;
  const result = eventFromCreate(
    {
      calendarId: "c1",
      uid: "client-uid",
      title: "Lunch",
      start: "2026-03-04T12:00:00Z",
    },
    {
      newUid: () => {
        calls += 1;
        return "generated-uid";
      },
    },
  );
  assert.equal(result.uid, "client-uid");
  assert.equal(calls, 0);
});

test("eventFromCreate carries optional fields through", () => {
  const participants = {
    p1: { email: "ada@example.com", roles: { attendee: true } },
  };
  const recurrenceRules = [{ frequency: "weekly", interval: 2 }];
  const result = eventFromCreate(
    {
      calendarId: "c1",
      title: "Review",
      start: "2026-03-05T15:00:00Z",
      description: "Quarterly",
      duration: "PT1H",
      timeZone: "UTC",
      isAllDay: false,
      participants,
      recurrenceRules,
      status: "tentative",
      location: "HQ",
    },
    { newUid },
  );
  assert.equal(result.description, "Quarterly");
  assert.equal(result.duration, "PT1H");
  assert.equal(result.timeZone, "UTC");
  assert.equal(result.isAllDay, false);
  assert.deepEqual(result.participants, participants);
  assert.deepEqual(result.recurrenceRules, recurrenceRules);
  assert.equal(result.status, "tentative");
  assert.equal(result.location, "HQ");
});

test("eventFromCreate does not invent absent optional fields", () => {
  const result = eventFromCreate(
    { calendarId: "c1", title: "Lunch", start: "2026-03-04T12:00:00Z" },
    { newUid },
  );
  for (const key of ["description", "duration", "participants", "location"]) {
    assert.equal(key in result, false, `${key} should be absent`);
  }
});

const validCreate = {
  calendarId: "c1",
  title: "Lunch",
  start: "2026-03-04T12:00:00Z",
};

test("eventFromCreate rejects a missing calendarId", () => {
  const { calendarId, ...rest } = validCreate;
  assert.throws(
    () => eventFromCreate(rest, { newUid }),
    new Error("invalidProperties: calendarId"),
  );
});

test("eventFromCreate rejects a missing or non-string title", () => {
  const { title, ...rest } = validCreate;
  assert.throws(
    () => eventFromCreate(rest, { newUid }),
    new Error("invalidProperties: title"),
  );
  assert.throws(
    () => eventFromCreate({ ...validCreate, title: 42 }, { newUid }),
    new Error("invalidProperties: title"),
  );
});

test("eventFromCreate rejects a missing or non-ISO start", () => {
  const { start, ...rest } = validCreate;
  assert.throws(
    () => eventFromCreate(rest, { newUid }),
    new Error("invalidProperties: start"),
  );
  assert.throws(
    () => eventFromCreate({ ...validCreate, start: "not-a-date" }, { newUid }),
    new Error("invalidProperties: start"),
  );
  assert.throws(
    () => eventFromCreate({ ...validCreate, start: 1772625600000 }, { newUid }),
    new Error("invalidProperties: start"),
  );
});

test("eventFromCreate reports the first bad property", () => {
  assert.throws(
    () => eventFromCreate({ title: 1, start: "nope" }, { newUid }),
    new Error("invalidProperties: calendarId"),
  );
  assert.throws(
    () => eventFromCreate({ calendarId: "c1", title: 1, start: "nope" }, { newUid }),
    new Error("invalidProperties: title"),
  );
});

import test from "node:test";
import assert from "node:assert/strict";
import { createMemoryStore } from "../store/memoryStore.mjs";
import { parseIcs } from "./ics.mjs";
import { applyInvitation } from "./imip.mjs";

const UID = "evt-1@example.com";

function setup() {
  const store = createMemoryStore();
  const account = store.createAccount({ email: "me@mail.example.net", oidcSubject: "sub-1" });
  return { store, accountId: account.id };
}

function invite({ method = "REQUEST", uid = UID, sequence = 0, title = "Planning", attendees } = {}) {
  const attendeeLines = attendees ?? [
    "ATTENDEE;CN=Alice;PARTSTAT=NEEDS-ACTION;RSVP=TRUE:mailto:alice@example.com",
    "ATTENDEE;CN=Bob;PARTSTAT=NEEDS-ACTION;RSVP=TRUE:mailto:bob@example.com",
  ];
  const lines = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    `METHOD:${method}`,
    "BEGIN:VEVENT",
    `UID:${uid}`,
    `SUMMARY:${title}`,
    "DTSTART:20261202T090000Z",
    "DTEND:20261202T100000Z",
    `SEQUENCE:${sequence}`,
    "ORGANIZER;CN=Olivia Org:mailto:olivia@example.com",
    ...attendeeLines,
    "END:VEVENT",
    "END:VCALENDAR",
  ];
  return parseIcs(lines.join("\r\n") + "\r\n");
}

function findByUid(store, accountId, uid) {
  const { ids } = store.queryEventIds(accountId, {});
  for (const ev of store.getEvents(accountId, ids)) {
    if (ev && ev.uid === uid) return ev;
  }
  return undefined;
}

function allEvents(store, accountId) {
  return store.getEvents(accountId, store.queryEventIds(accountId, {}).ids);
}

function participantByEmail(event, email) {
  return Object.values(event.participants).find((p) => p.email === email);
}

test("REQUEST with a new uid creates a tentative event in the default calendar", () => {
  const { store, accountId } = setup();
  const first = store.createCalendar(accountId, { name: "First" });
  const home = store.createCalendar(accountId, { name: "Home", isDefault: true });
  const result = applyInvitation(store, accountId, invite());
  assert.equal(result.action, "created");
  assert.ok(result.eventId);
  const ev = findByUid(store, accountId, UID);
  assert.equal(ev.id, result.eventId);
  assert.equal(ev.calendarId, home.id);
  assert.notEqual(ev.calendarId, first.id);
  assert.equal(ev.title, "Planning");
  assert.equal(ev.start, "2026-12-02T09:00:00Z");
  assert.equal(ev.status, "tentative");
  assert.equal(typeof ev.participants, "object");
  assert.ok(participantByEmail(ev, "alice@example.com"));
  assert.ok(participantByEmail(ev, "bob@example.com"));
  assert.equal(participantByEmail(ev, "alice@example.com").participationStatus, "needs-action");
});

test("REQUEST uses the first calendar when none is marked default", () => {
  const { store, accountId } = setup();
  const first = store.createCalendar(accountId, { name: "First" });
  store.createCalendar(accountId, { name: "Second" });
  const result = applyInvitation(store, accountId, invite());
  assert.equal(result.action, "created");
  assert.equal(findByUid(store, accountId, UID).calendarId, first.id);
});

test("REQUEST creates a default Personal calendar when the account has none", () => {
  const { store, accountId } = setup();
  assert.deepEqual(store.listCalendars(accountId), []);
  const result = applyInvitation(store, accountId, invite());
  assert.equal(result.action, "created");
  const calendars = store.listCalendars(accountId);
  assert.equal(calendars.length, 1);
  assert.equal(calendars[0].name, "Personal");
  assert.equal(calendars[0].isDefault, true);
  assert.equal(findByUid(store, accountId, UID).calendarId, calendars[0].id);
});

test("REQUEST with a higher sequence updates the same event", () => {
  const { store, accountId } = setup();
  const created = applyInvitation(store, accountId, invite({ sequence: 0, title: "Planning" }));
  const result = applyInvitation(store, accountId, invite({ sequence: 1, title: "Planning v2" }));
  assert.equal(result.action, "updated");
  assert.equal(result.eventId, created.eventId);
  assert.equal(allEvents(store, accountId).length, 1);
  assert.equal(findByUid(store, accountId, UID).title, "Planning v2");
});

test("REQUEST with an equal sequence is ignored", () => {
  const { store, accountId } = setup();
  applyInvitation(store, accountId, invite({ sequence: 2, title: "Planning" }));
  const result = applyInvitation(store, accountId, invite({ sequence: 2, title: "Changed" }));
  assert.equal(result.action, "ignored");
  assert.equal(allEvents(store, accountId).length, 1);
  assert.equal(findByUid(store, accountId, UID).title, "Planning");
});

test("REQUEST with a lower sequence is ignored", () => {
  const { store, accountId } = setup();
  applyInvitation(store, accountId, invite({ sequence: 3, title: "Planning" }));
  const result = applyInvitation(store, accountId, invite({ sequence: 1, title: "Stale" }));
  assert.equal(result.action, "ignored");
  assert.equal(allEvents(store, accountId).length, 1);
  assert.equal(findByUid(store, accountId, UID).title, "Planning");
});

test("CANCEL marks the stored event cancelled", () => {
  const { store, accountId } = setup();
  const created = applyInvitation(store, accountId, invite());
  const result = applyInvitation(store, accountId, invite({ method: "CANCEL", sequence: 1 }));
  assert.equal(result.action, "cancelled");
  const ev = findByUid(store, accountId, UID);
  assert.equal(ev.id, created.eventId);
  assert.equal(ev.status, "cancelled");
  assert.equal(allEvents(store, accountId).length, 1);
});

test("CANCEL for an unknown uid is ignored and creates nothing", () => {
  const { store, accountId } = setup();
  const result = applyInvitation(store, accountId, invite({ method: "CANCEL", uid: "unknown@example.com" }));
  assert.equal(result.action, "ignored");
  assert.equal(allEvents(store, accountId).length, 0);
});

test("REPLY updates the matching attendee's participationStatus", () => {
  const { store, accountId } = setup();
  const created = applyInvitation(store, accountId, invite());
  const reply = invite({
    method: "REPLY",
    attendees: ["ATTENDEE;CN=Bob;PARTSTAT=ACCEPTED:mailto:bob@example.com"],
  });
  const result = applyInvitation(store, accountId, reply);
  assert.equal(result.action, "replied");
  const ev = findByUid(store, accountId, UID);
  assert.equal(ev.id, created.eventId);
  assert.equal(participantByEmail(ev, "bob@example.com").participationStatus, "accepted");
  assert.equal(participantByEmail(ev, "alice@example.com").participationStatus, "needs-action");
  assert.equal(allEvents(store, accountId).length, 1);
});

test("PUBLISH creates a tentative event like REQUEST", () => {
  const { store, accountId } = setup();
  const result = applyInvitation(store, accountId, invite({ method: "PUBLISH" }));
  assert.equal(result.action, "created");
  assert.ok(result.eventId);
  const ev = findByUid(store, accountId, UID);
  assert.equal(ev.id, result.eventId);
  assert.equal(ev.title, "Planning");
  assert.equal(ev.start, "2026-12-02T09:00:00Z");
  assert.equal(ev.status, "tentative");
});

test("PUBLISH follows the same sequence rules as REQUEST", () => {
  const { store, accountId } = setup();
  const created = applyInvitation(store, accountId, invite({ method: "PUBLISH", sequence: 0 }));
  const updated = applyInvitation(store, accountId, invite({ method: "PUBLISH", sequence: 1, title: "Planning v2" }));
  assert.equal(updated.action, "updated");
  assert.equal(updated.eventId, created.eventId);
  const ignored = applyInvitation(store, accountId, invite({ method: "PUBLISH", sequence: 1, title: "Again" }));
  assert.equal(ignored.action, "ignored");
  assert.equal(findByUid(store, accountId, UID).title, "Planning v2");
});

import assert from "node:assert/strict";
import { test } from "node:test";
import { createMemoryStore } from "../store/memoryStore.mjs";
import { createInboundDelivery } from "./deliver.mjs";

const ADDRESS = "alice@mail.example.net";

function seedAlice() {
  const store = createMemoryStore();
  const a = store.createAccount({ email: ADDRESS, oidcSubject: "alice" });
  const inbox = store.createMailbox(a.id, { name: "Inbox", role: "inbox" });
  return { store, accountId: a.id, inboxId: inbox.id };
}

function vcalendar(method, extra = []) {
  return [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//Test//EN",
    `METHOD:${method}`,
    "BEGIN:VEVENT",
    "UID:inv-1",
    "SUMMARY:Planning",
    "DTSTART:20261203T100000Z",
    "DTEND:20261203T110000Z",
    "ORGANIZER;CN=Bob:mailto:bob@external.com",
    `ATTENDEE;CN=Alice;PARTSTAT=NEEDS-ACTION:mailto:${ADDRESS}`,
    ...extra,
    "END:VEVENT",
    "END:VCALENDAR",
  ].join("\r\n");
}

function multipartRaw({ subject, messageId, calendarBody }) {
  return [
    "From: Bob <bob@external.com>",
    `To: Alice <${ADDRESS}>`,
    `Subject: ${subject}`,
    `Message-ID: ${messageId}`,
    "Date: Mon, 30 Nov 2026 09:00:00 +0000",
    "MIME-Version: 1.0",
    'Content-Type: multipart/alternative; boundary="b1"',
    "",
    "--b1",
    "Content-Type: text/plain; charset=utf-8",
    "",
    "You are invited.",
    "--b1",
    "Content-Type: text/calendar; charset=utf-8; method=REQUEST",
    "",
    calendarBody,
    "--b1--",
    "",
  ].join("\r\n");
}

function plainRaw() {
  return [
    "From: Bob <bob@external.com>",
    `To: Alice <${ADDRESS}>`,
    "Subject: Just a note",
    "Message-ID: <plain@external.com>",
    "Date: Mon, 30 Nov 2026 09:00:00 +0000",
    "MIME-Version: 1.0",
    "Content-Type: text/plain; charset=utf-8",
    "",
    "No calendar here.",
    "",
  ].join("\r\n");
}

function deliverRaw(delivery, raw) {
  return delivery.deliver({ mailFrom: "bob@external.com", rcptTo: [ADDRESS], raw });
}

function inboxSubjects(store, accountId, inboxId) {
  const ids = store.queryEmailIds(accountId, { filter: { inMailbox: inboxId } }).ids;
  return store.getEmails(accountId, ids).map((e) => e.subject);
}

function allEvents(store, accountId) {
  return store.getEvents(accountId, store.queryEventIds(accountId, {}).ids);
}

test("inbound REQUEST invitation is filed in the Inbox and creates an event", () => {
  const { store, accountId, inboxId } = seedAlice();
  const delivery = createInboundDelivery(store, { now: () => 1_700_000_000_000 });
  const results = deliverRaw(delivery, multipartRaw({
    subject: "Invitation: Planning",
    messageId: "<inv-req@external.com>",
    calendarBody: vcalendar("REQUEST"),
  }));
  assert.equal(results[0].stored, true);
  assert.deepEqual(inboxSubjects(store, accountId, inboxId), ["Invitation: Planning"]);

  const events = allEvents(store, accountId);
  assert.equal(events.length, 1);
  assert.equal(events[0].title, "Planning");
  assert.equal(events[0].uid, "inv-1");
});

test("inbound CANCEL for an existing invitation marks the event cancelled", () => {
  const { store, accountId, inboxId } = seedAlice();
  const delivery = createInboundDelivery(store, { now: () => 1_700_000_000_000 });
  deliverRaw(delivery, multipartRaw({
    subject: "Invitation: Planning",
    messageId: "<inv-req@external.com>",
    calendarBody: vcalendar("REQUEST"),
  }));
  assert.equal(allEvents(store, accountId).length, 1);

  deliverRaw(delivery, multipartRaw({
    subject: "Cancelled: Planning",
    messageId: "<inv-cancel@external.com>",
    calendarBody: vcalendar("CANCEL", ["SEQUENCE:1"]),
  }));
  assert.equal(inboxSubjects(store, accountId, inboxId).length, 2);

  const events = allEvents(store, accountId);
  assert.equal(events.length, 1);
  assert.equal(events[0].uid, "inv-1");
  assert.equal(events[0].status, "cancelled");
});

test("inbound plain mail without a calendar part creates no event", () => {
  const { store, accountId, inboxId } = seedAlice();
  const delivery = createInboundDelivery(store, { now: () => 1_700_000_000_000 });
  const results = deliverRaw(delivery, plainRaw());
  assert.equal(results[0].stored, true);
  assert.deepEqual(inboxSubjects(store, accountId, inboxId), ["Just a note"]);
  assert.equal(store.queryEventIds(accountId, {}).ids.length, 0);
});

test("a garbage text/calendar part does not stop mail delivery", () => {
  const { store, accountId, inboxId } = seedAlice();
  const delivery = createInboundDelivery(store, { now: () => 1_700_000_000_000 });
  const results = deliverRaw(delivery, multipartRaw({
    subject: "Broken invite",
    messageId: "<inv-garbage@external.com>",
    calendarBody: "this is not an icalendar body\r\nBEGIN:VEVENT\r\n%%%%",
  }));
  assert.equal(results[0].stored, true);
  assert.deepEqual(inboxSubjects(store, accountId, inboxId), ["Broken invite"]);
  assert.equal(store.queryEventIds(accountId, {}).ids.length, 0);
});

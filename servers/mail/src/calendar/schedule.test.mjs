import { test } from "node:test";
import assert from "node:assert/strict";
import { addressOf, buildSchedulingMail, schedulingPlan } from "./schedule.mjs";
import { parseIcs } from "./ics.mjs";
import { createMemoryStore } from "../store/memoryStore.mjs";
import { createHandlers } from "../jmap/handlers.mjs";
import { dispatch } from "../jmap/dispatch.mjs";

const OWN = new Set(["me@example.org"]);
const base = {
  id: "e1",
  uid: "u-1",
  title: "Planning",
  start: "2027-01-05T10:00:00",
  timeZone: "America/Vancouver",
  duration: "PT1H",
  sequence: 0,
  participants: {
    p0: { email: "me@example.org", name: "Me", roles: { owner: true }, participationStatus: "accepted" },
    p1: { email: "ann@example.com", name: "Ann", roles: { attendee: true }, participationStatus: "needs-action" },
    p2: { sendTo: { imip: "mailto:Bob@Example.com" }, roles: { attendee: true } },
  },
};

const decode = (raw, type) => {
  const at = raw.indexOf(`Content-Type: ${type}`);
  assert.ok(at >= 0, `no ${type} part`);
  const body = raw.slice(raw.indexOf("\r\n\r\n", at) + 4).split("\r\n--")[0];
  return Buffer.from(body.replace(/\s+/g, ""), "base64").toString("utf8");
};

test("addressOf reads email or sendTo.imip and rejects junk", () => {
  assert.equal(addressOf({ email: " A@B.com " }), "a@b.com");
  assert.equal(addressOf({ sendTo: { imip: "mailto:x@y.org" } }), "x@y.org");
  assert.equal(addressOf({ email: "a@b.com\r\nBcc: z@z" }), null);
  assert.equal(addressOf({}), null);
});

test("a new event with guests sends one REQUEST to the guests, not to me", () => {
  const plan = schedulingPlan(null, base, OWN);
  assert.equal(plan.messages.length, 1);
  const [m] = plan.messages;
  assert.equal(m.method, "REQUEST");
  assert.deepEqual(m.to.map((p) => p.email), ["ann@example.com", "bob@example.com"]);
});

test("an event without guests, or organised by someone else, sends nothing on create", () => {
  const solo = { ...base, participants: { p0: base.participants.p0 } };
  assert.equal(schedulingPlan(null, solo, OWN).messages.length, 0);
  assert.equal(schedulingPlan(null, { ...base, participants: {} }, OWN).messages.length, 0);
  assert.equal(schedulingPlan(null, base, new Set(["other@x.org"])).messages.length, 0);
});

test("a time change sends an updated REQUEST and bumps SEQUENCE", () => {
  const plan = schedulingPlan(base, { ...base, start: "2027-01-05T11:00:00" }, OWN);
  assert.equal(plan.sequence, 1);
  assert.equal(plan.messages[0].kind, "updated");
  assert.equal(plan.messages[0].ev.sequence, 1);
  assert.equal(plan.messages[0].to.length, 2);
});

test("adding a guest invites only the new guest; removing one cancels for them", () => {
  const p = { ...base.participants };
  delete p.p2;
  p.p3 = { email: "cat@example.net", roles: { attendee: true } };
  const plan = schedulingPlan(base, { ...base, participants: p }, OWN);
  const cancel = plan.messages.find((m) => m.method === "CANCEL");
  const invite = plan.messages.find((m) => m.method === "REQUEST");
  assert.deepEqual(cancel.to.map((x) => x.email), ["bob@example.com"]);
  assert.equal(cancel.kind, "removed");
  assert.deepEqual(invite.to.map((x) => x.email), ["cat@example.net"]);
  assert.equal(plan.sequence, 1);
});

test("cancelling or deleting sends CANCEL to every guest", () => {
  const off = schedulingPlan(base, { ...base, status: "cancelled" }, OWN);
  assert.deepEqual(off.messages.map((m) => m.method), ["CANCEL"]);
  assert.equal(off.messages[0].to.length, 2);
  const gone = schedulingPlan(base, null, OWN);
  assert.equal(gone.messages[0].method, "CANCEL");
  assert.equal(gone.messages[0].ev.sequence, 1);
});

test("a guest changing their own answer sends REPLY to the organizer only", () => {
  const theirs = {
    ...base,
    participants: {
      p0: { email: "boss@example.com", roles: { owner: true } },
      p1: { email: "me@example.org", roles: { attendee: true }, participationStatus: "needs-action" },
      p2: { email: "ann@example.com", roles: { attendee: true } },
    },
  };
  const yes = { ...theirs, participants: { ...theirs.participants, p1: { ...theirs.participants.p1, participationStatus: "accepted" } } };
  const plan = schedulingPlan(theirs, yes, OWN);
  assert.equal(plan.messages.length, 1);
  assert.equal(plan.messages[0].method, "REPLY");
  assert.deepEqual(plan.messages[0].to.map((p) => p.email), ["boss@example.com"]);
  assert.equal(schedulingPlan(theirs, theirs, OWN).messages.length, 0);
});

test("the mail is iMIP: text, text/calendar with the method, and invite.ics", () => {
  const [m] = schedulingPlan(null, base, OWN).messages;
  const mail = buildSchedulingMail(m, { now: Date.UTC(2027, 0, 1), rand: () => 0.5 });
  assert.equal(mail.mailFrom, "me@example.org");
  assert.deepEqual(mail.rcptTo, ["ann@example.com", "bob@example.com"]);
  assert.match(mail.raw, /^Subject: Invitation: Planning$/m);
  assert.match(mail.raw, /Content-Type: multipart\/mixed/);
  assert.match(mail.raw, /Content-Type: text\/calendar; charset=utf-8; method=REQUEST/);
  assert.match(mail.raw, /filename="invite.ics"/);
  const ics = decode(mail.raw, "text/calendar").replace(/\r\n[ \t]/g, "");
  assert.match(ics, /^METHOD:REQUEST\r$/m);
  assert.match(ics, /^DTSTART;TZID=America\/Vancouver:20270105T100000\r$/m);
  assert.match(ics, /ATTENDEE;CN=Ann;CUTYPE=INDIVIDUAL;ROLE=REQ-PARTICIPANT;PARTSTAT=NEEDS-ACTION;RSVP=TRUE:mailto:ann@example.com/);
  assert.match(ics, /^ORGANIZER;CN=Me:mailto:me@example.org\r$/m);
  const parsed = parseIcs(ics);
  assert.equal(parsed.method, "REQUEST");
  assert.match(decode(mail.raw, "text/plain"), /When: 2027-01-05 10:00:00 \(America\/Vancouver\), for 1h/);
});

async function setup() {
  const store = createMemoryStore();
  const account = store.createAccount({ id: "a1", email: "me@example.org", oidcSubject: "s1", displayName: "Me" });
  const sent = [];
  const transport = { send: async (msg) => { sent.push(msg); return { code: 250, text: "ok" }; } };
  const handlers = createHandlers(store, { transport, now: () => Date.UTC(2027, 0, 1) });
  const call = async (args) => {
    const res = await dispatch({ using: ["urn:ietf:params:jmap:core", "urn:ietf:params:jmap:calendars"], methodCalls: [["CalendarEvent/set", { accountId: account.id, ...args }, "c"]] }, handlers, { accountId: account.id });
    return res.methodResponses[0][1];
  };
  const calendarId = store.listCalendars ? store.listCalendars(account.id)[0]?.id : undefined;
  return { store, account, sent, call, calendarId };
}

test("CalendarEvent/set mails guests only when sendSchedulingMessages is true", async () => {
  const { store, account, sent, call, calendarId } = await setup();
  const cal = calendarId ?? store.createCalendar(account.id, { name: "Personal" }).id;
  const ev = { calendarId: cal, title: "Planning", start: "2027-01-05T10:00:00", duration: "PT1H", participants: base.participants };
  const quiet = await call({ create: { k: ev } });
  assert.ok(quiet.created.k.id);
  assert.equal(sent.length, 0);
  const loud = await call({ create: { k: ev }, sendSchedulingMessages: true });
  assert.equal(sent.length, 1);
  assert.match(sent[0].raw, /method=REQUEST/);
  const id = loud.created.k.id;
  await call({ update: { [id]: { start: "2027-01-06T10:00:00" } }, sendSchedulingMessages: true });
  assert.equal(sent.length, 2);
  assert.equal(store.getEvents(account.id, [id])[0].sequence, 1);
  await call({ destroy: [id], sendSchedulingMessages: true });
  assert.equal(sent.length, 3);
  assert.match(sent[2].raw, /method=CANCEL/);
});

test("a failed send keeps the event saved", async () => {
  const store = createMemoryStore();
  const account = store.createAccount({ id: "a1", email: "me@example.org", oidcSubject: "s1" });
  const cal = (store.listCalendars?.(account.id)[0]) ?? store.createCalendar(account.id, { name: "Personal" });
  const transport = { send: async () => { throw new Error("relay down"); } };
  const handlers = createHandlers(store, { transport });
  const res = await dispatch({ using: [], methodCalls: [["CalendarEvent/set", { accountId: account.id, sendSchedulingMessages: true, create: { k: { calendarId: cal.id, title: "x", start: "2027-01-05T10:00:00", participants: base.participants } } }, "c"]] }, handlers, { accountId: account.id });
  const out = res.methodResponses[0][1];
  assert.ok(out.created.k.id);
  assert.equal(store.getEvents(account.id, [out.created.k.id]).length, 1);
});

test("invitations spend the account's send budget and stop when it is used up", async () => {
  const store = createMemoryStore();
  const account = store.createAccount({ id: "a1", email: "me@example.org", oidcSubject: "s1" });
  const cal = (store.listCalendars?.(account.id)[0]) ?? store.createCalendar(account.id, { name: "Personal" });
  const sent = [];
  const transport = { send: async (msg) => { sent.push(msg); return { code: 250, text: "ok" }; } };
  // Two guests per invite; the hour allows three recipients in all.
  const handlers = createHandlers(store, { transport, now: () => Date.UTC(2027, 0, 1), sendLimits: { perHour: 3 } });
  const create = (k) => dispatch({ using: [], methodCalls: [["CalendarEvent/set", { accountId: account.id, sendSchedulingMessages: true, create: { [k]: { calendarId: cal.id, title: k, start: "2027-01-05T10:00:00", participants: base.participants } } }, "c"]] }, handlers, { accountId: account.id });
  const first = (await create("first")).methodResponses[0][1];
  assert.equal(sent.length, 1);
  assert.equal(first.notScheduled, undefined, "a sent invite is not reported");
  const second = (await create("second")).methodResponses[0][1];
  const id = second.created.second.id;
  assert.ok(id, "the event is still saved");
  assert.equal(sent.length, 1, "the second invite is over the hourly budget");
  assert.equal(second.notScheduled[id].type, "rateLimit", "the caller is told the invite was not sent");
  assert.equal(second.notScheduled[id].method, "REQUEST");
});

// Outbound iMIP (RFC 6047 / RFC 5546): when an event with guests is saved, works
// out which invitation mail goes to whom, and builds it.
//   organizer = this account: create/change -> REQUEST, guest removed, event
//     cancelled or deleted -> CANCEL
//   guest = this account: own answer changed -> REPLY to the organizer
// Pure: the caller sends the messages and stores any new SEQUENCE.

import { eventToIcs } from "./eventIcs.mjs";
import { buildMime } from "../mime/build.mjs";
import { makeMessageId } from "../mime/messageId.mjs";

export const MAX_GUESTS = 100;

// The fields whose change means guests must get the new version (RFC 5546 2.1.4).
const SIGNIFICANT = ["start", "duration", "timeZone", "isAllDay", "title", "location", "description", "recurrenceRules", "recurrenceOverrides", "status"];

/** A participant's address: JSCalendar `email`, or `sendTo.imip` ("mailto:..."). */
/** One plain addr-spec: local@host.tld, no spaces, brackets, quotes, commas or controls. */
export function isMailAddress(email) {
  return typeof email === "string" && email.length <= 254
    && /^[^\s@<>"(),;:\[\]\x00-\x1f\x7f]{1,64}@(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/i.test(email);
}

export function addressOf(p) {
  const raw = p?.email ?? p?.sendTo?.imip ?? "";
  const email = String(raw).replace(/^mailto:/i, "").trim().toLowerCase();
  return isMailAddress(email) ? email : null;
}

/** { organizer, attendees } with every participant carrying a clean `email`. */
export function peopleOf(ev) {
  const list = [];
  for (const p of Object.values(ev?.participants ?? {})) {
    const email = addressOf(p);
    if (email) list.push({ ...p, email });
  }
  const organizer = list.find((p) => p.roles?.owner) ?? null;
  return { organizer, attendees: list.filter((p) => p !== organizer) };
}

const same = (a, b) => JSON.stringify(a ?? null) === JSON.stringify(b ?? null);
const sequenceOf = (ev) => Math.max(0, Math.trunc(Number(ev?.sequence) || 0));

// The event as sent: participants keyed afresh, only the people named.
function withPeople(ev, organizer, attendees, extra = {}) {
  const participants = { p0: { ...organizer, roles: { owner: true } } };
  attendees.forEach((a, i) => {
    participants[`p${i + 1}`] = { ...a, roles: { attendee: true } };
  });
  return { ...ev, ...extra, participants };
}

/**
 * The scheduling messages one change needs.
 * @param {object|null} before  stored event before the change (null: created)
 * @param {object|null} after   stored event after it (null: destroyed)
 * @param {Set<string>} own     this account's addresses, lower case
 * @returns {{ messages: Array<{method, from, to: string[], ev, kind}>, sequence: number|null }}
 *   sequence: the new SEQUENCE to store on `after`, or null to leave it
 */
export function schedulingPlan(before, after, own) {
  const messages = [];
  const cur = after ?? before;
  const was = before ? peopleOf(before) : { organizer: null, attendees: [] };
  const now = after ? peopleOf(after) : { organizer: null, attendees: [] };
  const organizer = (after ? now : was).organizer;
  if (!cur || !organizer) return { messages, sequence: null };
  const guests = (list) => list.filter((a) => !own.has(a.email)).slice(0, MAX_GUESTS);

  if (own.has(organizer.email)) {
    if (!after) {
      const to = guests(was.attendees);
      if (to.length) messages.push({ method: "CANCEL", kind: "cancelled", from: organizer, to, ev: withPeople(before, organizer, was.attendees, { status: "cancelled", sequence: sequenceOf(before) + 1 }) });
      return { messages, sequence: null };
    }
    if (!before) {
      const to = guests(now.attendees);
      if (to.length) messages.push({ method: "REQUEST", kind: "new", from: organizer, to, ev: withPeople(after, organizer, now.attendees) });
      return { messages, sequence: null };
    }
    const kept = new Set(now.attendees.map((a) => a.email));
    const known = new Set(was.attendees.map((a) => a.email));
    const removed = guests(was.attendees.filter((a) => !kept.has(a.email)));
    const added = guests(now.attendees.filter((a) => !known.has(a.email)));
    const cancelled = after.status === "cancelled" && before.status !== "cancelled";
    const changed = cancelled || SIGNIFICANT.some((k) => !same(before[k], after[k]));
    const sequence = changed || removed.length ? sequenceOf(before) + 1 : sequenceOf(after);
    if (removed.length) {
      messages.push({ method: "CANCEL", kind: "removed", from: organizer, to: removed, ev: withPeople(after, organizer, removed, { status: "cancelled", sequence }) });
    }
    if (cancelled) {
      const to = guests(now.attendees);
      if (to.length) messages.push({ method: "CANCEL", kind: "cancelled", from: organizer, to, ev: withPeople(after, organizer, now.attendees, { sequence }) });
    } else {
      const to = changed ? guests(now.attendees) : added;
      if (to.length) messages.push({ method: "REQUEST", kind: changed ? "updated" : "new", from: organizer, to, ev: withPeople(after, organizer, now.attendees, { sequence }) });
    }
    return { messages, sequence: sequence !== sequenceOf(before) ? sequence : null };
  }

  // This account is a guest: answer the organizer when its own reply changes.
  if (!before || !after) return { messages, sequence: null };
  const me = now.attendees.find((a) => own.has(a.email));
  if (!me) return { messages, sequence: null };
  const old = was.attendees.find((a) => a.email === me.email);
  const status = me.participationStatus ?? "needs-action";
  if (status === (old?.participationStatus ?? "needs-action") || status === "needs-action") {
    return { messages, sequence: null };
  }
  messages.push({ method: "REPLY", kind: status, from: me, to: [organizer], ev: withPeople(after, organizer, [me]) });
  return { messages, sequence: null };
}

const REPLY_WORD = { accepted: "Accepted", declined: "Declined", tentative: "Tentatively accepted", delegated: "Delegated" };

function subjectOf(m) {
  const title = m.ev.title || "(no title)";
  if (m.method === "REPLY") return `${REPLY_WORD[m.kind] ?? "Reply"}: ${title}`;
  if (m.method === "CANCEL") return m.kind === "removed" ? `Removed from: ${title}` : `Cancelled: ${title}`;
  return `${m.kind === "updated" ? "Updated invitation" : "Invitation"}: ${title}`;
}

function whenOf(ev) {
  const zone = ev.isAllDay ? "" : ev.timeZone ? ` (${ev.timeZone})` : "";
  const len = typeof ev.duration === "string" && ev.duration !== "PT0S" ? `, for ${ev.duration.replace(/^P(T)?/, "").toLowerCase()}` : "";
  return `${String(ev.start).replace("T", " ")}${zone}${len}`;
}

function textOf(m) {
  const ev = m.ev;
  const who = (p) => (p.name ? `${p.name} <${p.email}>` : p.email);
  const { organizer, attendees } = peopleOf(ev);
  const lines = [];
  if (m.method === "REPLY") {
    lines.push(`${who(m.from)} has ${String(REPLY_WORD[m.kind] ?? m.kind).toLowerCase()} this invitation.`, "");
  } else if (m.method === "CANCEL") {
    lines.push(m.kind === "removed" ? "You are no longer invited to this event." : "This event has been cancelled.", "");
  }
  lines.push(ev.title || "(no title)", `When: ${whenOf(ev)}`);
  if (ev.location) lines.push(`Where: ${ev.location}`);
  if (organizer) lines.push(`Organizer: ${who(organizer)}`);
  if (m.method === "REQUEST" && attendees.length) lines.push(`Guests: ${attendees.map(who).join(", ")}`);
  if (ev.description) lines.push("", ev.description);
  if (m.method === "REQUEST") lines.push("", "Your calendar app shows buttons to answer; the invite.ics file adds it to any calendar.");
  return lines.join("\r\n") + "\r\n";
}

const stampOf = (ms) => new Date(ms).toISOString().replace(/[-:]/g, "").replace(/\.\d{3}/, "");

/** One plan message -> { mailFrom, rcptTo, raw } for the outbound transport. */
export function buildSchedulingMail(m, { now = Date.now(), rand } = {}) {
  const domain = m.from.email.split("@")[1].replace(/[^A-Za-z0-9.-]/g, "") || "localhost";
  const ics = eventToIcs(m.ev, { method: m.method, stamp: stampOf(now) });
  const body = buildMime({
    from: [{ email: m.from.email, name: m.from.name ?? null }],
    to: m.to.map((p) => ({ email: p.email, name: p.name ?? null })),
    subject: subjectOf(m),
    textBody: textOf(m),
    htmlBody: null,
    calendar: { method: m.method, ics },
    messageId: makeMessageId(domain, now, rand),
    sentAt: now,
  });
  return { mailFrom: m.from.email, rcptTo: m.to.map((p) => p.email), raw: body };
}

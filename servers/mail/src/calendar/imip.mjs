const IGNORED = Object.freeze({ action: "ignored" });

function findByUid(store, accountId, uid) {
  const { ids } = store.queryEventIds(accountId, {});
  return store.getEvents(accountId, ids).find((e) => e && e.uid === uid);
}

function defaultCalendarId(store, accountId) {
  const calendars = store.listCalendars(accountId);
  const chosen = calendars.find((c) => c.isDefault) ?? calendars[0];
  if (chosen) return chosen.id;
  return store.createCalendar(accountId, { name: "Personal", isDefault: true }).id;
}

function durationOf(start, end) {
  const ms = Date.parse(end) - Date.parse(start);
  if (!(ms > 0)) return "PT0S";
  if (!start.includes("T") && ms % 86400000 === 0) return `P${ms / 86400000}D`;
  return `PT${ms / 1000}S`;
}

function validAttendees(ev) {
  return Array.isArray(ev.attendees)
    ? ev.attendees.filter((a) => a && typeof a === "object" && typeof a.email === "string" && a.email)
    : [];
}

function toParticipants(ev) {
  const out = {};
  const org = ev.organizer;
  if (org && typeof org.email === "string" && org.email) {
    out.p0 = { email: org.email, name: org.name ?? null, roles: { owner: true }, participationStatus: "accepted" };
  }
  validAttendees(ev).forEach((a, i) => {
    out[`p${i + 1}`] = {
      email: a.email,
      name: a.name ?? null,
      roles: { attendee: true },
      participationStatus: typeof a.partstat === "string" ? a.partstat.toLowerCase() : "needs-action",
    };
  });
  return out;
}

function sequenceOf(ev) {
  return Number.isFinite(ev.sequence) ? ev.sequence : 0;
}

function applyReply(store, accountId, existing, ev) {
  const participants = { ...existing.participants };
  let changed = false;
  for (const a of validAttendees(ev)) {
    const email = a.email.toLowerCase();
    const key = Object.keys(participants).find((k) => String(participants[k]?.email).toLowerCase() === email);
    if (!key || typeof a.partstat !== "string") continue;
    participants[key] = { ...participants[key], participationStatus: a.partstat.toLowerCase() };
    changed = true;
  }
  if (!changed) return IGNORED;
  store.updateEvent(accountId, existing.id, { participants });
  return { action: "replied", eventId: existing.id };
}

function applyOne(store, accountId, method, ev) {
  if (!ev || typeof ev !== "object" || typeof ev.uid !== "string" || !ev.uid) return IGNORED;
  const existing = findByUid(store, accountId, ev.uid);
  const sequence = sequenceOf(ev);
  if (method === "REPLY") return existing ? applyReply(store, accountId, existing, ev) : IGNORED;
  if (method === "CANCEL") {
    if (!existing) return IGNORED;
    const next = Math.max(sequence, existing.sequence ?? 0);
    store.updateEvent(accountId, existing.id, { status: "cancelled", sequence: next });
    return { action: "cancelled", eventId: existing.id };
  }
  if (method !== "REQUEST" && method !== "PUBLISH") return IGNORED;
  if (typeof ev.start !== "string" || Number.isNaN(Date.parse(ev.start))) return IGNORED;
  const fields = {
    title: ev.title ?? null,
    start: ev.start,
    duration: durationOf(ev.start, ev.end),
    timeZone: ev.timeZone ?? null,
    location: ev.location ?? null,
    description: ev.description ?? null,
    participants: toParticipants(ev),
    sequence,
  };
  if (!existing) {
    const created = store.createEvent(accountId, {
      ...fields, uid: ev.uid, calendarId: defaultCalendarId(store, accountId), status: "tentative",
    });
    return { action: "created", eventId: created.id };
  }
  if (sequence <= (existing.sequence ?? 0)) return IGNORED;
  store.updateEvent(accountId, existing.id, fields);
  return { action: "updated", eventId: existing.id };
}

export function applyInvitation(store, accountId, parsed) {
  const events = Array.isArray(parsed?.events) ? parsed.events : [];
  const method = typeof parsed?.method === "string" ? parsed.method.toUpperCase() : "PUBLISH";
  const results = events.map((ev) => applyOne(store, accountId, method, ev));
  if (results.length === 0) return IGNORED;
  return results.length === 1 ? results[0] : results;
}

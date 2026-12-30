// JMAP Calendar view: maps stored calendar/event records to JMAP shapes and
// turns client create objects into store fields.

const ISO_DATE_TIME = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})?$/;

const OPTIONAL_CREATE_FIELDS = [
  "description",
  "duration",
  "timeZone",
  "isAllDay",
  "participants",
  "recurrenceRules",
  "keywords",
  "status",
  "location",
];

export function toJmapCalendar(c) {
  return {
    id: c.id,
    name: c.name,
    color: c.color,
    isDefault: !!c.isDefault,
    timeZone: c.timeZone,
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
  };
}

export function toJmapEvent(e, properties) {
  const { ics: _raw, davName: _name, ...rest } = e; // CalDAV-only fields are not JMAP properties
  const full = { ...rest, "@type": "Event" };
  if (!Array.isArray(properties)) return full;
  const out = { id: e.id };
  for (const p of properties) {
    if (p in full) out[p] = full[p];
  }
  return out;
}

export function eventFromCreate(obj, { newUid }) {
  if (typeof obj.calendarId !== "string" || obj.calendarId === "") {
    throw new Error("invalidProperties: calendarId");
  }
  if (typeof obj.title !== "string") {
    throw new Error("invalidProperties: title");
  }
  if (
    typeof obj.start !== "string" ||
    !ISO_DATE_TIME.test(obj.start) ||
    Number.isNaN(Date.parse(obj.start))
  ) {
    throw new Error("invalidProperties: start");
  }
  const event = {
    calendarId: obj.calendarId,
    uid: obj.uid ?? newUid(),
    title: obj.title,
    start: obj.start,
  };
  for (const key of OPTIONAL_CREATE_FIELDS) {
    if (obj[key] !== undefined) event[key] = obj[key];
  }
  return event;
}

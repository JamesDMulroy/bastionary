function parseDate(value) {
  const ms = typeof value === "string" ? Date.parse(value) : NaN;
  if (Number.isNaN(ms)) {
    throw new Error(`invalidArguments: bad date ${value}`);
  }
  return ms;
}

function collect(filter, out) {
  if (filter === undefined || filter === null) return;
  if (filter.operator !== undefined) {
    if (filter.operator !== "AND") {
      throw new Error(`unsupportedFilter: ${filter.operator}`);
    }
    for (const child of filter.conditions ?? []) collect(child, out);
    return;
  }
  if (filter.inCalendar !== undefined) out.calendarIds.push(filter.inCalendar);
  if (filter.inCalendars !== undefined) out.calendarIds.push(...filter.inCalendars);
  if (filter.after !== undefined) out.after = parseDate(filter.after);
  if (filter.before !== undefined) out.before = parseDate(filter.before);
}

export function normalizeEventFilter(filter) {
  const acc = { calendarIds: [] };
  collect(filter, acc);
  const result = {};
  if (acc.calendarIds.length > 0) result.calendarIds = [...new Set(acc.calendarIds)];
  if (acc.after !== undefined) result.after = acc.after;
  if (acc.before !== undefined) result.before = acc.before;
  return result;
}

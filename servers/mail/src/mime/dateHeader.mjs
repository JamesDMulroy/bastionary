const DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const MONTHS = [
  "Jan", "Feb", "Mar", "Apr", "May", "Jun",
  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
];

const pad = (n, width = 2) => String(n).padStart(width, "0");

export function formatDate(date, offsetMinutes = 0) {
  const shifted = new Date(date.getTime() + offsetMinutes * 60000);
  const sign = offsetMinutes < 0 ? "-" : "+";
  const abs = Math.abs(offsetMinutes);
  const zone = `${sign}${pad(Math.floor(abs / 60))}${pad(abs % 60)}`;
  return (
    `${DAYS[shifted.getUTCDay()]}, ${shifted.getUTCDate()} ` +
    `${MONTHS[shifted.getUTCMonth()]} ${pad(shifted.getUTCFullYear(), 4)} ` +
    `${pad(shifted.getUTCHours())}:${pad(shifted.getUTCMinutes())}:` +
    `${pad(shifted.getUTCSeconds())} ${zone}`
  );
}

const DATE_RE =
  /^\s*(?:([A-Za-z]{3}),\s*)?(\d{1,2})\s+([A-Za-z]{3})\s+(\d{4})\s+(\d{2}):(\d{2})(?::(\d{2}))?\s+(?:([+-])(\d{2})(\d{2})|(GMT|UT))\s*$/;

export function parseDate(text) {
  if (typeof text !== "string") return null;
  const m = DATE_RE.exec(text);
  if (!m) return null;

  const month = MONTHS.indexOf(m[3][0].toUpperCase() + m[3].slice(1).toLowerCase());
  if (month < 0) return null;
  if (m[1] !== undefined) {
    const day = m[1][0].toUpperCase() + m[1].slice(1).toLowerCase();
    if (!DAYS.includes(day)) return null;
  }

  const dayOfMonth = Number(m[2]);
  const year = Number(m[4]);
  const hour = Number(m[5]);
  const minute = Number(m[6]);
  const second = m[7] === undefined ? 0 : Number(m[7]);
  if (hour > 23 || minute > 59 || second > 59) return null;

  let offset = 0;
  if (m[8] !== undefined) {
    const zh = Number(m[9]);
    const zm = Number(m[10]);
    if (zm > 59) return null;
    offset = (zh * 60 + zm) * (m[8] === "-" ? -1 : 1);
  }

  const utc = new Date(0);
  utc.setUTCFullYear(year, month, dayOfMonth);
  utc.setUTCHours(hour, minute, second, 0);
  if (
    utc.getUTCFullYear() !== year ||
    utc.getUTCMonth() !== month ||
    utc.getUTCDate() !== dayOfMonth
  ) {
    return null;
  }
  return new Date(utc.getTime() - offset * 60000);
}

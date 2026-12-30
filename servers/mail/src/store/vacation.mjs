// The stored shape of an out-of-office response (JMAP VacationResponse, RFC 8621 §8).
// Both stores keep exactly these fields; anything else is dropped.

export const VACATION_DEFAULT = Object.freeze({
  isEnabled: false,
  fromDate: null,
  toDate: null,
  subject: null,
  textBody: null,
  htmlBody: null,
});

export function pickVacation(v = {}) {
  const out = {};
  for (const key of Object.keys(VACATION_DEFAULT)) out[key] = v[key] ?? VACATION_DEFAULT[key];
  out.isEnabled = out.isEnabled === true;
  return out;
}

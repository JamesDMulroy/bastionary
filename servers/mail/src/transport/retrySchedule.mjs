const MINUTE_MS = 60 * 1000;
const DAY_MS = 24 * 60 * MINUTE_MS;

export const RETRY_MINUTES = [5, 15, 30, 60, 120, 240, 480, 720, 1440, 1440];

export function bounceDeadline(firstQueuedAt, days = 5) {
  return firstQueuedAt + days * DAY_MS;
}

export function nextRetryAt(firstQueuedAt, attemptsDone, now) {
  if (!Number.isInteger(attemptsDone) || attemptsDone < 0) return null;
  if (attemptsDone >= RETRY_MINUTES.length) return null;
  const at = now + RETRY_MINUTES[attemptsDone] * MINUTE_MS;
  if (at > bounceDeadline(firstQueuedAt)) return null;
  return at;
}

export function isPermanentFailure(smtpCode) {
  return Number.isInteger(smtpCode) && smtpCode >= 500 && smtpCode <= 599;
}

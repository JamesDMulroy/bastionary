// Snooze wake-up. The web client snoozes a message by taking it out of the
// inbox and tagging it `$snoozed` plus `$snooze-until-<iso>` (colons and dots
// written as dashes). This sweep puts each due message back in the inbox,
// marks it unread, and drops both keywords.

const UNTIL = /^\$snooze-until-(\d{4}-\d{2}-\d{2})t(\d{2})-(\d{2})-(\d{2})(?:-(\d{1,3}))?z$/i;

/** Wake time in ms for a `$snooze-until-…` keyword, or null. */
export function parseSnoozeUntil(keyword) {
  const m = UNTIL.exec(keyword ?? "");
  if (!m) return null;
  const ms = Date.parse(`${m[1]}T${m[2]}:${m[3]}:${m[4]}.${(m[5] ?? "0").padEnd(3, "0")}Z`);
  return Number.isNaN(ms) ? null : ms;
}

/** Wake every due snoozed message in one account. Returns how many woke. */
export function wakeAccount(store, accountId, now = Date.now()) {
  const inbox = store.mailboxByRole(accountId, "inbox");
  if (!inbox) return 0;
  const { ids } = store.queryEmailIds(accountId, { filter: { hasKeyword: "$snoozed" } });
  const tx = (fn) => (typeof store.transaction === "function" ? store.transaction(fn) : fn());
  let woke = 0;
  for (const email of store.getEmails(accountId, ids)) {
    const untils = email.keywords.map(parseSnoozeUntil).filter((t) => t !== null);
    // A snooze with no readable wake time wakes at once, so mail never vanishes.
    if (untils.length > 0 && Math.min(...untils) > now) continue;
    tx(() => {
      store.setEmailKeywords(accountId, email.id, email.keywords.filter(
        (k) => k !== "$snoozed" && k !== "$seen" && parseSnoozeUntil(k) === null,
      ));
      if (!email.mailboxIds.includes(inbox.id)) {
        store.setEmailMailboxes(accountId, email.id, [...email.mailboxIds, inbox.id]);
      }
    });
    woke++;
  }
  return woke;
}

/** Wake due snoozed messages in every account. */
export function wakeSnoozed(store, now = Date.now()) {
  let woke = 0;
  for (const accountId of store.listAccountIds()) woke += wakeAccount(store, accountId, now);
  return woke;
}

import test from "node:test";
import assert from "node:assert/strict";
import { createMemoryStore } from "../store/memoryStore.mjs";
import { createSqliteStore } from "../store/sqliteStore.mjs";
import { parseSnoozeUntil, wakeSnoozed } from "./snoozeWake.mjs";

const NOW = Date.UTC(2026, 11, 31, 9, 0, 0);
// What the web client writes: the ISO time with colons and dots as dashes.
const kw = (ms) => `$snooze-until-${new Date(ms).toISOString().replace(/[:.]/g, "-")}`;

test("parses the keyword the web client writes", () => {
  assert.equal(parseSnoozeUntil(kw(NOW)), NOW);
  assert.equal(parseSnoozeUntil(kw(NOW).toLowerCase()), NOW);
  assert.equal(parseSnoozeUntil("$snooze-until-2026-12-31T09-00-00Z"), NOW);
  assert.equal(parseSnoozeUntil("$snoozed"), null);
  assert.equal(parseSnoozeUntil("$snooze-until-garbage"), null);
});

for (const [name, make] of [["memory", () => createMemoryStore()], ["sqlite", () => createSqliteStore(":memory:")]]) {
  test(`${name}: due mail returns to the inbox unread; later mail stays snoozed`, () => {
    const store = make();
    const acct = store.createAccount({ email: "me@example.net" });
    const inbox = store.createMailbox(acct.id, { name: "Inbox", role: "inbox" });
    const archive = store.createMailbox(acct.id, { name: "Archive", role: "archive" });
    const due = store.createEmail(acct.id, {
      mailboxIds: [archive.id], keywords: ["$snoozed", "$seen", "$flagged", kw(NOW - 1000)], subject: "due",
    });
    const later = store.createEmail(acct.id, {
      mailboxIds: [archive.id], keywords: ["$snoozed", kw(NOW + 3_600_000)], subject: "later",
    });
    const plain = store.createEmail(acct.id, { mailboxIds: [archive.id], keywords: ["$seen"], subject: "plain" });

    assert.equal(wakeSnoozed(store, NOW), 1);
    const [d, l, p] = store.getEmails(acct.id, [due.id, later.id, plain.id]);
    assert.deepEqual(d.keywords, ["$flagged"]);
    assert.deepEqual([...d.mailboxIds].sort(), [archive.id, inbox.id].sort());
    assert.ok(l.keywords.includes("$snoozed"));
    assert.deepEqual(l.mailboxIds, [archive.id]);
    assert.deepEqual(p.keywords, ["$seen"]);
    assert.equal(wakeSnoozed(store, NOW), 0, "a second sweep does nothing");
    assert.equal(wakeSnoozed(store, NOW + 3_600_000), 1, "later mail wakes on time");
  });

  test(`${name}: a snooze with no readable time wakes at once`, () => {
    const store = make();
    const acct = store.createAccount({ email: "me@example.net" });
    const inbox = store.createMailbox(acct.id, { name: "Inbox", role: "inbox" });
    const e = store.createEmail(acct.id, { mailboxIds: [], keywords: ["$snoozed"], subject: "lost" });
    assert.equal(wakeSnoozed(store, NOW), 1);
    assert.deepEqual(store.getEmails(acct.id, [e.id])[0].mailboxIds, [inbox.id]);
  });
}

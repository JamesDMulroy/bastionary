import type { Email } from "@bastionary-mail/core";
import { describe, expect, it } from "vitest";
import {
  isReservedLabel,
  isStarred,
  isUnread,
  messageLabels,
  viewQueryFilter,
} from "@/lib/mail/labels";
import { snoozeChoices, snoozedUntil } from "@/lib/mail/snooze";

const email = (keywords: Record<string, boolean>) => ({ keywords }) as unknown as Email;

describe("labels and flags", () => {
  it("reads JMAP keywords for star and unread", () => {
    expect(isStarred(email({ $flagged: true }))).toBe(true);
    expect(isStarred(email({}))).toBe(false);
    expect(isUnread(email({}))).toBe(true);
    expect(isUnread(email({ $seen: true }))).toBe(false);
  });

  it("never shows system keywords as labels", () => {
    const msg = email({
      $seen: true,
      $flagged: true,
      $snoozed: true,
      "$snooze-until-2027-01-01t08-00-00-000z": true,
      $work: true,
      $receipts: true,
    });
    expect(messageLabels(msg)).toEqual(["receipts", "work"]);
  });

  it("refuses label names that are system keywords", () => {
    expect(isReservedLabel("Seen")).toBe(true);
    expect(isReservedLabel("flagged")).toBe(true);
    expect(isReservedLabel("snooze-until-x")).toBe(true);
    expect(isReservedLabel("work")).toBe(false);
  });

  it("maps sidebar ids to query filters", () => {
    expect(viewQueryFilter("starred")).toEqual({ hasKeyword: "$flagged" });
    expect(viewQueryFilter("snoozed")).toEqual({ hasKeyword: "$snoozed" });
    expect(viewQueryFilter("mb-9f2")).toEqual({ inMailbox: "mb-9f2" });
    expect(viewQueryFilter("toString")).toEqual({ inMailbox: "toString" });
  });
});

describe("snooze choices", () => {
  it("offers later today, tomorrow, weekend and next week on a Tuesday morning", () => {
    const now = new Date(2026, 11, 29, 9, 30); // Tue 29 Dec 2026, 09:30 local
    const got = snoozeChoices(now);
    expect(got.map((c) => c.id)).toEqual(["later", "tomorrow", "weekend", "nextweek"]);
    expect(got[0].at).toEqual(new Date(2026, 11, 29, 12, 0));
    expect(got[1].at).toEqual(new Date(2026, 11, 30, 8, 0));
    expect(got[2].at).toEqual(new Date(2027, 0, 2, 8, 0)); // Saturday
    expect(got[3].at).toEqual(new Date(2027, 0, 4, 8, 0)); // Monday
  });

  it("drops later today in the evening and weekend on a Saturday", () => {
    const now = new Date(2027, 0, 2, 20, 0); // Saturday 20:00
    const got = snoozeChoices(now);
    expect(got.map((c) => c.id)).toEqual(["tomorrow", "nextweek"]);
    expect(got[1].at).toEqual(new Date(2027, 0, 4, 8, 0));
  });

  it("every choice is in the future", () => {
    for (let h = 0; h < 24; h++) {
      const now = new Date(2026, 11, 31, h, 59);
      for (const c of snoozeChoices(now)) expect(c.at.getTime()).toBeGreaterThan(now.getTime());
    }
  });

  it("reads the stored wake time", () => {
    expect(snoozedUntil({ "$snooze-until-2027-01-04t08-00-00-000z": true })?.toISOString()).toBe(
      "2027-01-04T08:00:00.000Z",
    );
    expect(snoozedUntil({ $snoozed: true })).toBeNull();
    expect(snoozedUntil(undefined)).toBeNull();
  });
});

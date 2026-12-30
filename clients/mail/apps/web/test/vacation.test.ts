import { describe, expect, it } from "vitest";
// The real JMAP handlers and store from servers/mail, so the client is checked
// against what the mail server actually answers.
import { dispatch } from "../../../../../servers/mail/src/jmap/dispatch.mjs";
import { createVacationResponseHandlers } from "../../../../../servers/mail/src/jmap/methods/vacationResponse.mjs";
import { createMemoryStore } from "../../../../../servers/mail/src/store/memoryStore.mjs";
import {
  getVacation,
  setVacation,
  toLocalInput,
  toUtcDate,
  validateVacation,
  VacationError,
  type VacationInvoker,
} from "../src/lib/mail/vacation";

function server(): VacationInvoker {
  const store = createMemoryStore();
  const account = store.createAccount({ id: "acct-alice", email: "alice@mail.example.net" });
  const handlers = createVacationResponseHandlers(store);
  return {
    invoke: (methodCalls) =>
      dispatch({ methodCalls }, handlers, { accountId: account.id }) as ReturnType<VacationInvoker["invoke"]>,
  };
}

describe("vacation response client", () => {
  it("reads the default (off) response", async () => {
    const v = await getVacation(server());
    expect(v).toEqual({
      isEnabled: false,
      fromDate: null,
      toDate: null,
      subject: null,
      textBody: null,
      htmlBody: null,
    });
  });

  it("saves a response and reads it back", async () => {
    const s = server();
    const saved = await setVacation(s, {
      isEnabled: true,
      subject: "Away",
      textBody: "Back on Monday.",
      fromDate: "2026-12-30T09:00:00Z",
      toDate: "2027-01-04T09:00:00Z",
    });
    expect(saved.isEnabled).toBe(true);
    expect(saved.subject).toBe("Away");
    expect(await getVacation(s)).toEqual(saved);
  });

  it("raises the server's error for invalid values", async () => {
    const s = server();
    await expect(setVacation(s, { fromDate: "next week" as unknown as string })).rejects.toBeInstanceOf(
      VacationError,
    );
    await expect(setVacation(s, { fromDate: "next week" as unknown as string })).rejects.toMatchObject({
      type: "invalidProperties",
    });
  });

  it("raises a method-level error", async () => {
    const failing: VacationInvoker = {
      invoke: async () => ({ methodResponses: [["error", { type: "accountNotFound" }, "v0"]] }),
    };
    await expect(getVacation(failing)).rejects.toMatchObject({ type: "accountNotFound" });
  });
});

describe("date conversion", () => {
  it("turns a local date-time input into a UTC date without milliseconds", () => {
    const local = "2026-12-30T09:30";
    const utc = toUtcDate(local);
    expect(utc).toMatch(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/);
    expect(Date.parse(utc as string)).toBe(new Date(local).getTime());
    expect(toLocalInput(utc)).toBe(local);
  });

  it("treats empty or invalid input as no date", () => {
    expect(toUtcDate("")).toBeNull();
    expect(toUtcDate("not a date")).toBeNull();
    expect(toLocalInput(null)).toBe("");
  });
});

describe("validateVacation", () => {
  const base = { isEnabled: true, fromDate: null, toDate: null, subject: null, textBody: "Away", htmlBody: null };

  it("accepts a plain enabled response", () => {
    expect(validateVacation(base)).toBeNull();
  });

  it("needs a message when switched on", () => {
    expect(validateVacation({ ...base, textBody: "  " })).toMatch(/message/i);
    expect(validateVacation({ ...base, isEnabled: false, textBody: null })).toBeNull();
  });

  it("needs the end after the start", () => {
    expect(
      validateVacation({ ...base, fromDate: "2027-01-04T09:00:00Z", toDate: "2026-12-30T09:00:00Z" }),
    ).toMatch(/end/i);
  });
});

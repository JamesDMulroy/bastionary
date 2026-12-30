import { jmapError } from "./dispatch.mjs";
import { MailboxInvariantError } from "../store/errors.mjs";

// Map a store MailboxInvariantError reason to the JMAP SetError type used in
// notUpdated / notDestroyed. Defense-in-depth: the handler pre-checks these, so
// this only fires if a check is bypassed — it must never surface a raw Error.
export const INVARIANT_TO_SETERROR = {
  systemMailbox: { type: "forbidden", detail: "system mailbox" },
  mailboxHasChild: { type: "mailboxHasChild" },
  mailboxHasEmail: { type: "mailboxHasEmail" },
  duplicateName: { type: "invalidProperties", properties: ["name"], detail: "a sibling mailbox already has this name" },
  parentNotInAccount: { type: "invalidProperties", properties: ["parentId"], detail: "parent not found" },
};
export const setErrorFor = (err) =>
  err instanceof MailboxInvariantError && INVARIANT_TO_SETERROR[err.reason]
    ? INVARIANT_TO_SETERROR[err.reason]
    : null;

export const acctOf = (args, ctx) => {
  const authenticatedId = ctx?.accountId;
  // args.accountId is attacker-controlled JMAP input. It may select only the
  // account already bound to the bearer token; otherwise a token for account A
  // could read/write account B by naming B in a method call.
  if (authenticatedId && args?.accountId != null && args.accountId !== authenticatedId) {
    throw jmapError("accountNotFound");
  }
  const id = authenticatedId ?? args?.accountId;
  if (!id) throw jmapError("accountNotFound");
  return id;
};

// epoch ms -> RFC 8621 UTCDate string (or null). new Date(ms) is fine at runtime.
export const toIso = (ms) => (typeof ms === "number" && Number.isFinite(ms) ? new Date(ms).toISOString() : null);
// client ISO date -> epoch ms for the numeric query core (undefined passes through).
export const toEpoch = (iso) => (iso === undefined ? undefined : Date.parse(iso));

export const listMap = (arr) => Object.fromEntries((arr ?? []).map((k) => [k, true]));

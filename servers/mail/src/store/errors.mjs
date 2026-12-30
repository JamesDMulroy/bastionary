// Typed errors the store raises when a caller would violate a mailbox invariant.
// The store enforces these regardless of caller (handler OR a raw call), so bad
// state can never be created. Handlers catch this and map `.reason` to the
// appropriate JMAP SetError type. Kept in one place so memoryStore + sqliteStore
// (the shared contract) and the handler all agree on the reason codes.
export class MailboxInvariantError extends Error {
  constructor(reason, message) {
    super(message ?? reason);
    this.name = "MailboxInvariantError";
    this.reason = reason; // "systemMailbox" | "mailboxHasChild" | "mailboxHasEmail" | "duplicateName" | "parentNotInAccount"
  }
}

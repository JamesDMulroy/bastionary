// Bastionary Mail server — JMAP Session resource (RFC 8620 §2).

export const JMAP_CORE = "urn:ietf:params:jmap:core";
export const JMAP_MAIL = "urn:ietf:params:jmap:mail";
export const JMAP_SUBMISSION = "urn:ietf:params:jmap:submission";
export const JMAP_CALENDARS = "urn:ietf:params:jmap:calendars";
export const JMAP_VACATION = "urn:ietf:params:jmap:vacationresponse";
// Vendor extension: forwarding to a destination that has confirmed a mailed code.
export const JMAP_FORWARDING = "urn:bastionary:params:jmap:forwarding";
export const API_PATH = "/jmap/api";
export const MAX_BODY_BYTES = 50 * 1024 * 1024; // 50 MiB request cap
export const MAX_CALLS_IN_REQUEST = 64; // enforced by server.mjs before dispatch

export function sessionDoc(store, accountId, base, { submission = false } = {}) {
  const account = store.getAccount(accountId);
  const coreCapability = {
    maxSizeUpload: MAX_BODY_BYTES,
    maxConcurrentUpload: 4,
    maxSizeRequest: MAX_BODY_BYTES,
    maxConcurrentRequests: 8,
    maxCallsInRequest: MAX_CALLS_IN_REQUEST,
    maxObjectsInGet: 1000,
    maxObjectsInSet: 1000,
    collationAlgorithms: ["i;ascii-casemap"],
  };
  return {
    username: account?.email ?? accountId,
    apiUrl: `${base}${API_PATH}`,
    downloadUrl: `${base}/jmap/download/{accountId}/{blobId}/{name}`,
    uploadUrl: `${base}/jmap/upload/{accountId}`,
    eventSourceUrl: `${base}/jmap/eventsource?types={types}&closeafter={closeafter}&ping={ping}`,
    state: store.stateOf(accountId, "Session"),
    capabilities: {
      [JMAP_CORE]: coreCapability,
      [JMAP_MAIL]: {
        maxMailboxesPerEmail: null,
        maxMailboxDepth: null,
        maxSizeMailboxName: 255,
        maxSizeAttachmentsPerEmail: MAX_BODY_BYTES,
        emailQuerySortOptions: ["receivedAt", "sentAt", "size", "subject"],
        mayCreateTopLevelMailbox: true,
      },
      // Advertised only when an outbound transport is wired — otherwise the client
      // would offer send against a server that can't deliver.
      ...(submission ? { [JMAP_SUBMISSION]: { maxDelayedSend: 0, submissionExtensions: {} } } : {}),
      [JMAP_CALENDARS]: {},
      [JMAP_VACATION]: {},
      [JMAP_FORWARDING]: {},
    },
    accounts: {
      [accountId]: {
        name: account?.email ?? accountId,
        isPersonal: true,
        isReadOnly: false,
        accountCapabilities: {
          [JMAP_CORE]: coreCapability,
          [JMAP_MAIL]: {},
          ...(submission ? { [JMAP_SUBMISSION]: {} } : {}),
          [JMAP_CALENDARS]: {},
          [JMAP_VACATION]: {},
          [JMAP_FORWARDING]: {},
        },
      },
    },
    primaryAccounts: {
      [JMAP_CORE]: accountId,
      [JMAP_MAIL]: accountId,
      ...(submission ? { [JMAP_SUBMISSION]: accountId } : {}),
      [JMAP_CALENDARS]: accountId,
      [JMAP_VACATION]: accountId,
      [JMAP_FORWARDING]: accountId,
    },
  };
}

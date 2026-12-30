import { describe, expect, it, vi } from "vitest";
import {
  JMAPClient,
  type JMAPInvocation,
  JMAPPushClient,
  type JMAPResponse,
  type JMAPSession,
  buildAuthorizationHeader,
  discoverSession,
  getPrimaryAccount,
  refreshSession,
} from "../src/index.js";

const sessionFixture: JMAPSession = {
  username: "test@example.com",
  apiUrl: "https://mail.example.com/jmap/api/",
  downloadUrl:
    "https://mail.example.com/jmap/download/{accountId}/{blobId}/{name}?accept={type}",
  uploadUrl: "https://mail.example.com/jmap/upload/{accountId}/",
  eventSourceUrl:
    "https://mail.example.com/jmap/eventsource/?types={types}&closeafter={closeafter}&ping={ping}&lastEventId={lastEventId}",
  state: "session-state-1",
  capabilities: {
    "urn:ietf:params:jmap:core": {
      maxSizeUpload: 50000000,
      maxConcurrentUpload: 4,
      maxSizeRequest: 5000000,
      maxConcurrentRequests: 4,
      maxCallsInRequest: 16,
      maxObjectsInGet: 500,
      maxObjectsInSet: 500,
      collationAlgorithms: ["i;unicode-casemap"],
    },
    "urn:ietf:params:jmap:mail": {},
    "urn:ietf:params:jmap:submission": {},
  },
  accounts: {
    "acc-mail": {
      name: "Primary Mail",
      isPersonal: true,
      isReadOnly: false,
      accountCapabilities: {
        "urn:ietf:params:jmap:mail": {},
        "urn:ietf:params:jmap:submission": {},
      },
    },
  },
  primaryAccounts: {
    "urn:ietf:params:jmap:mail": "acc-mail",
    "urn:ietf:params:jmap:submission": "acc-mail",
  },
  sessionUrl: "https://mail.example.com/.well-known/jmap",
};

function jsonResponse(payload: unknown, init: ResponseInit = {}): Response {
  return new Response(JSON.stringify(payload), {
    status: init.status ?? 200,
    headers: {
      "Content-Type": "application/json",
      ...(init.headers ?? {}),
    },
  });
}

function tuple(methodName: string, args: Record<string, unknown>, callId: string): JMAPInvocation {
  return [methodName, args, callId];
}

describe("session helpers", () => {
  it("discovers and refreshes the JMAP session with a supplied auth header", async () => {
    const fetchImpl = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(jsonResponse(sessionFixture))
      .mockResolvedValueOnce(jsonResponse({ ...sessionFixture, state: "session-state-2" }));

    const discovered = await discoverSession("mail.example.com", {
      authHeader: "Bearer test-token",
      fetchImpl,
    });
    expect(discovered.apiUrl).toBe(sessionFixture.apiUrl);
    expect(fetchImpl.mock.calls[0]?.[0]).toBe("https://mail.example.com/.well-known/jmap");
    expect(new Headers(fetchImpl.mock.calls[0]?.[1]?.headers).get("Authorization")).toBe(
      "Bearer test-token",
    );

    const refreshed = await refreshSession(discovered, {
      authHeader: "Bearer test-token",
      fetchImpl,
    });
    expect(refreshed.state).toBe("session-state-2");

    const primary = getPrimaryAccount(discovered);
    expect(primary.accountId).toBe("acc-mail");
  });

  it("builds a basic auth header", () => {
    expect(
      buildAuthorizationHeader({
        type: "basic",
        username: "test@example.com",
        password: "hunter2",
      }),
    ).toMatch(/^Basic /);
  });
});

describe("JMAPClient mocked method coverage", () => {
  it("exercises every JMAPClient helper against realistic fixtures", async () => {
    const fetchImpl = vi.fn<typeof fetch>(async (_input, init) => {
      const body = JSON.parse(String(init?.body)) as { methodCalls: JMAPInvocation[] };
      const request = body.methodCalls[0];
      const methodName = request?.[0];
      const callId = request?.[2] ?? "call";

      let response: JMAPResponse;
      switch (methodName) {
        case "Mailbox/get":
          response = {
            methodResponses: [
              tuple(
                "Mailbox/get",
                {
                  accountId: "acc-mail",
                  state: "mbx-state-1",
                  list: [
                    {
                      id: "mbx-inbox",
                      name: "Inbox",
                      parentId: null,
                      role: "inbox",
                      sortOrder: 10,
                      totalEmails: 100,
                      unreadEmails: 3,
                      totalThreads: 80,
                      unreadThreads: 2,
                      isSubscribed: true,
                      myRights: {
                        mayReadItems: true,
                        mayAddItems: true,
                        mayRemoveItems: true,
                        maySetSeen: true,
                        maySetKeywords: true,
                        mayCreateChild: true,
                        mayRename: true,
                        mayDelete: false,
                        maySubmit: true,
                      },
                    },
                  ],
                  notFound: [],
                },
                callId,
              ),
            ],
          };
          break;
        case "Mailbox/query":
          response = {
            methodResponses: [
              tuple(
                "Mailbox/query",
                {
                  accountId: "acc-mail",
                  queryState: "mbx-query-state-1",
                  canCalculateChanges: false,
                  position: 0,
                  ids: ["mbx-inbox", "mbx-archive"],
                  total: 2,
                },
                callId,
              ),
            ],
          };
          break;
        case "Email/query":
          response = {
            methodResponses: [
              tuple(
                "Email/query",
                {
                  accountId: "acc-mail",
                  queryState: "email-query-state-1",
                  canCalculateChanges: true,
                  position: 0,
                  ids: ["email-1", "email-2"],
                  total: 2,
                },
                callId,
              ),
            ],
          };
          break;
        case "Email/get":
          response = {
            methodResponses: [
              tuple(
                "Email/get",
                {
                  accountId: "acc-mail",
                  state: "email-state-1",
                  list: [
                    {
                      id: "email-1",
                      blobId: "blob-1",
                      threadId: "thread-1",
                      mailboxIds: { "mbx-inbox": true },
                      keywords: { $seen: true },
                      size: 1234,
                      receivedAt: "2026-04-30T10:00:00Z",
                      messageId: ["<message-1@mail.example.com>"],
                      inReplyTo: null,
                      references: null,
                      sender: [{ name: "Alice", email: "alice@example.com" }],
                      from: [{ name: "Alice", email: "alice@example.com" }],
                      to: [{ name: "TestUser", email: "test@example.com" }],
                      cc: null,
                      bcc: null,
                      replyTo: null,
                      subject: "Status update",
                      sentAt: "2026-04-30T09:59:00Z",
                      preview: "Status update preview",
                      hasAttachment: false,
                      bodyStructure: {
                        partId: "1",
                        blobId: null,
                        size: 42,
                        headers: [{ name: "Content-Type", value: "text/plain; charset=utf-8" }],
                        name: null,
                        type: "text/plain",
                        charset: "utf-8",
                        disposition: null,
                        cid: null,
                        language: null,
                        location: null,
                        subParts: null,
                      },
                      textBody: [
                        {
                          partId: "1",
                          blobId: null,
                          size: 42,
                          headers: null,
                          name: null,
                          type: "text/plain",
                          charset: "utf-8",
                          disposition: null,
                          cid: null,
                          language: null,
                          location: null,
                          subParts: null,
                        },
                      ],
                      htmlBody: null,
                      attachments: null,
                      bodyValues: {
                        "1": {
                          value: "The mail body",
                          isEncodingProblem: false,
                          isTruncated: false,
                        },
                      },
                    },
                  ],
                  notFound: [],
                },
                callId,
              ),
            ],
          };
          break;
        case "Email/set":
          response = {
            methodResponses: [
              tuple(
                "Email/set",
                {
                  accountId: "acc-mail",
                  oldState: "email-state-1",
                  newState: "email-state-2",
                  created: {
                    draft1: {
                      id: "email-created-1",
                      blobId: "blob-created-1",
                      threadId: "thread-2",
                      mailboxIds: { "mbx-drafts": true },
                      keywords: {},
                      size: 100,
                      receivedAt: "2026-04-30T10:05:00Z",
                      messageId: ["<draft-1@mail.example.com>"],
                      inReplyTo: null,
                      references: null,
                      sender: null,
                      from: [{ name: "TestUser", email: "test@example.com" }],
                      to: [{ name: "Alice", email: "alice@example.com" }],
                      cc: null,
                      bcc: null,
                      replyTo: null,
                      subject: "Draft reply",
                      sentAt: null,
                      preview: "Draft preview",
                      hasAttachment: false,
                      bodyStructure: null,
                      textBody: null,
                      htmlBody: null,
                      attachments: null,
                      bodyValues: {},
                    },
                  },
                },
                callId,
              ),
            ],
          };
          break;
        case "Thread/get":
          response = {
            methodResponses: [
              tuple(
                "Thread/get",
                {
                  accountId: "acc-mail",
                  state: "thread-state-1",
                  list: [{ id: "thread-1", emailIds: ["email-1", "email-2"] }],
                  notFound: [],
                },
                callId,
              ),
            ],
          };
          break;
        case "Identity/get":
          response = {
            methodResponses: [
              tuple(
                "Identity/get",
                {
                  accountId: "acc-mail",
                  state: "identity-state-1",
                  list: [
                    {
                      id: "identity-1",
                      name: "TestUser",
                      email: "test@example.com",
                      replyTo: null,
                      bcc: null,
                      textSignature: "Sent from Bastionary Mail",
                      htmlSignature: "<p>Sent from Bastionary Mail</p>",
                      mayDelete: false,
                    },
                  ],
                  notFound: [],
                },
                callId,
              ),
            ],
          };
          break;
        case "EmailSubmission/set":
          response = {
            methodResponses: [
              tuple(
                "EmailSubmission/set",
                {
                  accountId: "acc-mail",
                  oldState: "submission-state-1",
                  newState: "submission-state-2",
                  created: {
                    submission1: {
                      id: "submission-created-1",
                      identityId: "identity-1",
                      emailId: "email-created-1",
                      threadId: "thread-2",
                      envelope: {
                        mailFrom: { email: "test@example.com" },
                        rcptTo: [{ email: "alice@example.com" }],
                      },
                      sendAt: "2026-04-30T10:06:00Z",
                      undoStatus: "final",
                    },
                  },
                },
                callId,
              ),
            ],
          };
          break;
        case "EmailSubmission/get":
          response = {
            methodResponses: [
              tuple(
                "EmailSubmission/get",
                {
                  accountId: "acc-mail",
                  state: "submission-state-2",
                  list: [
                    {
                      id: "submission-created-1",
                      identityId: "identity-1",
                      emailId: "email-created-1",
                      threadId: "thread-2",
                      envelope: {
                        mailFrom: { email: "test@example.com" },
                        rcptTo: [{ email: "alice@example.com" }],
                      },
                      deliveryStatus: {
                        "alice@example.com": {
                          smtpReply: "250 2.0.0 OK",
                          delivered: "yes",
                        },
                      },
                    },
                  ],
                  notFound: [],
                },
                callId,
              ),
            ],
          };
          break;
        default:
          throw new Error(`Unhandled method ${methodName}`);
      }

      return jsonResponse(response);
    });

    const client = new JMAPClient(sessionFixture, fetchImpl, {
      auth: { type: "bearer", token: "test-token" },
    });

    const mailboxGet = await client.mailboxGet();
    expect(mailboxGet.list[0]?.role).toBe("inbox");

    const mailboxQuery = await client.mailboxQuery({
      filter: { isSubscribed: true },
      limit: 10,
    });
    expect(mailboxQuery.ids).toEqual(["mbx-inbox", "mbx-archive"]);

    const emailQuery = await client.emailQuery({
      filter: { inMailbox: "mbx-inbox", text: "status" },
      sort: [{ property: "receivedAt", isAscending: false }],
      limit: 25,
      anchor: "email-1",
      anchorOffset: 0,
    });
    expect(emailQuery.total).toBe(2);

    const emailGet = await client.emailGet({
      ids: ["email-1"],
      properties: ["id", "subject", "threadId"],
      bodyProperties: ["partId", "type"],
      fetchTextBodyValues: true,
    });
    expect(emailGet.list[0]?.subject).toBe("Status update");

    const emailSet = await client.emailSet({
      create: {
        draft1: {
          mailboxIds: { "mbx-drafts": true },
          from: [{ name: "TestUser", email: "test@example.com" }],
          to: [{ name: "Alice", email: "alice@example.com" }],
          subject: "Draft reply",
          bodyValues: {
            text: { value: "Reply body" },
          },
        },
      },
    });
    expect(emailSet.created?.draft1?.id).toBe("email-created-1");

    const threadGet = await client.threadGet({ ids: ["thread-1"] });
    expect(threadGet.list[0]?.emailIds).toHaveLength(2);

    const identityGet = await client.identityGet();
    expect(identityGet.list[0]?.email).toBe("test@example.com");

    const submissionSet = await client.emailSubmissionSet({
      create: {
        submission1: {
          identityId: "identity-1",
          emailId: "email-created-1",
          envelope: {
            mailFrom: { email: "test@example.com" },
            rcptTo: [{ email: "alice@example.com" }],
          },
        },
      },
    });
    expect(submissionSet.created?.submission1?.id).toBe("submission-created-1");

    const submissionGet = await client.emailSubmissionGet({ ids: ["submission-created-1"] });
    expect(submissionGet.list[0]?.deliveryStatus?.["alice@example.com"]?.delivered).toBe("yes");

    expect(fetchImpl).toHaveBeenCalledTimes(9);
    expect(new Headers(fetchImpl.mock.calls[0]?.[1]?.headers).get("Authorization")).toBe(
      "Bearer test-token",
    );
  });
});

describe("JMAPPushClient", () => {
  it("parses SSE state changes for email, mailbox, thread, and delivery", async () => {
    const encoder = new TextEncoder();
    const stream = new ReadableStream<Uint8Array>({
      start(controller) {
        controller.enqueue(
          encoder.encode(
            [
              "id: event-1",
              "event: state",
              'data: {"changed":{"acc-mail":{"Mailbox":"mbx-state-2","Email":"email-state-2","Thread":"thread-state-2","EmailDelivery":"delivery-state-2"}}}',
              "",
            ].join("\n"),
          ),
        );
        controller.close();
      },
    });

    const fetchImpl = vi.fn<typeof fetch>().mockResolvedValue(
      new Response(stream, {
        status: 200,
        headers: { "Content-Type": "text/event-stream" },
      }),
    );

    const push = new JMAPPushClient(sessionFixture, {
      fetchImpl,
      authHeader: "Bearer push-token",
      initialReconnectDelayMs: 1,
      maxReconnectDelayMs: 1,
    });

    const emailState = vi.fn();
    const mailboxState = vi.fn();
    const threadState = vi.fn();
    const deliveryState = vi.fn();

    push.on("emailState", (event) => {
      emailState(event);
      push.stop();
    });
    push.on("mailboxState", mailboxState);
    push.on("threadState", threadState);
    push.on("emailDeliveryState", deliveryState);
    push.start();

    await new Promise((resolve) => setTimeout(resolve, 10));

    expect(fetchImpl).toHaveBeenCalledTimes(1);
    expect(emailState).toHaveBeenCalledWith(
      expect.objectContaining({ accountId: "acc-mail", state: "email-state-2" }),
    );
    expect(mailboxState).toHaveBeenCalledWith(
      expect.objectContaining({ accountId: "acc-mail", state: "mbx-state-2" }),
    );
    expect(threadState).toHaveBeenCalledWith(
      expect.objectContaining({ accountId: "acc-mail", state: "thread-state-2" }),
    );
    expect(deliveryState).toHaveBeenCalledWith(
      expect.objectContaining({ accountId: "acc-mail", state: "delivery-state-2" }),
    );
  });
});

const env =
  (
    globalThis as typeof globalThis & {
      process?: { env?: Record<string, string | undefined> };
    }
  ).process?.env ?? {};

const skipLive = env.BM_SKIP_LIVE === "1" || !env.BM_JMAP_AUTH_HEADER;

describe.skipIf(skipLive)("live mail.example.com smoke", () => {
  it("discovers the live session and exercises mailbox and email queries", async () => {
    const session = await discoverSession("mail.example.com", {
      authHeader: env.BM_JMAP_AUTH_HEADER,
    });
    const client = new JMAPClient(session, fetch, {
      authHeader: env.BM_JMAP_AUTH_HEADER,
    });

    const mailboxResult = await client.mailboxGet();
    expect(mailboxResult.list.length).toBeGreaterThan(0);

    const queryResult = await client.emailQuery({ limit: 1 });
    expect(Array.isArray(queryResult.ids)).toBe(true);
  });
});

describe("Email/changes delta-sync", () => {
  it("requests changes since a state and returns the delta", async () => {
    const fetchImpl = vi.fn<typeof fetch>(async (_input, init) => {
      const body = JSON.parse(String(init?.body)) as { methodCalls: JMAPInvocation[] };
      const request = body.methodCalls[0];
      const callId = request?.[2] ?? "call";
      const sentArgs = (request?.[1] ?? {}) as Record<string, unknown>;
      expect(request?.[0]).toBe("Email/changes");
      expect(sentArgs.sinceState).toBe("state-aaa");
      expect(sentArgs.maxChanges).toBe(50);
      return jsonResponse({
        methodResponses: [
          tuple(
            "Email/changes",
            {
              accountId: "acc-mail",
              oldState: "state-aaa",
              newState: "state-bbb",
              hasMoreChanges: false,
              created: ["email-9"],
              updated: ["email-3"],
              destroyed: ["email-1"],
            },
            callId,
          ),
        ],
      });
    });

    const client = new JMAPClient(sessionFixture, fetchImpl, {
      auth: { type: "bearer", token: "test-token" },
    });

    const changes = await client.emailChanges({
      sinceState: "state-aaa",
      maxChanges: 50,
    });

    expect(changes.newState).toBe("state-bbb");
    expect(changes.hasMoreChanges).toBe(false);
    expect(changes.created).toEqual(["email-9"]);
    expect(changes.updated).toEqual(["email-3"]);
    expect(changes.destroyed).toEqual(["email-1"]);
    expect(fetchImpl).toHaveBeenCalledTimes(1);
  });
});

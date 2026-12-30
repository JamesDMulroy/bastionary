import {
  JMAPClient,
  type JMAPInvocation,
  type JMAPResponse,
  type JMAPSession,
  buildAuthorizeUrl,
  getPrimaryAccount,
} from "@bastionary-mail/core";
import { describe, expect, it, vi } from "vitest";

const session: JMAPSession = {
  username: "test@example.com",
  apiUrl: "https://mail.example.com/jmap/api/",
  downloadUrl:
    "https://mail.example.com/jmap/download/{accountId}/{blobId}/{name}?accept={type}",
  uploadUrl: "https://mail.example.com/jmap/upload/{accountId}/",
  eventSourceUrl: "https://mail.example.com/jmap/eventsource/",
  state: "session-1",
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

function jsonResponse(payload: unknown): Response {
  return new Response(JSON.stringify(payload), {
    status: 200,
    headers: {
      "Content-Type": "application/json",
    },
  });
}

function tuple(name: string, args: Record<string, unknown>, callId: string): JMAPInvocation {
  return [name, args, callId];
}

describe("web smoke: login then mailbox then read", () => {
  it("step 1: login builds a valid OIDC authorize URL", () => {
    const url = new URL(
      buildAuthorizeUrl({
        authorizationEndpoint: "https://auth.example.com/authorize",
        clientId: "bm-web",
        redirectUri: "https://mail.example.com/api/auth/callback",
        scope: "openid profile email",
        state: "st-1",
        nonce: "nc-1",
        codeChallenge: "cc-1",
      }),
    );
    expect(url.origin + url.pathname).toBe("https://auth.example.com/authorize");
    expect(url.searchParams.get("client_id")).toBe("bm-web");
    expect(url.searchParams.get("response_type")).toBe("code");
    expect(url.searchParams.get("code_challenge")).toBe("cc-1");
    expect(url.searchParams.get("state")).toBe("st-1");
  });

  it("step 2: mailbox list resolves the primary account inbox", async () => {
    const fetchImpl = vi.fn<typeof fetch>(async (_input, init) => {
      if (!init) return new Response();
      const body = JSON.parse(String(init.body)) as { methodCalls: JMAPInvocation[] };
      const request = body.methodCalls[0];
      const callId = request[2] ?? "call";
      if (request[0] !== "Mailbox/get") throw new Error(`unhandled ${request[0]}`);
      const response: JMAPResponse = {
        methodResponses: [
          tuple(
            "Mailbox/get",
            {
              accountId: "acc-mail",
              state: "mbx-1",
              list: [
                {
                  id: "mbx-inbox",
                  name: "Inbox",
                  parentId: null,
                  role: "inbox",
                  sortOrder: 10,
                  totalEmails: 2,
                  unreadEmails: 1,
                  totalThreads: 2,
                  unreadThreads: 1,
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
      return jsonResponse(response);
    });
    const primary = getPrimaryAccount(session);
    expect(primary.accountId).toBe("acc-mail");
    const client = new JMAPClient(session, fetchImpl, { auth: { type: "bearer", token: "tok" } });
    const mailboxes = await client.mailboxGet();
    expect(mailboxes.list).toHaveLength(1);
    expect(mailboxes.list[0]?.role).toBe("inbox");
    expect(mailboxes.list[0]?.name).toBe("Inbox");
  });

  it("step 3: open a mailbox and read a message", async () => {
    const fetchImpl = vi.fn<typeof fetch>(async (_input, init) => {
      if (!init) return new Response();
      const body = JSON.parse(String(init.body)) as { methodCalls: JMAPInvocation[] };
      const request = body.methodCalls[0];
      const callId = request[2] ?? "call";
      if (request[0] === "Email/query") {
        const response: JMAPResponse = {
          methodResponses: [
            tuple(
              "Email/query",
              {
                accountId: "acc-mail",
                queryState: "q-1",
                canCalculateChanges: true,
                position: 0,
                ids: ["email-1"],
                total: 1,
              },
              callId,
            ),
          ],
        };
        return jsonResponse(response);
      }
      if (request[0] === "Email/get") {
        const response: JMAPResponse = {
          methodResponses: [
            tuple(
              "Email/get",
              {
                accountId: "acc-mail",
                state: "e-1",
                list: [
                  {
                    id: "email-1",
                    blobId: "blob-1",
                    threadId: "thread-1",
                    mailboxIds: {
                      "mbx-inbox": true,
                    },
                    keywords: {
                      $seen: false,
                    },
                    size: 1234,
                    receivedAt: "2026-05-01T10:00:00Z",
                    messageId: ["<m1@mail.example.com>"],
                    inReplyTo: null,
                    references: null,
                    sender: [
                      {
                        name: "Alice",
                        email: "alice@example.com",
                      },
                    ],
                    from: [
                      {
                        name: "Alice",
                        email: "alice@example.com",
                      },
                    ],
                    to: [
                      {
                        name: "Test",
                        email: "test@example.com",
                      },
                    ],
                    cc: null,
                    bcc: null,
                    replyTo: null,
                    subject: "Welcome to Bastionary Mail",
                    sentAt: "2026-05-01T09:59:00Z",
                    preview: "Your inbox is ready",
                    hasAttachment: false,
                    bodyStructure: null,
                    textBody: [
                      {
                        partId: "1",
                        blobId: null,
                        size: 20,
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
                        value: "Hello from Bastionary",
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
        return jsonResponse(response);
      }
      throw new Error(`unhandled ${request[0]}`);
    });
    const client = new JMAPClient(session, fetchImpl, { auth: { type: "bearer", token: "tok" } });
    const query = await client.emailQuery({
      accountId: "acc-mail",
      filter: { inMailbox: "mbx-inbox" },
      sort: [{ property: "receivedAt", isAscending: false }],
      limit: 50,
      calculateTotal: true,
    });
    expect(query.ids).toEqual(["email-1"]);
    expect(query.total).toBe(1);
    const detail = await client.emailGet({
      accountId: "acc-mail",
      ids: query.ids,
      properties: ["id", "subject", "from", "preview", "textBody", "bodyValues", "keywords"],
      fetchTextBodyValues: true,
    });
    const message = detail.list[0];
    expect(message?.subject).toBe("Welcome to Bastionary Mail");
    expect(message?.from?.[0]?.email).toBe("alice@example.com");
    const partId = message?.textBody?.[0]?.partId;
    const messageBody = partId ? message?.bodyValues[partId]?.value : undefined;
    expect(messageBody).toBe("Hello from Bastionary");
    expect(fetchImpl).toHaveBeenCalledTimes(2);
  });
});

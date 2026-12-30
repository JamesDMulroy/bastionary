import { type JMAPAuth, buildAuthorizationHeader, getPrimaryAccount } from "./session";
import {
  type Email,
  type EmailQueryFilter,
  type EmailSetCreate,
  type EmailSubmission,
  type EmailSubmissionSetCreate,
  type Identity,
  type JMAPCapabilityUri,
  type JMAPChangesResponse,
  type JMAPError,
  type JMAPGetResponse,
  type JMAPInvocation,
  type JMAPQueryResponse,
  type JMAPQuerySort,
  type JMAPRequest,
  type JMAPResponse,
  type JMAPSession,
  type JMAPSetResponse,
  JMAP_CORE_CAPABILITY_URI,
  JMAP_MAIL_CAPABILITY_URI,
  JMAP_SUBMISSION_CAPABILITY_URI,
  type Mailbox,
  type MailboxQueryFilter,
  type Thread,
} from "./types";

type FetchLike = typeof fetch;

interface HttpErrorBody {
  type?: string;
  title?: string;
  status?: number;
  detail?: string;
  limit?: number;
}

export class JMAPClientError extends Error {
  readonly jmap: JMAPError;

  constructor(message: string, jmap: JMAPError) {
    super(message);
    this.name = "JMAPClientError";
    this.jmap = jmap;
  }
}

export interface JMAPClientOptions {
  fetchImpl?: FetchLike | undefined;
  auth?: JMAPAuth | undefined;
  authHeader?: string | undefined;
  using?: JMAPCapabilityUri[] | undefined;
  accountCapability?: JMAPCapabilityUri | undefined;
}

export interface MailboxGetOptions {
  accountId?: string;
  ids?: string[] | null;
  properties?: string[];
}

export interface MailboxQueryOptions {
  accountId?: string;
  filter?: MailboxQueryFilter;
  sort?: JMAPQuerySort[];
  position?: number;
  limit?: number;
  calculateTotal?: boolean;
}

export interface EmailQueryOptions {
  accountId?: string;
  filter?: EmailQueryFilter;
  sort?: JMAPQuerySort[];
  position?: number;
  limit?: number;
  anchor?: string;
  anchorOffset?: number;
  calculateTotal?: boolean;
}

export interface EmailGetOptions {
  accountId?: string;
  ids?: string[] | null;
  properties?: string[];
  bodyProperties?: string[];
  fetchTextBodyValues?: boolean;
  fetchHTMLBodyValues?: boolean;
  maxBodyValueBytes?: number;
}

export interface EmailSetOptions {
  accountId?: string;
  ifInState?: string;
  create?: Record<string, EmailSetCreate>;
  update?: Record<string, Record<string, unknown>>;
  destroy?: string[];
}

export interface ThreadGetOptions {
  accountId?: string;
  ids?: string[] | null;
}

export interface IdentityGetOptions {
  accountId?: string;
  ids?: string[] | null;
  properties?: string[];
}

export interface EmailSubmissionSetOptions {
  accountId?: string;
  ifInState?: string;
  create?: Record<string, EmailSubmissionSetCreate>;
  update?: Record<string, Record<string, unknown>>;
  destroy?: string[];
  onSuccessUpdateEmail?: Record<string, Record<string, unknown>>;
  onSuccessDestroyEmail?: string[];
}

export interface EmailSubmissionGetOptions {
  accountId?: string;
  ids?: string[] | null;
  properties?: string[];
}

export interface EmailChangesOptions {
  accountId?: string;
  sinceState: string;
  maxChanges?: number;
}

const DEFAULT_FETCH: FetchLike = (...args) => fetch(...args);

function buildRequestHeaders(auth?: JMAPAuth, authHeader?: string): Headers {
  const headers = new Headers();
  headers.set("Accept", "application/json");
  headers.set("Content-Type", "application/json");
  const authorization = buildAuthorizationHeader(auth, authHeader);
  if (authorization) {
    headers.set("Authorization", authorization);
  }
  return headers;
}

function extractMethodResponse<T>(response: JMAPResponse, expectedMethodName: string): T {
  const tuple = response.methodResponses[0];
  if (!tuple) {
    throw new Error("JMAP response did not contain any method responses.");
  }

  const methodName = tuple[0];
  const args = tuple[1] as T | JMAPError;
  if (methodName === "error" || methodName.endsWith("/error")) {
    const error = args as JMAPError;
    throw new JMAPClientError(error.detail ?? error.title ?? "JMAP method call failed.", error);
  }

  if (methodName !== expectedMethodName) {
    throw new Error(`Expected ${expectedMethodName} but received ${methodName}.`);
  }

  return args as T;
}

export class JMAPClient {
  readonly session: JMAPSession;
  readonly fetchImpl: FetchLike;
  readonly using: JMAPCapabilityUri[];
  readonly accountCapability: JMAPCapabilityUri;
  readonly auth?: JMAPAuth | undefined;
  readonly authHeader?: string | undefined;

  constructor(
    session: JMAPSession,
    fetchImpl: FetchLike = DEFAULT_FETCH,
    options: JMAPClientOptions = {},
  ) {
    this.session = session;
    this.fetchImpl = options.fetchImpl ?? fetchImpl;
    this.using =
      options.using ??
      Array.from(
        new Set([
          JMAP_CORE_CAPABILITY_URI,
          JMAP_MAIL_CAPABILITY_URI,
          JMAP_SUBMISSION_CAPABILITY_URI,
          ...(Object.keys(session.capabilities) as JMAPCapabilityUri[]),
        ]),
      );
    this.accountCapability = options.accountCapability ?? JMAP_MAIL_CAPABILITY_URI;
    this.auth = options.auth;
    this.authHeader = options.authHeader;
  }

  private resolveAccountId(accountId?: string): string {
    if (accountId) {
      return accountId;
    }

    return getPrimaryAccount(this.session, this.accountCapability).accountId;
  }

  async invoke(methodCalls: JMAPInvocation[]): Promise<JMAPResponse> {
    const requestBody: JMAPRequest = {
      using: this.using,
      methodCalls,
    };

    const response = await this.fetchImpl(this.session.apiUrl, {
      method: "POST",
      headers: buildRequestHeaders(this.auth, this.authHeader),
      body: JSON.stringify(requestBody),
    });

    const payload = (await response.json()) as JMAPResponse | HttpErrorBody;
    if (!response.ok) {
      const errorBody = payload as HttpErrorBody;
      throw new JMAPClientError(
        errorBody.detail ?? errorBody.title ?? `JMAP request failed with ${response.status}.`,
        {
          type: errorBody.type ?? "urn:ietf:params:jmap:error",
          title: errorBody.title,
          status: errorBody.status ?? response.status,
          detail: errorBody.detail,
          limit: errorBody.limit,
        },
      );
    }

    return payload as JMAPResponse;
  }

  async mailboxGet(options: MailboxGetOptions = {}): Promise<JMAPGetResponse<Mailbox>> {
    const response = await this.invoke([
      [
        "Mailbox/get",
        {
          accountId: this.resolveAccountId(options.accountId),
          ids: options.ids ?? null,
          properties: options.properties,
        },
        "mailbox-get",
      ],
    ]);
    return extractMethodResponse<JMAPGetResponse<Mailbox>>(response, "Mailbox/get");
  }

  async mailboxQuery(options: MailboxQueryOptions = {}): Promise<JMAPQueryResponse> {
    const response = await this.invoke([
      [
        "Mailbox/query",
        {
          accountId: this.resolveAccountId(options.accountId),
          filter: options.filter,
          sort: options.sort,
          position: options.position ?? 0,
          limit: options.limit,
          calculateTotal: options.calculateTotal ?? true,
        },
        "mailbox-query",
      ],
    ]);
    return extractMethodResponse<JMAPQueryResponse>(response, "Mailbox/query");
  }

  async emailQuery(options: EmailQueryOptions = {}): Promise<JMAPQueryResponse> {
    const response = await this.invoke([
      [
        "Email/query",
        {
          accountId: this.resolveAccountId(options.accountId),
          filter: options.filter,
          sort: options.sort,
          position: options.position ?? 0,
          limit: options.limit ?? 50,
          anchor: options.anchor,
          anchorOffset: options.anchorOffset,
          calculateTotal: options.calculateTotal ?? true,
        },
        "email-query",
      ],
    ]);
    return extractMethodResponse<JMAPQueryResponse>(response, "Email/query");
  }

  async emailGet(options: EmailGetOptions = {}): Promise<JMAPGetResponse<Email>> {
    const response = await this.invoke([
      [
        "Email/get",
        {
          accountId: this.resolveAccountId(options.accountId),
          ids: options.ids ?? null,
          properties: options.properties,
          bodyProperties: options.bodyProperties,
          fetchTextBodyValues: options.fetchTextBodyValues ?? true,
          fetchHTMLBodyValues: options.fetchHTMLBodyValues ?? false,
          maxBodyValueBytes: options.maxBodyValueBytes,
        },
        "email-get",
      ],
    ]);
    return extractMethodResponse<JMAPGetResponse<Email>>(response, "Email/get");
  }

  async emailChanges(options: EmailChangesOptions): Promise<JMAPChangesResponse> {
    const response = await this.invoke([
      [
        "Email/changes",
        {
          accountId: this.resolveAccountId(options.accountId),
          sinceState: options.sinceState,
          maxChanges: options.maxChanges,
        },
        "email-changes",
      ],
    ]);
    return extractMethodResponse<JMAPChangesResponse>(response, "Email/changes");
  }

  async emailSet(options: EmailSetOptions): Promise<JMAPSetResponse<Email>> {
    const response = await this.invoke([
      [
        "Email/set",
        {
          accountId: this.resolveAccountId(options.accountId),
          ifInState: options.ifInState,
          create: options.create,
          update: options.update,
          destroy: options.destroy,
        },
        "email-set",
      ],
    ]);
    return extractMethodResponse<JMAPSetResponse<Email>>(response, "Email/set");
  }

  async threadGet(options: ThreadGetOptions = {}): Promise<JMAPGetResponse<Thread>> {
    const response = await this.invoke([
      [
        "Thread/get",
        {
          accountId: this.resolveAccountId(options.accountId),
          ids: options.ids ?? null,
        },
        "thread-get",
      ],
    ]);
    return extractMethodResponse<JMAPGetResponse<Thread>>(response, "Thread/get");
  }

  async identityGet(options: IdentityGetOptions = {}): Promise<JMAPGetResponse<Identity>> {
    const response = await this.invoke([
      [
        "Identity/get",
        {
          accountId: this.resolveAccountId(options.accountId),
          ids: options.ids ?? null,
          properties: options.properties,
        },
        "identity-get",
      ],
    ]);
    return extractMethodResponse<JMAPGetResponse<Identity>>(response, "Identity/get");
  }

  async emailSubmissionSet(
    options: EmailSubmissionSetOptions,
  ): Promise<JMAPSetResponse<EmailSubmission>> {
    const response = await this.invoke([
      [
        "EmailSubmission/set",
        {
          accountId: this.resolveAccountId(options.accountId),
          ifInState: options.ifInState,
          create: options.create,
          update: options.update,
          destroy: options.destroy,
          onSuccessUpdateEmail: options.onSuccessUpdateEmail,
          onSuccessDestroyEmail: options.onSuccessDestroyEmail,
        },
        "email-submission-set",
      ],
    ]);
    return extractMethodResponse<JMAPSetResponse<EmailSubmission>>(response, "EmailSubmission/set");
  }

  async emailSubmissionGet(
    options: EmailSubmissionGetOptions = {},
  ): Promise<JMAPGetResponse<EmailSubmission>> {
    const response = await this.invoke([
      [
        "EmailSubmission/get",
        {
          accountId: this.resolveAccountId(options.accountId),
          ids: options.ids ?? null,
          properties: options.properties,
        },
        "email-submission-get",
      ],
    ]);
    return extractMethodResponse<JMAPGetResponse<EmailSubmission>>(response, "EmailSubmission/get");
  }
}

export const JMAP_CORE_CAPABILITY_URI = "urn:ietf:params:jmap:core" as const;
export const JMAP_MAIL_CAPABILITY_URI = "urn:ietf:params:jmap:mail" as const;
export const JMAP_SUBMISSION_CAPABILITY_URI = "urn:ietf:params:jmap:submission" as const;
export const JMAP_VACATION_RESPONSE_CAPABILITY_URI =
  "urn:ietf:params:jmap:vacationresponse" as const;
export const JMAP_CONTACTS_CAPABILITY_URI = "urn:ietf:params:jmap:contacts" as const;
export const JMAP_CALENDARS_CAPABILITY_URI = "urn:ietf:params:jmap:calendars" as const;
export const JMAP_WEBSOCKET_CAPABILITY_URI = "urn:ietf:params:jmap:websocket" as const;
export const JMAP_QUOTA_CAPABILITY_URI = "urn:ietf:params:jmap:quota" as const;
export const JMAP_BLOB_CAPABILITY_URI = "urn:ietf:params:jmap:blob" as const;
export const JMAP_SIEVE_CAPABILITY_URI = "urn:ietf:params:jmap:sieve" as const;
export const JMAP_MDN_CAPABILITY_URI = "urn:ietf:params:jmap:mdn" as const;

export const STANDARD_JMAP_CAPABILITY_URIS = [
  JMAP_CORE_CAPABILITY_URI,
  JMAP_MAIL_CAPABILITY_URI,
  JMAP_SUBMISSION_CAPABILITY_URI,
  JMAP_VACATION_RESPONSE_CAPABILITY_URI,
  JMAP_CONTACTS_CAPABILITY_URI,
  JMAP_CALENDARS_CAPABILITY_URI,
  JMAP_WEBSOCKET_CAPABILITY_URI,
  JMAP_QUOTA_CAPABILITY_URI,
  JMAP_BLOB_CAPABILITY_URI,
  JMAP_SIEVE_CAPABILITY_URI,
  JMAP_MDN_CAPABILITY_URI,
] as const;

export type StandardJMAPCapabilityUri = (typeof STANDARD_JMAP_CAPABILITY_URIS)[number];
export type JMAPCapabilityUri = StandardJMAPCapabilityUri | (string & {});

export interface Capability {
  maxSizeUpload?: number;
  maxConcurrentUpload?: number;
  maxSizeRequest?: number;
  maxConcurrentRequests?: number;
  maxCallsInRequest?: number;
  maxObjectsInGet?: number;
  maxObjectsInSet?: number;
  collationAlgorithms?: string[];
  supportsPush?: boolean;
  [key: string]: unknown;
}

export interface Account {
  name: string;
  isPersonal: boolean;
  isReadOnly: boolean;
  accountCapabilities: Partial<Record<JMAPCapabilityUri, Capability>>;
}

export interface JMAPSession {
  username: string;
  apiUrl: string;
  downloadUrl: string;
  uploadUrl: string;
  eventSourceUrl: string;
  state: string;
  capabilities: Partial<Record<JMAPCapabilityUri, Capability>>;
  accounts: Record<string, Account>;
  primaryAccounts: Partial<Record<JMAPCapabilityUri, string>>;
  sessionUrl?: string;
}

export interface MailboxRights {
  mayReadItems: boolean;
  mayAddItems: boolean;
  mayRemoveItems: boolean;
  maySetSeen: boolean;
  maySetKeywords: boolean;
  mayCreateChild: boolean;
  mayRename: boolean;
  mayDelete: boolean;
  maySubmit: boolean;
}

export type MailboxRole =
  | "all"
  | "archive"
  | "drafts"
  | "important"
  | "inbox"
  | "junk"
  | "sent"
  | "trash"
  | null;

export interface Mailbox {
  id: string;
  name: string;
  parentId: string | null;
  role: MailboxRole;
  sortOrder: number;
  totalEmails: number;
  unreadEmails: number;
  totalThreads: number;
  unreadThreads: number;
  isSubscribed: boolean;
  myRights: MailboxRights;
}

export interface FilterConditionBase {
  inMailbox?: string;
  inMailboxOtherThan?: string[];
  before?: string;
  after?: string;
  minSize?: number;
  maxSize?: number;
  allInThreadHaveKeyword?: string;
  someInThreadHaveKeyword?: string;
  noneInThreadHaveKeyword?: string;
}

export interface MailboxQueryCondition extends FilterConditionBase {
  parentId?: string | null;
  name?: string;
  role?: MailboxRole;
  hasAnyRole?: boolean;
  isSubscribed?: boolean;
}

export interface EmailQueryCondition extends FilterConditionBase {
  hasKeyword?: string;
  notKeyword?: string;
  hasAttachment?: boolean;
  text?: string;
  from?: string;
  to?: string;
  cc?: string;
  bcc?: string;
  subject?: string;
  body?: string;
  header?: [string, string];
  sentBefore?: string;
  sentAfter?: string;
}

export interface FilterOperator<TCondition> {
  operator: "AND" | "OR" | "NOT";
  conditions: Array<TCondition | FilterOperator<TCondition>>;
}

export type MailboxQueryFilter = MailboxQueryCondition | FilterOperator<MailboxQueryCondition>;
export type EmailQueryFilter = EmailQueryCondition | FilterOperator<EmailQueryCondition>;

export interface EmailAddress {
  name: string | null;
  email: string;
}

export interface EmailHeader {
  name: string;
  value: string;
}

export interface EmailBodyValue {
  value: string;
  isEncodingProblem?: boolean;
  isTruncated?: boolean;
}

export interface EmailBodyPart {
  partId: string | null;
  blobId: string | null;
  size: number;
  headers: EmailHeader[] | null;
  name: string | null;
  type: string;
  charset: string | null;
  disposition: string | null;
  cid: string | null;
  language: string[] | null;
  location: string | null;
  subParts: EmailBodyPart[] | null;
}

export interface Email {
  id: string;
  blobId: string;
  threadId: string;
  mailboxIds: Record<string, true>;
  keywords: Record<string, true>;
  size: number;
  receivedAt: string;
  messageId: string[] | null;
  inReplyTo: string[] | null;
  references: string[] | null;
  sender: EmailAddress[] | null;
  from: EmailAddress[] | null;
  to: EmailAddress[] | null;
  cc: EmailAddress[] | null;
  bcc: EmailAddress[] | null;
  replyTo: EmailAddress[] | null;
  subject: string | null;
  sentAt: string | null;
  preview: string | null;
  hasAttachment: boolean;
  bodyStructure: EmailBodyPart | null;
  textBody: EmailBodyPart[] | null;
  htmlBody: EmailBodyPart[] | null;
  attachments: EmailBodyPart[] | null;
  bodyValues: Record<string, EmailBodyValue | null>;
}

export interface Thread {
  id: string;
  emailIds: string[];
}

export interface Identity {
  id: string;
  name: string;
  email: string;
  replyTo: EmailAddress[] | null;
  bcc: EmailAddress[] | null;
  textSignature: string;
  htmlSignature: string;
  mayDelete: boolean;
}

export interface SMTPEnvelopeAddress {
  email: string;
  parameters?: Record<string, string>;
}

export interface EmailSubmissionEnvelope {
  mailFrom: SMTPEnvelopeAddress | null;
  rcptTo: SMTPEnvelopeAddress[];
}

export interface EmailSubmissionDeliveryStatus {
  smtpReply?: string;
  delivered: "queued" | "yes" | "no" | "unknown";
  displayed?: "yes" | "no" | "unknown";
}

export interface EmailSubmission {
  id: string;
  identityId: string;
  emailId: string;
  threadId?: string;
  envelope: EmailSubmissionEnvelope | null;
  sendAt?: string;
  undoStatus?: "pending" | "final" | "canceled";
  deliveryStatus?: Record<string, EmailSubmissionDeliveryStatus>;
  dsnBlobIds?: string[];
  mdnBlobIds?: string[];
}

export interface EmailDelivery {
  accountId: string;
  type: "EmailDelivery";
  state: string;
  changed: string[];
  removed?: string[];
}

export type JMAPInvocation<TArguments = Record<string, unknown>> = [
  methodName: string,
  arguments_: TArguments,
  callId: string,
];

export interface JMAPRequest {
  using: JMAPCapabilityUri[];
  methodCalls: JMAPInvocation[];
  createdIds?: Record<string, string>;
}

export interface JMAPResponse {
  methodResponses: JMAPInvocation[];
  createdIds?: Record<string, string>;
  sessionState?: string;
}

export interface JMAPError {
  type: string;
  title?: string | undefined;
  status?: number | undefined;
  detail?: string | undefined;
  /** SetError reason (RFC 8620 5.3); servers fill this, not detail. */
  description?: string | undefined;
  properties?: string[] | undefined;
  limit?: number | undefined;
}

export interface JMAPGetResponse<TItem> {
  accountId: string;
  state: string;
  list: TItem[];
  notFound?: string[];
}

export interface JMAPQuerySort {
  property: string;
  isAscending?: boolean;
  collation?: string;
}

export interface JMAPQueryResponse {
  accountId: string;
  queryState: string;
  canCalculateChanges?: boolean;
  position: number;
  ids: string[];
  total?: number;
}

export interface JMAPChangesResponse {
  accountId: string;
  oldState: string;
  newState: string;
  hasMoreChanges: boolean;
  created: string[];
  updated: string[];
  destroyed: string[];
}

export interface JMAPSetResponse<TCreated = Record<string, unknown>> {
  accountId: string;
  oldState?: string;
  newState: string;
  created?: Record<string, TCreated>;
  updated?: Record<string, null>;
  destroyed?: string[];
  notCreated?: Record<string, JMAPError>;
  notUpdated?: Record<string, JMAPError>;
  notDestroyed?: Record<string, JMAPError>;
}

/** What a client may send for a body part when creating an Email. */
export interface EmailBodyPartCreate {
  partId: string;
  type: string;
}

export interface EmailSetCreate {
  mailboxIds: Record<string, true>;
  keywords?: Record<string, true>;
  from?: EmailAddress[];
  to?: EmailAddress[];
  cc?: EmailAddress[];
  bcc?: EmailAddress[];
  replyTo?: EmailAddress[];
  subject?: string;
  textBody?: EmailBodyPartCreate[];
  htmlBody?: EmailBodyPartCreate[];
  bodyValues?: Record<string, EmailBodyValue>;
  attachments?: EmailAttachmentCreate[];
}

/** An uploaded blob to attach when creating or updating an Email. */
export interface EmailAttachmentCreate {
  blobId: string;
  name: string | null;
  type: string;
  size?: number;
  disposition?: "attachment" | "inline";
  cid?: string | null;
}

export interface EmailSubmissionSetCreate {
  identityId: string;
  emailId: string;
  envelope?: EmailSubmissionEnvelope | null;
  sendAt?: string;
}

export interface PushStateChangePayload {
  changed: Record<
    string,
    Partial<Record<"Mailbox" | "Email" | "Thread" | "EmailDelivery", string>>
  >;
}

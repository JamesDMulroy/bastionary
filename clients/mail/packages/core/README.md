# `@bastionary-mail/core`

Shared JMAP client utilities for Bastionary Mail. The package is side-effect free and uses the platform `fetch` API only.

## Install

```bash
pnpm add @bastionary-mail/core
```

## Session bootstrap

```ts
import { discoverSession, getPrimaryAccount, refreshSession } from "@bastionary-mail/core";

const session = await discoverSession("mail.example.com", {
  auth: {
    type: "basic",
    username: "user@example.com",
    password: "app-password",
  },
});

const { accountId } = getPrimaryAccount(session);
const updatedSession = await refreshSession(session, {
  auth: { type: "bearer", token: "access-token" },
});
```

## JMAP client

```ts
import { JMAPClient, discoverSession } from "@bastionary-mail/core";

const session = await discoverSession("mail.example.com", {
  authHeader: "Bearer access-token",
});

const client = new JMAPClient(session, fetch, {
  authHeader: "Bearer access-token",
});
```

### `invoke(methodCalls)`

```ts
const response = await client.invoke([
  ["Mailbox/get", { accountId: "acc-mail", ids: null }, "c1"],
]);
```

### `mailboxGet(options?)`

```ts
const mailboxes = await client.mailboxGet({
  properties: ["id", "name", "role", "unreadEmails"],
});
```

### `mailboxQuery(options?)`

```ts
const mailboxQuery = await client.mailboxQuery({
  filter: { isSubscribed: true },
  sort: [{ property: "sortOrder", isAscending: true }],
  limit: 50,
});
```

### `emailQuery(options?)`

```ts
const inboxEmails = await client.emailQuery({
  filter: { inMailbox: "mbx-inbox", text: "invoice" },
  sort: [{ property: "receivedAt", isAscending: false }],
  limit: 25,
  anchor: "email-anchor-id",
  anchorOffset: 0,
});
```

### `emailGet(options?)`

```ts
const emails = await client.emailGet({
  ids: ["email-1"],
  properties: ["id", "subject", "threadId", "from", "preview"],
  bodyProperties: ["partId", "type", "charset"],
  fetchTextBodyValues: true,
});
```

### `emailSet(options)`

```ts
const createdDraft = await client.emailSet({
  create: {
    draft1: {
      mailboxIds: { "mbx-drafts": true },
      from: [{ name: "James", email: "user@example.com" }],
      to: [{ name: "Alice", email: "alice@example.com" }],
      subject: "Draft reply",
      bodyValues: {
        text: { value: "Reply body" },
      },
    },
  },
});
```

### `threadGet(options?)`

```ts
const threads = await client.threadGet({
  ids: ["thread-1"],
});
```

### `identityGet(options?)`

```ts
const identities = await client.identityGet();
```

### `emailSubmissionSet(options)`

```ts
const submission = await client.emailSubmissionSet({
  create: {
    submission1: {
      identityId: "identity-1",
      emailId: "email-1",
      envelope: {
        mailFrom: { email: "user@example.com" },
        rcptTo: [{ email: "alice@example.com" }],
      },
    },
  },
});
```

### `emailSubmissionGet(options?)`

```ts
const delivery = await client.emailSubmissionGet({
  ids: ["submission-1"],
});
```

## Push

```ts
import { JMAPPushClient } from "@bastionary-mail/core";

const push = new JMAPPushClient(session, {
  authHeader: "Bearer access-token",
});

push.on("emailState", (event) => {
  console.log(event.accountId, event.state);
});

push.start();
```

## OIDC bridge

```ts
import {
  buildAuthorizeUrl,
  decodeIdToken,
  exchangeCodeForTokens,
  generateCodeChallenge,
  generateCodeVerifier,
  refreshTokens,
} from "@bastionary-mail/core";

const verifier = generateCodeVerifier();
const challenge = await generateCodeChallenge(verifier);

const authorizeUrl = buildAuthorizeUrl(
  "example.com",
  "https://mail.example.com/auth/callback",
  "openid profile email offline_access",
  "csrf-state",
  challenge,
);

const tokens = await exchangeCodeForTokens(
  "example.com",
  "authorization-code",
  "https://mail.example.com/auth/callback",
  verifier,
);

const claims = decodeIdToken(tokens.id_token ?? "");
const refreshedTokens = await refreshTokens("example.com", tokens.refresh_token ?? "");
```

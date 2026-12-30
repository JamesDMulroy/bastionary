# Mail

Bastionary includes Bastionary Mail: a web mail client, an iPhone and Android
app, and a small push relay, in `clients/mail/`. People sign in to their
mailbox with their Bastionary account.

The mail itself is stored and delivered by a JMAP mail server that you run
beside Bastionary, such as Stalwart. That server is a separate program with
its own licence (Stalwart is AGPL-3.0); none of its code is in this repository.

## What you need

- A running Bastionary server (the issuer).
- A JMAP mail server for your domain.
- Node 20 or later and pnpm 10 on the machine that builds the clients.

## 1. Register the clients

Sign in to Bastionary as a superadmin and open `/mail`. Enter the address the
web client will be served at, such as `https://mail.example.com`, and press
Register. Bastionary registers two OIDC clients:

| Client | Kind | Redirect |
|---|---|---|
| Bastionary Mail (web) | Confidential | `https://<mail host>/api/auth/callback` |
| Bastionary Mail (mobile) | Public (PKCE, no secret) | `bastionarymail://auth` |

Both get the scopes `openid email profile offline_access`. The page prints the
settings for both apps. Copy the web client secret at once: it is shown only
once. You can also register them by hand with `POST /api/oidc/register`
(`docs/OIDC-CLIENTS.md`).

## 2. Build and run the web client

```bash
cd clients/mail
pnpm install --frozen-lockfile
cp .env.example apps/web/.env.local   # then fill it in with the values from /mail
pnpm --filter web build
pnpm --filter web start
```

Put it behind your reverse proxy at the mail host you registered.

## 3. The phone app

`clients/mail/apps/mobile` is an Expo app. Set the `EXPO_PUBLIC_*` values from
`/mail` and build it with your own Expo or EAS account (`EAS_PROJECT_ID`).
The app does not get push notifications yet: new mail shows when you open or
refresh a mailbox. `clients/mail/infra/push-relay` is the relay that push will use, run with
your own Apple and Firebase keys; nothing calls it so far.

## Check it

```bash
bash scripts/check-mail.sh
```

It installs from the lockfile, audits, lints, tests and builds the clients.

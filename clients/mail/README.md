# Bastionary Mail

The email client of the Bastionary platform: a web app, a phone app and a push
relay that read and send mail through your own mail server and sign in through
your own Bastionary server. Free and open source under the MIT licence, like
the rest of Bastionary. There is no hosted service: you run all of it.

| Folder | What it is |
|---|---|
| `apps/web` | Next.js web client (JMAP mail, contacts, calendar, rules, search) |
| `apps/mobile` | Expo app for iPhone and Android |
| `packages/core` | JMAP client, parsing and sanitising shared by both apps |
| `packages/sdk` | Embed SDK for other apps (an early skeleton: `mount()` is not built yet) |
| `infra/push-relay` | Relay that turns mail-server push into APNs and FCM notifications |
| `docs` | User guide |

## What you need

- A JMAP mail server (Stalwart works; it is a separate project under the AGPL).
- A Bastionary server for sign-in. In its admin, register an OIDC client for
  Bastionary Mail with redirect URI `https://<mail host>/api/auth/callback`.
- Node 20 or later and pnpm 10.

## Run it

```bash
cd clients/mail
pnpm install --frozen-lockfile
cp .env.example apps/web/.env.local   # then fill in your hosts and OIDC client
pnpm --filter web build
pnpm --filter web start                # listens on port 3000
```

Put it behind your own reverse proxy with TLS. `scripts/healthcheck.sh <url>`
checks a running install.

## Check it

```bash
bash ../../scripts/check-mail.sh       # install, lint, test and build everything
```

## Settings

Every setting is an environment variable, listed with comments in
[`.env.example`](.env.example). None of them has a hosted default.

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

## 2. Let the mail server accept Bastionary sign-ins

The web client sends the mail server the access token Bastionary gave it. The
mail server must check that token with Bastionary. In Stalwart, make Bastionary
the directory, in `config.toml`:

```toml
storage.directory = "bastionary"
directory.bastionary.type = "oidc"
directory.bastionary.timeout = "15s"
directory.bastionary.endpoint.url = "https://auth.example.com/api/oidc/userinfo"
directory.bastionary.endpoint.method = "userinfo"
directory.bastionary.fields.email = "email"
directory.bastionary.fields.username = "email"
directory.bastionary.fields.full-name = "name"
```

Replace `https://auth.example.com` with your Bastionary address. Stalwart
creates a mailbox the first time each person signs in; their mail address is
the email on their Bastionary account. Keep Stalwart's fallback admin for its
own web admin. Also set Stalwart's `http.url` to the public address of its
JMAP endpoint: the web client uses the URLs Stalwart advertises.
If it is unset, Stalwart advertises its own `server.hostname`, and the inbox
fails to load with a "not found" error for that name. The value is an
expression, so it needs single quotes inside the double quotes:

```toml
http.url = "'https://mail.example.com'"
```

### Or: sign in with the mail server's own accounts

If your mailboxes already live in Stalwart with their own passwords, you can
skip Bastionary as the directory and let Stalwart sign people in. The web
client speaks plain OIDC, so Stalwart works as the issuer. Stalwart signs its
id tokens with HS256 unless it has a key, and the web client checks them
against the issuer's published keys, so give it an RSA key first:

```bash
openssl genrsa -out /opt/stalwart/etc/oidc.key 2048
```

```toml
http.url = "'https://mail.example.com'"
oauth.oidc.signature-key = "%{file:/opt/stalwart/etc/oidc.key}%"
oauth.oidc.signature-algorithm = "RS256"
```

Then add an OAuth client in Stalwart's admin (Directory, OAuth clients) with
the id `bastionary-mail` and the redirect address
`https://<web client host>/api/auth/callback`, and set
`BASTIONARY_OIDC_ISSUER=https://mail.example.com` and
`BASTIONARY_OIDC_CLIENT_ID=bastionary-mail` (no secret). Stalwart's own
`/api/*` paths clash with the web client's, so give the web client its own
host name, such as `webmail.example.com`.

Stalwart does not check that a sign-in request's redirect address belongs
to the client (it hands a code to any address). If your proxy can, refuse
`/authorize/*` requests whose `redirect_uri` is anything but your web
client's callback.

## 3. Build and run the web client

```bash
cd clients/mail
pnpm install --frozen-lockfile
cp .env.example apps/web/.env.local   # then fill it in with the values from /mail
pnpm --filter web build
```

Next.js prints a warning that `next start` does not work with a standalone
build, so start the standalone server instead:

```bash
cp -r apps/web/.next/static apps/web/.next/standalone/apps/web/.next/
cp -r apps/web/public apps/web/.next/standalone/apps/web/
PORT=3000 HOSTNAME=127.0.0.1 node apps/web/.next/standalone/apps/web/server.js
```

The build is standalone, so you can also copy `apps/web/.next/standalone`
with `apps/web/.next/static` and `apps/web/public` to the server and run
`node server.js` there (set `PORT` and `HOSTNAME`). The only settings you
must fill in are the Bastionary address, the client id and secret and the
JMAP address; the sign-in page reads the rest from the server.

Serve it over HTTPS. Its sign-in cookies are marked Secure in production, so
over plain HTTP only `localhost` works.

Put it behind your reverse proxy at the mail host you registered.

## 4. The phone app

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

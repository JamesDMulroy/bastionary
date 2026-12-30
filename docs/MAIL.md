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

Stalwart reads only a few keys (`server.*`, `store.*`, `directory.*`,
`storage.*`, `tracer.*`, the fallback admin) from `config.toml`; everything
else, `http.url` and `oauth.*` included, lives in its database, and a line in
the file is silently ignored. Set those in Stalwart's web admin (Settings) or
with its settings API (your admin password in `STALWART_ADMIN_PASSWORD`), then
reload:

```bash
curl -u "admin:$STALWART_ADMIN_PASSWORD" -X POST http://127.0.0.1:8080/api/settings   -d '[{"type":"insert","prefix":null,"values":[["http.url","'"'"'https://mail.example.com'"'"'"]],"assert_empty":false}]'
curl -u "admin:$STALWART_ADMIN_PASSWORD" http://127.0.0.1:8080/api/reload
```

Check it took: `curl -s https://mail.example.com/.well-known/openid-configuration`
must show `"issuer":"https://mail.example.com"`.

### Or: sign in with the mail server's own accounts

If your mailboxes already live in Stalwart with their own passwords, you can
skip Bastionary as the directory and let Stalwart sign people in. The web
client speaks plain OIDC, so Stalwart works as the issuer. Stalwart signs its
id tokens with HS256 unless it has a key, and the web client checks them
against the issuer's published keys, so give it an RSA key first:

```bash
openssl genrsa -traditional -out /opt/stalwart/etc/oidc.key 2048
```

`-traditional` matters: it writes the older PKCS#1 form, whose header line
says `RSA PRIVATE KEY`. Without it OpenSSL 3 writes a PKCS#8 file, which Stalwart rejects with "No RSA key found in PEM". Set these in
Stalwart's database as above (web admin, Settings, or the settings API), not in
`config.toml`; paste the key file's text as the value of
`oauth.oidc.signature-key`:

```text
http.url                        'https://mail.example.com'
oauth.oidc.signature-algorithm  RS256
oauth.oidc.signature-key        (the whole text of oidc.key, header line included)
```

After a reload, `https://mail.example.com/auth/jwks.json` must list an `RSA`
key with `"alg":"RS256"`.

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
`node server.js` there (set `PORT` and `HOSTNAME`). The settings you must
fill in are the web client's public address, the sign-in issuer, the client id
(and secret, if your issuer gives one) and the JMAP address; the sign-in page
reads the rest from the server.

Set `NEXT_PUBLIC_BASTIONARY_MAIL_URL` (for example
`https://webmail.example.com`) and `NEXT_PUBLIC_BASTIONARY_MAIL_SERVER_HOST`
in `apps/web/.env.local` **before** you build: Next.js bakes `NEXT_PUBLIC_*`
values into the build, so changing them later means building again. The web
client builds its sign-in redirect address from that public URL, because
behind a reverse proxy it only sees its own local address. Left unset, it
falls back to `http://localhost:3000`.

Serve it over HTTPS. Its sign-in cookies are marked Secure in production, so
over plain HTTP only `localhost` works.

Put it behind your reverse proxy at the mail host you registered.

### If your host blocks outbound port 25

Many cloud hosts block outbound port 25, Hetzner among them. Mail then
arrives, but nothing you send leaves the server. You can tell from the log:
mail sits in Stalwart's queue and keeps retrying. To fix it, relay outgoing
mail through a sending service that you reach on port 587 or over HTTPS, and
add it as a Stalwart route (`queue.route.<name>` with `type = relay`, chosen
in `queue.strategy.route`).

Stalwart refuses a relay at a loopback address. It also looks up the route's
address in DNS, so a bare IP fails. If you run a relay on the same machine,
give it a non-loopback address (a dummy interface works) and a name in
`/etc/hosts`. The relay's own DNS records (SPF, DKIM) must cover your domain,
or replies will fail DMARC.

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

# Mail

Bastionary Mail is Bastionary's email: your own mail service with a web app
and a phone app, run on your own machine. Everything is in this repository:

| Part | Folder | What it is |
|---|---|---|
| Mail server | `servers/mail/` | Stores, receives and sends mail (JMAP, SMTP, ManageSieve) |
| Web client | `clients/mail/apps/web` | The mail app in a browser |
| Phone app | `clients/mail/apps/mobile` | iPhone and Android (Expo) |

People sign in with their Bastionary account. Each person gets a mailbox the
first time they sign in, at the address on their account.

This guide uses these names; replace them with yours:

- `id.example.com`: your Bastionary server.
- `mail.example.com`: the mail server (its MX name and its JMAP address).
- `webmail.example.com`: the web client.
- `example.com`: the domain you receive mail for.

## What you need

- A running Bastionary server.
- A Linux machine with a fixed public IP address, inbound port 25 open, and
  Node 22.5 or later. Check that your host lets you send on port 25; if not,
  see "Send through a relay" below.
- pnpm 10, on the machine that builds the web client.
- A reverse proxy with TLS, such as Caddy or nginx.
  Put the web client behind it: the sign-in rate limit counts the last
  `X-Forwarded-For` address, the one your proxy adds.

## 1. Register the clients

Sign in to Bastionary as a superadmin and open `/mail`. Enter the web client's
address (`https://webmail.example.com`) and press Register. Bastionary
registers two sign-in clients:

| Client | Kind | Redirect |
|---|---|---|
| Bastionary Mail (web) | Confidential | `https://webmail.example.com/api/auth/callback` |
| Bastionary Mail (mobile) | Public (PKCE, no secret) | `bastionary-mail://auth` |

The page prints the settings for the mail server, the web client and the phone
app. Copy them at once: the web client secret is shown only once. You can also
register the clients by hand with `POST /api/oidc/register`
(`docs/OIDC-CLIENTS.md`).

## 2. DNS

| Name | Type | Value |
|---|---|---|
| `mail.example.com` | A | the server's IP address |
| `example.com` | MX | `10 mail.example.com` |
| `example.com` | TXT | `v=spf1 mx -all` |
| `mail._domainkey.example.com` | TXT | `v=DKIM1; k=rsa; p=<public key>` |
| `_dmarc.example.com` | TXT | `v=DMARC1; p=quarantine; rua=mailto:postmaster@example.com` |

Also set the reverse DNS (PTR) of the server's IP address to
`mail.example.com`, at your host. Many receivers refuse mail without it.

Make the DKIM key and print the public half for the record:

```bash
sudo mkdir -p /etc/bastionary-mail
sudo openssl genrsa -out /etc/bastionary-mail/dkim.pem 2048
sudo openssl rsa -in /etc/bastionary-mail/dkim.pem -pubout -outform der | base64 -w0
```

If you send through a relay, add the relay's SPF include and DKIM records as
it tells you, or mail you send will fail DMARC.

## 3. Run the mail server

```bash
sudo git clone https://git.summitflux.com/summitflux-engineering/bastionary.git /opt/bastionary
cd /opt/bastionary/servers/mail
sudo npm install --omit=dev
sudo useradd --system --home /var/lib/bastionary-mail bastionary-mail
sudo chgrp bastionary-mail /etc/bastionary-mail/dkim.pem && sudo chmod 640 /etc/bastionary-mail/dkim.pem
sudo cp deploy/mail.env.example /etc/bastionary-mail.env
sudo cp deploy/bastionary-mail.service /etc/systemd/system/
```

Edit `/etc/bastionary-mail.env`. Every setting is explained there; the ones
you must set are:

```bash
MAILSERVER_DB=/var/lib/bastionary-mail/mail.db
MAILSERVER_HOSTNAME=mail.example.com
MAILSERVER_DOMAINS=example.com
# From the /mail page:
MAILSERVER_OIDC_ISSUER=https://id.example.com
MAILSERVER_OIDC_AUDIENCE=<web client id>,<mobile client id>
MAILSERVER_DKIM_DOMAIN=example.com
MAILSERVER_DKIM_SELECTOR=mail
MAILSERVER_DKIM_PRIVATE_KEY=/etc/bastionary-mail/dkim.pem
MAILSERVER_TLS_CERT=/etc/letsencrypt/live/mail.example.com/fullchain.pem
MAILSERVER_TLS_KEY=/etc/letsencrypt/live/mail.example.com/privkey.pem
```

The certificate gives STARTTLS on port 25 and TLS on ManageSieve. Any
certificate for `mail.example.com` works (certbot, or the one your proxy
gets); the service user must be able to read it. Restart the server after the
certificate renews.

Start it:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now bastionary-mail
curl -s http://127.0.0.1:8080/healthz
```

Or run it with Docker:

```bash
docker build -t bastionary-mail servers/mail
docker run -d --name bastionary-mail --restart unless-stopped \
  --env-file /etc/bastionary-mail.env -e MAILSERVER_DB=/data/mail.db -e MAILSERVER_SMTP_PORT=2525 \
  -v bastionary-mail:/data -v /etc/bastionary-mail:/etc/bastionary-mail:ro \
  -v /etc/letsencrypt:/etc/letsencrypt:ro \
  -p 127.0.0.1:8080:8080 -p 25:2525 -p 4190:4190 bastionary-mail
```

### Ports

| Port | What | Open to |
|---|---|---|
| 25 | Incoming mail (SMTP, STARTTLS) | the internet |
| 4190 | ManageSieve: rules from the web client | the web client's machine |
| 8080 | JMAP over HTTP | your reverse proxy only |

Put `mail.example.com` on your proxy in front of port 8080. With Caddy:

```text
mail.example.com {
    reverse_proxy 127.0.0.1:8080
}
```

The JMAP session is then at `https://mail.example.com/.well-known/jmap`.

### Send through a relay

Many cloud hosts block outbound port 25. Mail then arrives but nothing you
send leaves: it waits in the queue and retries. Send through a relay instead,
on port 587 or 465:

```bash
MAILSERVER_RELAY_HOST=smtp.relay.example
MAILSERVER_RELAY_PORT=587
MAILSERVER_RELAY_USER=...
MAILSERVER_RELAY_PASSWORD=...
```

### Limits

Every limit has a working default and is set in `/etc/bastionary-mail.env`
(see `deploy/mail.env.example`; 0 turns one off):

| Setting | Default | What it stops |
|---|---|---|
| `MAILSERVER_SMTP_MAX_CONNECTIONS` | 200 | one host tying up every connection |
| `MAILSERVER_SMTP_MAX_PER_IP` | 10 | one sender opening many connections |
| `MAILSERVER_SMTP_CONNECTS_PER_MINUTE` | 60 | connection floods from one address |
| `MAILSERVER_GREYLIST` | off | bulk spam that never retries |
| `MAILSERVER_QUOTA_MB` | 10240 | one mailbox filling the disk |
| `MAILSERVER_SEND_PER_HOUR` / `_PER_DAY` | 100 / 500 | a stolen account sending spam |
| `MAILSERVER_MAX_RECIPIENTS` | 50 | one message to a huge list |
| `MAILSERVER_EVENT_STREAMS_PER_ACCOUNT` | 8 | one account holding open many push streams |
| `MAILSERVER_TRUST_PROXY` | loopback | forged `X-Forwarded-*` headers |

### What to know about outgoing mail

- **TLS to other servers is opportunistic.** When the receiving server offers
  STARTTLS, mail goes encrypted, but its certificate is not checked (as with
  most mail servers today; MTA-STS and DANE are not yet supported). A server
  that offers no STARTTLS gets the message in plain text. A relay set with
  `MAILSERVER_RELAY_TLS=starttls` or `implicit` is always verified.
- **Private addresses are refused.** If a domain's MX points at a loopback,
  private, link-local or multicast address, the server will not connect.
- **Forwarding and vacation replies.** A forward is sent with the mailbox's
  own address as the envelope sender (so SPF passes without SRS), but the
  original `From:` is kept: if that domain has a strict DMARC policy and its
  DKIM signature does not survive, the receiver may file the forward as spam.
  Vacation replies go at most once per sender every 7 days and never to lists
  or automatic mail, but a forged sender address still receives one reply
  (backscatter). Turn on greylisting and the spam
  policy if this matters to you.

### Existing mail

To bring old mail in, export it as mbox (Google Takeout gives one) and import
it into a mailbox:

```bash
cd /opt/bastionary/servers/mail
sudo -u bastionary-mail MAILSERVER_DB=/var/lib/bastionary-mail/mail.db \
  node src/import/importCli.mjs you@example.com inbox mail.mbox --apply
```

Without `--apply` it only counts what it would import. To create mailboxes
before anyone signs in, use `src/provision/provisionCli.mjs` the same way
(`servers/mail/README.md`).

## 4. Build and run the web client

```bash
cd /opt/bastionary/clients/mail
pnpm install --frozen-lockfile
cp .env.example apps/web/.env.local
```

Fill in `apps/web/.env.local` with the lines from `/mail`, and set:

```bash
NEXT_PUBLIC_BASTIONARY_MAIL_URL=https://webmail.example.com
NEXT_PUBLIC_BASTIONARY_MAIL_SERVER_HOST=mail.example.com
BASTIONARY_MAIL_DOMAIN=example.com
BASTIONARY_JMAP_SESSION_URL=https://mail.example.com/.well-known/jmap
```

Set the `NEXT_PUBLIC_*` values **before** you build: Next.js bakes them into
the build, so changing them later means building again. The web client builds
its sign-in address from `NEXT_PUBLIC_BASTIONARY_MAIL_URL`, because behind a
proxy it sees only its local address.

Build and start it:

```bash
pnpm --filter web build
cp -r apps/web/.next/static apps/web/.next/standalone/apps/web/.next/
cp -r apps/web/public apps/web/.next/standalone/apps/web/
PORT=3000 HOSTNAME=127.0.0.1 node apps/web/.next/standalone/apps/web/server.js
```

`next start` does not work with this standalone build. You can also copy
`apps/web/.next/standalone` to another machine and run `node server.js` there.

Mail rules (Settings > Automation) are saved on the mail server over
ManageSieve, port 4190 on `mail.example.com`. The web client's machine must
reach that port, and the mail server's certificate must match the name it
connects to; set `MANAGESIEVE_HOST`, `MANAGESIEVE_PORT` or
`MANAGESIEVE_SERVERNAME` in `.env.local` if yours differ (see `.env.example`).
Out-of-office replies (Settings > Out of office) and forwarding (Settings >
Forwarding) need no extra setting: they go over JMAP and the mail server does
the work. Forwarding mails a 6-digit code to the new address, so the server
must be able to send mail before anyone can turn it on.

Put `webmail.example.com` on your proxy in front of port 3000. Serve it over
HTTPS: its sign-in cookies are Secure, so over plain HTTP only `localhost`
works.

Open `https://webmail.example.com`, sign in with your Bastionary account, and
send yourself a message from another mail account to check it arrives.

## 5. The phone app

`clients/mail/apps/mobile` is an Expo app. Put the `EXPO_PUBLIC_*` lines from
`/mail` in `apps/mobile/.env`, with
`EXPO_PUBLIC_BASTIONARY_JMAP_SESSION_URL=https://mail.example.com/.well-known/jmap`,
and build it with your own Expo account (`EAS_PROJECT_ID`). New mail shows when
you open or refresh a mailbox.

## Update

```bash
cd /opt/bastionary && sudo git pull --ff-only
cd servers/mail && sudo npm install --omit=dev && sudo systemctl restart bastionary-mail
```

Then build and restart the web client as in step 4. Your mail stays in
`mail.db`; back it up by copying it while the server is stopped.

## Check it

```bash
bash scripts/check-mail.sh                 # clients: install, audit, lint, test, build
cd servers/mail && npm install && npm test  # mail server tests
```

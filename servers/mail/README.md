# Bastionary Mail server

The mail server behind Bastionary Mail. It stores your mail, receives it from
the internet, sends it, and serves it to the web client and the phone app.
It is written from scratch in this repository, runs on Node 22.5 or later,
and has one small dependency.

People sign in with their Bastionary account. The server checks the access
token Bastionary gave the client, and gives each person a mailbox the first
time they sign in.

## What it does

- **JMAP** (RFC 8620 and 8621) for the clients: mailboxes, email, threads,
  identities, sending, uploads and downloads, calendars, and a live update
  stream (`/jmap/eventsource`).
- **Receives mail** on SMTP port 25 with STARTTLS. It checks SPF, DKIM and
  DMARC, stamps an `Authentication-Results` header, greylists and scores spam,
  and limits how fast one sender can push mail.
- **Sends mail** through a retrying queue, straight to each recipient's MX or
  through a relay, signed with DKIM. Mail that cannot be delivered comes back
  to the sender as a bounce.
- **Filters** with Sieve: the rules people write in the web client reach the
  server over ManageSieve (port 4190) and run on every delivery.
- **Out of office**: set in the web client's settings (JMAP VacationResponse).
  The server replies at delivery, once per sender every 7 days, and never to
  mailing lists, automatic mail or empty senders.
- **Forwarding**: set in the web client's settings. A new destination gets a
  6-digit code by mail and receives nothing until the code is entered (codes
  last 30 minutes, 5 tries, at most 5 code mails an hour). A copy can stay in
  the mailbox too.
- **Attachments** in a content-addressed blob store: received files, uploaded
  files on drafts and sent mail, and downloads.
- **Stores** everything in one SQLite file (`node:sqlite`). Mail survives a
  restart; back it up by copying the file while the server is stopped.

## Run it

Settings come from `MAILSERVER_*` variables. Every one is described in
[`deploy/mail.env.example`](deploy/mail.env.example).

With systemd:

```bash
sudo useradd --system --home /var/lib/bastionary-mail bastionary-mail
sudo cp deploy/mail.env.example /etc/bastionary-mail.env   # then edit it
sudo cp deploy/bastionary-mail.service /etc/systemd/system/
cd /opt/bastionary/servers/mail && npm install --omit=dev
sudo systemctl daemon-reload && sudo systemctl enable --now bastionary-mail
```

With Docker:

```bash
docker build -t bastionary-mail servers/mail
docker run -d --name bastionary-mail --env-file /etc/bastionary-mail.env \
  -v bastionary-mail:/data -e MAILSERVER_SMTP_PORT=2525 \n  -p 127.0.0.1:8080:8080 -p 25:2525 -p 4190:4190 \
  bastionary-mail
```

Put a TLS reverse proxy in front of port 8080. `GET /healthz` answers without
sign-in. The full setup, DNS included, is in [`docs/MAIL.md`](../../docs/MAIL.md).

## Tools

```bash
# Create mailboxes ahead of first sign-in. accounts.json is a list of
# {"email": "...", "displayName": "..."}. Without --apply nothing is saved.
MAILSERVER_DB=/var/lib/bastionary-mail/mail.db node src/provision/provisionCli.mjs accounts.json --apply

# Import an mbox file (from a Google Takeout, for example) into a mailbox.
MAILSERVER_DB=/var/lib/bastionary-mail/mail.db node src/import/importCli.mjs you@example.com inbox mail.mbox --apply
```

## Develop

```bash
npm install
node src/server.mjs     # in-memory server with demo mail, for local work
npm test                # every unit and integration test
```

## Layout

```
src/main.mjs        starts every listener from MAILSERVER_* settings
src/server.mjs      HTTP: JMAP session and API, upload, download, live updates
src/jmap/           method handlers, queries, state and changes, threading
src/store/          SQLite store, blob store, quotas (and a memory store for tests)
src/auth/           checks OIDC access tokens
src/inbound/        SMTP receiver, delivery, greylisting, rate limits
src/transport/      SMTP client, outgoing queue, retries, bounces
src/deliverability/ SPF, DKIM, DMARC, spam policy
src/rules/          Sieve, ManageSieve, out-of-office replies
src/mime/           builds and parses messages
src/calendar/       iCalendar and invitations
src/forward/        forwarding addresses
src/import/         mbox import
src/provision/      account creation
src/dev/            demo data, local SMTP sink, test sign-in server
```

MIT licence, like the rest of Bastionary.
